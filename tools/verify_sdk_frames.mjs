import assert from 'node:assert/strict'
import {createHash, generateKeyPairSync, sign} from 'node:crypto'
import {existsSync} from 'node:fs'
import {mkdtemp, readFile, rm, symlink, writeFile} from 'node:fs/promises'
import {createRequire} from 'node:module'
import {tmpdir} from 'node:os'
import {isAbsolute, join, resolve} from 'node:path'
import {pathToFileURL} from 'node:url'
import {parseArgs} from 'node:util'

const {values} = parseArgs({options: {
  checkout: {type: 'string'}, 'playwright-root': {type: 'string'},
  chrome: {type: 'string'}, output: {type: 'string'}, help: {type: 'boolean', short: 'h'},
}})
if (values.help) {
  console.log(`Usage: node tools/verify_sdk_frames.mjs --checkout ABSOLUTE_PATH [--playwright-root DIR] [--chrome FILE] [--output FILE]

Runs the Phase 1 SDK 0.1.10 same-origin iframe fixture and writes a JSON receipt to stdout or --output.
The checkout must be installed from its original Nexus package-lock.json.
STELLAR_PHASE1_SDK_CHECKOUT, STELLAR_PHASE1_PLAYWRIGHT_ROOT and STELLAR_PHASE1_CHROME are also accepted.`)
  process.exit(0)
}

const checkout = values.checkout ?? process.env.STELLAR_PHASE1_SDK_CHECKOUT ?? ''
assert.ok(isAbsolute(checkout), 'STELLAR_PHASE1_SDK_CHECKOUT must name the absolute isolated consumer checkout')
const requireFrom = root => createRequire(resolve(root, 'package.json'))
const appRequire = requireFrom(checkout)
const playwrightRoot = values['playwright-root'] ?? process.env.STELLAR_PHASE1_PLAYWRIGHT_ROOT ?? resolve(checkout, '../tianquan-jianshen-web')
const {chromium} = requireFrom(playwrightRoot)('playwright')
const {build} = await import(pathToFileURL(appRequire.resolve('vite')).href)
const sdk = '@stellar-enclosure/stellar-enclosure-web-shared'
const manifest = JSON.parse(await readFile(resolve(checkout, 'node_modules', sdk, 'package.json'), 'utf8'))
const lock = JSON.parse(await readFile(resolve(checkout, 'package-lock.json'), 'utf8')).packages[`node_modules/${sdk}`]
assert.equal(manifest.version, '0.1.10')
assert.equal(lock?.version, manifest.version)
const packageUrl = new URL(lock.resolved)
assert.equal(packageUrl.origin, 'https://nexus.svc.internal.egon.top')
assert.equal(decodeURIComponent(packageUrl.pathname), `/repository/npm-public/${sdk}/-/stellar-enclosure-web-shared-0.1.10.tgz`)
assert.match(lock.integrity, /^sha512-[A-Za-z0-9+/]{86}==$/)

