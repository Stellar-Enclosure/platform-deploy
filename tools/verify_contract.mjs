import {readFileSync, writeFileSync} from 'node:fs'
import {createRequire} from 'node:module'
import {resolve} from 'node:path'
import {fileURLToPath} from 'node:url'
import {parseArgs} from 'node:util'

const {values} = parseArgs({options: {
  workspace: {type: 'string'}, output: {type: 'string'}, help: {type: 'boolean', short: 'h'},
}})
if (values.help) {
  console.log('Usage: node tools/verify_contract.mjs --output FILE [--workspace DIR]\n\nVerify the frozen tenant ingress schema, semantics and application config examples.')
  process.exit(0)
}
if (!values.output) throw Error('--output is required')
const workspace = resolve(values.workspace ?? fileURLToPath(new URL('../../', import.meta.url)))
const dir = resolve(workspace, 'platform-deploy/docs/egon/spec/2026-12-02-tenant-ingress-phase0')
const requireFromPortal = createRequire(resolve(workspace, 'portal/package.json'))
const Ajv = requireFromPortal('ajv')
const readFixture = name => JSON.parse(readFileSync(resolve(dir, name), 'utf8'))
const example = readFixture('tenant-ingress.example.json')
const validate = new Ajv({allErrors: true}).compile(readFixture('tenant-ingress.schema.json'))
const rows = []

function checkTenantSemantics({tenantIngress}, previous) {
  const {tenants, domainSuffix} = tenantIngress
  const seen = new Set()
  const hosts = new Set()
  const ids = new Set()
  for (const tenant of tenants) {
    const {code, hostname, provisioning, enabled} = tenant
    if (seen.has(code)) throw Error('duplicate code')
    seen.add(code)
    if (code.startsWith('auth-')) throw Error('reserved auth-code')
    if (hostname !== `${code}.${domainSuffix}`) throw Error('host-code mismatch')
    for (const host of [hostname, `auth-${code}.${domainSuffix}`]) {
      if (hosts.has(host)) throw Error('duplicate host')
      hosts.add(host)
    }
    if (provisioning.mode === 'adopt') {
      if (BigInt(provisioning.identityTenantId) > 9223372036854775807n) throw Error('BIGINT overflow')
      if (ids.has(provisioning.identityTenantId)) throw Error('same identity double tenant fixture')
      ids.add(provisioning.identityTenantId)
    } else if (!previous && !enabled) {
      throw Error('disabled initial create')
    }
  }

  if (previous) {
    for (const tenant of previous.tenantIngress.tenants) {
      const next = tenants.find(value => value.code === tenant.code)
      if (!next) throw Error('omission')
      if (next.hostname !== tenant.hostname || JSON.stringify(next.provisioning) !== JSON.stringify(tenant.provisioning)) {
        throw Error('immutable binding')
      }
    }
  }
}

function check(name, mutate, expectedAccepted = true, previous) {
  const fixture = structuredClone(example)
  mutate(fixture)
  let accepted = validate(fixture)
  if (accepted) {
    try {
      checkTenantSemantics(fixture, previous)
    } catch {
      accepted = false
    }
  }
  if (accepted !== expectedAccepted) throw Error(name + ': ' + JSON.stringify(validate.errors))
  rows.push({name, expectedAccepted, result: 'PASS'})
}