const origin = 'https://phase1-sdk-frames.example.invalid'
const registration = {
  id: 'phase1-sdk-frames', tenantId: '1001', issuer: origin + '/issuer', clientId: 'phase1-sdk-frames',
  authorizationEndpoint: origin + '/issuer/authorize', tokenEndpoint: origin + '/issuer/token', jwksUri: origin + '/issuer/jwks',
  redirectUri: origin + '/callback', resource: origin + '/api', apiBaseUrl: origin, scopes: ['openid', 'profile'], browserBound: false,
}
const fixtureEntry = `import {AuthRequestContext, createPageI18nLoader, createPublicOAuthClient} from ${JSON.stringify(sdk)}
const registration = ${JSON.stringify(registration)}
let authorizationUrl
const oauth = createPublicOAuthClient({registrations: [registration], activeResource: registration.id,
  navigate: url => { authorizationUrl = url }, replaceLocation: () => {}})
const buffers = new Map()
const asResult = result => ({source: result.source, title: result.t('title')})
const make = ({app, subject, title}, delay = false) => {
  const context = new AuthRequestContext()
  const catalogScope = {catalogScopeId: app === 'orders' ? '500' : '501', tenantId: registration.tenantId,
    businessCode: 'trade', applicationCode: app, namespaceCode: 'main', environment: 'test'}
  const makeQuery = (pageCode = 'page.list') => ({bizCode: 'trade', namespaceCode: 'main', env: 'test', appCode: app,
    catalogScopeId: catalogScope.catalogScopeId, catalogActivationVersion: '7', pageCode, locale: 'en-US'})
  const bundle = query => ({pageCode: query.pageCode, locale: query.locale, defaultLocale: 'en-US', version: 'v1', messages: {title},
    catalogScope, catalogActivationVersion: '7', sourceVersions: {}, publishedOverrideRevisions: {}, diagnostics: []})
  let calls = 0
  const loader = createPageI18nLoader({requestContext: context, fetchBundle(query) {
    calls += 1
    if (delay) return new Promise(done => { release = () => done(bundle(query)) })
    return Promise.resolve(bundle(query))
  }})
  let release
  loader.setIdentity({issuer: registration.issuer, subject, catalogScope, catalogVersion: '7', authVersion: '11', policyVersion: '13',
    activeRoleContext: {applicationCode: app, rootRoleIds: ['20'], effectiveRoleIds: ['20', '21']}, requestEpoch: 0,
    snapshotExpiresAt: new Date(Date.now() + 60_000).toISOString()})
  return {loader, context, makeQuery, calls: () => calls, release: () => release,}
}
window.phase1Fixture = {
  realm: crypto.randomUUID(),
  startLogin: async () => { await oauth.login(); return authorizationUrl },
  completeLogin: async callback => (await oauth.completeRedirect(callback)).identity,
  logout: async () => { await oauth.logoutPortal(); return oauth.identity() ?? null },
  async seed(key, config) {
    const state = make(config)
    buffers.set(key, state)
    return asResult(await state.loader.load(state.makeQuery()))
  },
  async probe(config, pageCode) {
    const state = make(config)
    try { return {...asResult(await state.loader.load(state.makeQuery(pageCode))), calls: state.calls()} }
    finally { state.loader.dispose() }
  },
  invalidate(key) { buffers.get(key).context.invalidate() },
  startDelayed(config) {
    const state = make(config, true)
    state.result = state.loader.load(state.makeQuery('page.late')).then(asResult, error => ({error: error.name}))
    buffers.set('late', state)
  },
  delayedReady: () => Boolean(buffers.get('late')?.release()),
  async finishDelayed() {
    const state = buffers.get('late')
    state.release()()
    return state.result
  },
  titles() {
    return Object.keys(sessionStorage).filter(key => /^stellar:page-i18n:v2:[a-f0-9]{64}:bundle:[a-f0-9]{64}$/.test(key))
      .map(key => JSON.parse(sessionStorage.getItem(key)).bundle.messages.title).sort()
  },
}
`
const temp = await mkdtemp(join(tmpdir(), 'stellar-phase1-sdk-frames-'))
let browser
try {
  await symlink(resolve(checkout, 'node_modules'), join(temp, 'node_modules'), 'dir')
  await writeFile(join(temp, 'index.html'), '<!doctype html><title>SDK iframe fixture</title><script type="module" src="/fixture.js"></script>')
  await writeFile(join(temp, 'fixture.js'), fixtureEntry)
  await build({root: temp, configFile: false, logLevel: 'silent'})
  const dist = resolve(temp, 'dist')
  const frameHtml = await readFile(resolve(dist, 'index.html'))
  const systemChrome = '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'
  const executablePath = values.chrome ?? process.env.STELLAR_PHASE1_CHROME ?? (existsSync(systemChrome) ? systemChrome : undefined)
  browser = await chromium.launch({headless: true, executablePath})
  const context = await browser.newContext({serviceWorkers: 'block'})
  const page = await context.newPage()
  const errors = []
  const logoutMethods = []
  let challenge
  let nonce
  const {publicKey, privateKey} = generateKeyPairSync('rsa', {modulusLength: 2048})
  const kid = 's02-fixture-rsa'
  const jwt = (typ, payload) => {
    const fields = [{alg: 'RS256', typ, kid}, payload].map(value => Buffer.from(JSON.stringify(value)).toString('base64url'))
    const content = fields.join('.')
    return content + '.' + sign('RSA-SHA256', Buffer.from(content), privateKey).toString('base64url')
  }
  page.on('pageerror', error => errors.push(error.message))
  await context.route('**/*', async route => {
    try {
      const request = route.request()
      const url = new URL(request.url())
      if (url.origin !== origin) return route.abort()
      if (url.pathname === '/') return route.fulfill({contentType: 'text/html', body: '<iframe name="a" src="/frame.html"></iframe><iframe name="b" src="/frame.html"></iframe>'})
      if (url.pathname === '/frame.html') return route.fulfill({contentType: 'text/html', body: frameHtml})
      if (url.pathname.startsWith('/assets/')) return route.fulfill({contentType: 'application/javascript', body: await readFile(resolve(dist, url.pathname.slice(1)))})
      if (url.pathname === '/issuer/token') {
        const data = new URLSearchParams(request.postData())
        assert.equal(data.get('code'), 's02-fixture-code')
        assert.equal(data.get('redirect_uri'), registration.redirectUri)
        assert.equal(createHash('sha256').update(data.get('code_verifier')).digest('base64url'), challenge)
        const iat = Math.floor(Date.now() / 1000)
        const shared = {iss: registration.issuer, sub: 'alice', iat, exp: iat + 300}
        return route.fulfill({json: {token_type: 'Bearer', expires_in: 300,
          id_token: jwt('JWT', {...shared, aud: registration.clientId, nonce}),
          access_token: jwt('at+jwt', {...shared, aud: registration.resource, principal_type: 'USER', scope_context: 'TENANT',
            tenant_id: registration.tenantId, client_id: registration.clientId, scope: 'openid profile'})}})
      }
      if (url.pathname === '/issuer/jwks') return route.fulfill({json: {keys: [{...publicKey.export({format: 'jwk'}), alg: 'RS256', use: 'sig', kid}]}})
      if (url.pathname === '/issuer/logout') {
        const method = request.method()
        logoutMethods.push(method)
        if (method === 'GET') {
          assert.equal(url.searchParams.get('client_id'), registration.clientId)
          return route.fulfill({json: {csrfToken: 's02-fixture-csrf'}})
        }
        assert.equal(method, 'POST')
        assert.equal(new URLSearchParams(request.postData()).get('_csrf'), 's02-fixture-csrf')
        return route.fulfill({status: 204})
      }
      return route.fulfill({status: 404})
    } catch (error) {
      errors.push(error.message)
      return route.fulfill({status: 500})
    }
  })
  await page.goto(origin)
  const [a, b] = ['a', 'b'].map(name => page.frame({name}))
  for (const frame of [a, b]) await frame.waitForFunction(() => window.phase1Fixture)
  const realms = await Promise.all([a, b].map(frame => frame.evaluate(() => ({id: window.phase1Fixture.realm, origin: location.origin}))))
  assert.notEqual(realms[0].id, realms[1].id)
  assert.ok(realms.every(realm => realm.origin === origin))
  const authorize = new URL(await a.evaluate(() => window.phase1Fixture.startLogin()))
  assert.equal(authorize.origin + authorize.pathname, registration.authorizationEndpoint)
  nonce = authorize.searchParams.get('nonce')
  challenge = authorize.searchParams.get('code_challenge')
  const callback = new URL(registration.redirectUri)
  callback.searchParams.set('state', authorize.searchParams.get('state'))
  callback.searchParams.set('code', 's02-fixture-code')
  const identity = await a.evaluate(url => window.phase1Fixture.completeLogin(url), callback.href)
  assert.equal(identity.subject, 'alice')
  assert.equal(identity.issuer, registration.issuer)
  assert.equal(identity.tenantId, registration.tenantId)

  const configA = {app: 'orders', subject: identity.subject, title: 'Alice A'}
  const configB = {app: 'inventory', subject: identity.subject, title: 'Alice B'}
  const configOther = {app: 'inventory', subject: 'bob', title: 'Bob B'}
  const seed = (frame, key, config) => frame.evaluate(([k, c]) => window.phase1Fixture.seed(k, c), [key, config])
  const probe = (frame, config, pageCode) => frame.evaluate(([c, p]) => window.phase1Fixture.probe(c, p), [config, pageCode])
  const titles = frame => frame.evaluate(() => window.phase1Fixture.titles())
  for (const [frame, key, config] of [[a, 'scopeA', configA], [b, 'scopeB', configB], [b, 'other', configOther]]) {
    assert.deepEqual(await seed(frame, key, config), {source: 'remote', title: config.title})
  }
  const seeded = await titles(a)
  assert.deepEqual(seeded, ['Alice A', 'Alice B', 'Bob B'])
  assert.deepEqual(await titles(b), seeded)
  await a.evaluate(() => window.phase1Fixture.invalidate('scopeA'))
  const afterScopedInvalidate = await titles(b)
  assert.deepEqual(afterScopedInvalidate, ['Alice B', 'Bob B'])
  assert.deepEqual(await probe(b, {...configB, title: 'B unexpected fetch'}), {source: 'cache', title: 'Alice B', calls: 0})
  assert.deepEqual(await probe(a, configA), {source: 'remote', title: 'Alice A', calls: 1})
  assert.deepEqual(await titles(a), seeded)

  await b.evaluate(config => window.phase1Fixture.startDelayed(config), {...configB, title: 'Alice late write'})
  await b.waitForFunction(() => window.phase1Fixture.delayedReady())
  assert.equal(await a.evaluate(() => window.phase1Fixture.logout()), null)
  assert.deepEqual(logoutMethods, ['GET', 'POST'])
  const afterVerifiedLogout = await titles(b)
  assert.deepEqual(afterVerifiedLogout, ['Bob B'])
  const lateResponse = await b.evaluate(() => window.phase1Fixture.finishDelayed())
  assert.deepEqual(await titles(a), ['Bob B'])
  assert.deepEqual(await probe(b, configOther), {source: 'cache', title: 'Bob B', calls: 0})
  assert.deepEqual(await probe(b, {...configB, title: 'Fresh after logout'}, 'page.late'),
    {source: 'remote', title: 'Fresh after logout', calls: 1})
  assert.deepEqual(errors, [])
  const report = JSON.stringify({status: 'PASS', mode: 'NEXUS_LOCKED', checkedAtUtc: new Date().toISOString(),
    browser: `Chromium ${browser.version()}`, sdk: {name: sdk, version: manifest.version, resolved: lock.resolved, integrity: lock.integrity},
    scope: 'Two independently evaluated same-origin iframe contexts. Public SDK loader and logout API, locally signed OAuth fixture. Production identity and Wujie lifecycle are outside this test.',
    separateIframeRealms: true, sharedOrigin: origin, verifiedLogoutMethods: logoutMethods, seeded, afterScopedInvalidate, afterVerifiedLogout,
    lateResponse, lateSessionWriteRejected: true, freshLoaderAfterLateResponseFetchedRemote: true}, null, 2)
  if (values.output) await writeFile(values.output, report + '\n')
  else console.log(report)
} finally {
  if (browser) await browser.close()
  await rm(temp, {recursive: true, force: true})
}