const firstTenant = fixture => fixture.tenantIngress.tenants[0]
check('valid-two-tenant-create', () => {})
check('explicit-disabled-existing-entry', fixture => { firstTenant(fixture).enabled = false }, true, example)
check('valid-adopt-string-ID', fixture => { firstTenant(fixture).provisioning = {mode: 'adopt', identityTenantId: '119667689788309504'} })
check('unknown-root-field', fixture => { fixture.inject = true }, false)
check('wrong-env', fixture => { fixture.tenantIngress.environment = 'prod' }, false)
check('wrong-suffix', fixture => { fixture.tenantIngress.domainSuffix = 'evil.test' }, false)
check('uppercase-code', fixture => { firstTenant(fixture).code = 'Test1' }, false)
check('trailing-hyphen', fixture => { firstTenant(fixture).code = 'test1-' }, false)
check('short-code', fixture => { firstTenant(fixture).code = 'a' }, false)
check('oversize-code', fixture => { firstTenant(fixture).code = 'a'.repeat(33) }, false)
check('auth-prefix-reserved', fixture => {
  firstTenant(fixture).code = 'auth-other'
  firstTenant(fixture).hostname = 'auth-other.stellar.k8s.internal.egon.top'
}, false)
check('numeric-ID-instead-of-string', fixture => { firstTenant(fixture).provisioning = {mode: 'adopt', identityTenantId: 123} }, false)
check('BIGINT-overflow', fixture => { firstTenant(fixture).provisioning = {mode: 'adopt', identityTenantId: '9223372036854775808'} }, false)
check('create-selfsupplied-ID', fixture => { firstTenant(fixture).provisioning.identityTenantId = '1' }, false)
check('create-missing-admin', fixture => { delete firstTenant(fixture).provisioning.initialAdminSubject }, false)
check('adopt-admin-reset', fixture => {
  firstTenant(fixture).provisioning = {mode: 'adopt', identityTenantId: '1', initialAdminSubject: 'foo'}
}, false)
check('unlisted-app', fixture => firstTenant(fixture).applications.push('yaoguang'), false)
check('duplicate-app', fixture => firstTenant(fixture).applications.push('portal'), false)
check('portal-absent', fixture => { firstTenant(fixture).applications = ['tianshu'] }, false)
check('arbitrary-backendRef', fixture => { firstTenant(fixture).backendRef = 'secrets' }, false)
check('URL-instead-of-host', fixture => { firstTenant(fixture).hostname = 'https://test1.stellar.k8s.internal.egon.top' }, false)
check('mismatched-host-code', fixture => { firstTenant(fixture).hostname = 'other.stellar.k8s.internal.egon.top' }, false)
check('duplicate-code', fixture => { fixture.tenantIngress.tenants[1] = structuredClone(firstTenant(fixture)) }, false)
check('omitted-previous-entry', fixture => fixture.tenantIngress.tenants.pop(), false, example)
check('silent-identity-rebind', fixture => { firstTenant(fixture).provisioning = {mode: 'adopt', identityTenantId: '1'} }, false, example)
check('disabled-first-create', fixture => { firstTenant(fixture).enabled = false }, false)
check('empty-tenants', fixture => { fixture.tenantIngress.tenants = [] }, false)
check('wildcard-host', fixture => { firstTenant(fixture).hostname = '*.stellar.k8s.internal.egon.top' }, false)

const registrations = new Set()
const origin = 'https://test1.stellar.k8s.internal.egon.top'
for (const [app, sample] of Object.entries(readFixture('config-snapshots.example.json'))) {
  const config = sample.windowConfig.oauthConfig
  for (const registration of config.registrations || config.workspaces.yuheng) {
    if (registrations.has(registration.id)) throw Error('regid collision')
    registrations.add(registration.id)
    if (registration.redirectUri !== origin + `/${app}/auth/oidc/callback/${registration.id}`
      || registration.apiBaseUrl !== origin + '/' + app) throw Error('callback/base')
    if (new URL('/api/check', registration.apiBaseUrl).pathname === '/api/check'
      && (registration.apiBaseUrl + '/api/check') !== origin + '/' + app + '/api/check') throw Error('append contract')
    for (const key of ['authorizationEndpoint', 'tokenEndpoint', 'jwksUri']) {
      if (!registration[key].startsWith(registration.issuer + '/')) throw Error('issuer mismatch')
    }
  }
}

rows.push({name: 'four-app-config-wire-shapes-and-registration-uniqueness', result: 'PASS'})
writeFileSync(values.output, JSON.stringify({checks: rows.length, results: rows}, null, 2))
console.log('Schema/semantic fixture checks:', rows.length, 'PASS; four app registration IDs unique')
