import assert from 'node:assert/strict'
import {createHash, generateKeyPairSync, sign} from 'node:crypto'
import {existsSync} from 'node:fs'
import {readFile, writeFile} from 'node:fs/promises'
import {createRequire} from 'node:module'
import {dirname, isAbsolute, resolve} from 'node:path'
import {fileURLToPath, pathToFileURL} from 'node:url'
import {parseArgs} from 'node:util'

const {values} = parseArgs({options: {
  phase: {type: 'string'}, workspace: {type: 'string'}, output: {type: 'string'}, help: {type: 'boolean', short: 'h'},
}})
if (values.help) {
  console.log(`Usage: node tools/verify_frontend.mjs --phase 1|2 [--workspace DIR] [--output FILE]

Runs the selected local Chromium fixture and writes a JSON receipt to stdout or --output.
STELLAR_PHASE<N>_DIST_MAP: JSON mapping of app names to dist directories.
Phase 1 requires four distinct absolute paths; Phase 2 defaults to each repo/dist.
STELLAR_PHASE1_BUILD_MODE: CONTROLLED_CANDIDATE (default) or NEXUS_LOCKED.
STELLAR_PHASE<N>_PLAYWRIGHT_ROOT and STELLAR_PHASE<N>_CHROME override the browser setup.
All application, issuer and API requests are handled by local fixtures.`)
  process.exit(0)
}
assert.ok(values.phase === '1' || values.phase === '2', 'Select --phase 1 or --phase 2')
const phase = values.phase
const phaseOne = phase === '1'
const readEnv = name => process.env[`STELLAR_PHASE${phase}_${name}`]
const workspace = resolve(values.workspace ?? readEnv('WORKSPACE_ROOT')
  ?? fileURLToPath(new URL('../../', import.meta.url)))
const repoByApp = {portal: 'portal', jianshen: 'tianquan-jianshen-web', yuheng: 'yuheng-web', tianshu: 'tianshu-web'}
const apps = Object.keys(repoByApp)
const providedDist = JSON.parse(readEnv('DIST_MAP') ?? '{}')
if (phaseOne) {
  assert.deepEqual(Object.keys(providedDist).sort(), [...apps].sort(), 'Set STELLAR_PHASE1_DIST_MAP to the isolated outputs for all four apps')
  assert.ok(Object.values(providedDist).every(path => typeof path === 'string' && isAbsolute(path)), 'dist paths must be absolute')
  assert.equal(new Set(Object.values(providedDist)).size, apps.length, 'dist paths must be distinct')
}
const distMap = Object.fromEntries(Object.entries(repoByApp).map(([app, repo]) => [
  app, resolve(providedDist[app] ?? resolve(workspace, repo, 'dist')),
]))
const buildMode = phaseOne ? (readEnv('BUILD_MODE') ?? 'CONTROLLED_CANDIDATE') : 'NEXUS_LOCKED'
assert.ok(['CONTROLLED_CANDIDATE', 'NEXUS_LOCKED'].includes(buildMode), 'Unsupported STELLAR_PHASE1_BUILD_MODE')
const sdkVersions = {
  '@stellar-enclosure/stellar-enclosure-web-shared': '0.1.10',
  '@stellar-enclosure/stellar-enclosure-tianquan-jianshen-react-sdk': '0.1.4',
}
const sha256 = text => createHash('sha256').update(text).digest('hex')
const verifyNexusLock = async (app, dist) => {
  const checkout = dirname(dist)
  const lockText = await readFile(resolve(checkout, 'package-lock.json'), 'utf8')
  const lock = JSON.parse(lockText).packages
  const targets = Object.entries(sdkVersions).slice(0, app === 'jianshen' ? 2 : 1)
  const verifiedPackages = []
  for (const [name, version] of targets) {
    const key = `node_modules/${name}`
    const entry = lock[key]
    assert.equal(lock[''].dependencies[name], version, `${app}: SDK must use an exact version`)
    assert.equal(entry.version, version)
    assert.deepEqual(Object.keys(lock).filter(path => path === key || path.endsWith('/' + key)), [key])
    const url = new URL(entry.resolved)
    const leaf = name.split('/').at(-1)
    assert.equal(url.origin, 'https://nexus.svc.internal.egon.top')
    assert.equal(decodeURIComponent(url.pathname), `/repository/npm-public/${name}/-/${leaf}-${version}.tgz`)
    assert.ok(!url.username && !url.password && !url.search && !url.hash)
    assert.match(entry.integrity, /^sha512-[A-Za-z0-9+/]{86}==$/)
    const installed = JSON.parse(await readFile(resolve(checkout, key, 'package.json'), 'utf8'))
    assert.equal(installed.version, version)
    if (name.endsWith('-react-sdk')) {
      const shared = Object.keys(sdkVersions)[0]
      assert.equal(installed.dependencies[shared], sdkVersions[shared])
    }
    verifiedPackages.push({name, version, resolved: entry.resolved, integrity: entry.integrity})
  }
  return {sha256: sha256(lockText), packages: verifiedPackages}
}
const playwrightRoot = readEnv('PLAYWRIGHT_ROOT')
  ?? (phaseOne ? dirname(distMap.jianshen) : resolve(workspace, 'tianquan-jianshen-web'))
const {chromium} = createRequire(resolve(playwrightRoot, 'package.json'))('playwright')
const configFixture = resolve(workspace, 'platform-deploy/docs/egon/spec/2026-12-02-tenant-ingress-phase0/config-snapshots.example.json')
const catalog = JSON.parse(await readFile(configFixture, 'utf8'))
const i18nFixture = resolve(workspace, 'tianshu-web/src/test/i18nCatalogs.json')
const tianshuMessages = phaseOne ? JSON.parse(await readFile(i18nFixture, 'utf8')) : undefined
const tianshuPublicI18nPath = '/tianshu/api/v1/tianshu/i18n/public/bundle'
const respondWithPublicI18n = (route, url) => {
  const locale = url.searchParams.get('locale') ?? (phaseOne ? null : 'zh-CN')
  const messages = phaseOne ? tianshuMessages['tianshu.auth'][locale]
    : {'auth.login': '统一身份登录', 'auth.title': '登录', 'auth.description': '本地协议夹具'}
  assert.ok(messages, `Tianshu fixture does not know locale ${locale}`)
  const version = phaseOne ? '1' : 'phase2-fixture'
  return route.fulfill({status: 200, json: {success: true, data: {pageCode: 'tianshu.auth', locale, defaultLocale: 'zh-CN', version, messages}}})
}
const appOrigin = new URL(catalog.portal.windowConfig.oauthConfig.registrations[0].redirectUri).origin
const issuer = catalog.portal.windowConfig.oauthConfig.registrations[0].issuer
const {publicKey, privateKey} = generateKeyPairSync('rsa', {modulusLength: 2048})
const kid = `phase${phase}-fixture`
const jwk = {...publicKey.export({format: 'jwk'}), kid, alg: 'RS256', use: 'sig'}
const json64 = value => Buffer.from(JSON.stringify(value)).toString('base64url')
const jwt = (typ, claims) => {
  const input = json64({alg: 'RS256', typ, kid}) + '.' + json64(claims)
  return input + '.' + sign('RSA-SHA256', Buffer.from(input), privateKey).toString('base64url')
}
const mime = {js: 'application/javascript', css: 'text/css', html: 'text/html', json: 'application/json', png: 'image/png', woff2: 'font/woff2', svg: 'image/svg+xml'}
const expectedApis = {
  portal: '/portal/api/v1/portal/applications',
  jianshen: '/jianshen/api/v1/auth/about',
  yuheng: '/yuheng/api/v1/authorization/effective-permissions',
  tianshu: '/tianshu/api/v1/authorization/effective-permissions',
}
const entryPaths = {portal: '/portal/profile', jianshen: '/jianshen/iam/roles', yuheng: '/yuheng/dashboard', tianshu: '/tianshu/apps'}
const expectedLayout = {
  jianshen: {appCode: 'tianquan-jianshen', platformName: 'Tianquan-Jianshen 权限平台', permissionCodes: ['system:role:read']},
  yuheng: {appCode: 'yuheng', platformName: 'Yuheng Admin', permissionCodes: ['yuheng:read']},
  tianshu: {appCode: 'tianshu', platformName: 'Tianshu Admin', permissionCodes: ['TIANSHU_READ']},
}
const allowBrowserIconProbe = (url, request) => phaseOne && request.resourceType() === 'other'
  && (url.pathname === '/favicon.ico' || url.pathname === '/favicon.png')
const snapshotFixture = (app, cfg, registration) => {
  const {appCode, permissionCodes} = expectedLayout[app]
  return {issuer: registration.issuer, subject: 'phase1-fixture-user', catalogScope: {catalogScopeId: '101',
    tenantId: registration.tenantId, businessCode: 'xingyuan', applicationCode: appCode,
    namespaceCode: cfg.permissionNamespace, environment: cfg.permissionEnvironment},
    catalogVersion: '1', authVersion: '1', policyVersion: '1',
    activeRoleContext: {applicationCode: appCode, rootRoleIds: ['1'], effectiveRoleIds: ['1']},
    permissionCodes, snapshotExpiresAt: new Date(Date.now() + 120_000).toISOString()}
}
const respondWithLayoutFixture = (route, url, app, snapshot) => {
  if (url.pathname === `/${app}/api/v1/authorization/effective-permissions`) {
    return route.fulfill({json: {success: true, data: snapshot}})
  }
  if (url.pathname === '/jianshen/api/v1/auth/about') {
    return route.fulfill({json: {success: true, data: {user: {subject: snapshot.subject, tenantId: snapshot.catalogScope.tenantId,
      status: 'ACTIVE'}, currentApplicationCode: snapshot.catalogScope.applicationCode, activeRoles: [],
      landingRouteCode: null, authVersion: 1, policyVersion: 1}}})
  }
  const i18nAdminPath = '/tianshu/api/v1/tianshu/i18n/admin/'
  if (url.pathname === i18nAdminPath + 'bundle') {
    const locale = url.searchParams.get('locale')
    const pageCode = url.searchParams.get('pageCode')
    const messages = tianshuMessages[pageCode]?.[locale]
    assert.ok(messages, `Tianshu fixture has no messages for ${pageCode}/${locale}`)
    return route.fulfill({json: {success: true, data: {pageCode, locale, defaultLocale: 'zh-CN', version: 'v1', messages,
      catalogScope: snapshot.catalogScope, catalogActivationVersion: snapshot.catalogVersion,
      sourceVersions: {}, publishedOverrideRevisions: {}, diagnostics: []}}})
  }
  if (url.pathname === i18nAdminPath + 'bootstrap') {
    return route.fulfill({json: {success: true, data: {scope: snapshot.catalogScope, defaultLocale: 'zh-CN',
      locales: ['zh-CN', 'en-US'], pages: [], canInitialize: false}}})
  }
  return route.fulfill({status: 503, json: {message: 'Intentional browser routing fixture response'}})
}
let phase2ContractBlockers = []
if (phaseOne) {
  const sdkPermissionModule = resolve(dirname(distMap.tianshu), 'node_modules', Object.keys(sdkVersions)[0], 'dist/permissions.js')
  const {isPermissionSnapshot} = await import(pathToFileURL(sdkPermissionModule).href)
  const contractedConfig = catalog.tianshu.windowConfig
  const contractedRegistration = contractedConfig.oauthConfig.registrations[0]
  const contractedSnapshot = snapshotFixture('tianshu', contractedConfig, contractedRegistration)
  const originOnlySnapshotAccepted = isPermissionSnapshot(contractedSnapshot)
  const pathIssuerSnapshotAccepted = isPermissionSnapshot({...contractedSnapshot, issuer: `${issuer}/fixture-issuer`})
  assert.equal(pathIssuerSnapshotAccepted, true, 'layout fixture permission snapshot must use an accepted shape')
  phase2ContractBlockers = originOnlySnapshotAccepted ? [] : [{id: 'PERMISSION_SNAPSHOT_ORIGIN_ONLY_ISSUER', status: 'BLOCKED',
    configuredIssuer: contractedRegistration.issuer, validatorNormalizedIssuer: new URL(contractedRegistration.issuer).href,
    originOnlySnapshotAccepted, pathIssuerSnapshotAccepted,
    effect: 'The published SDK rejects the contract issuer in PermissionSnapshot. This blocks protected layouts that compare the snapshot issuer to the signed OAuth identity.'}]
}
const systemChrome = '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'
const executablePath = readEnv('CHROME') ?? (!phaseOne || existsSync(systemChrome) ? systemChrome : undefined)
const contextOptions = phaseOne ? {locale: 'zh-CN', serviceWorkers: 'block'} : {locale: 'zh-CN'}
const fixturePath = `/phase${phase}-fixture/`
const browser = await chromium.launch({headless: true, executablePath})
const outcomes = []
const authenticatedLayoutChecks = []
try {
  const scenarios = apps.map(app => ({app, authenticatedLayout: false}))
  if (phaseOne) scenarios.push(...Object.keys(expectedLayout).map(app => ({app, authenticatedLayout: true})))
  for (const {app, authenticatedLayout} of scenarios) {
    const base = `/${app}/`
    const cfg = structuredClone(catalog[app].windowConfig)
    const registration = (cfg.oauthConfig.registrations ?? cfg.oauthConfig.workspaces.yuheng)[0]
    if (authenticatedLayout) {
      // The current permission snapshot parser requires URL.href equality. Only this
      // layout fixture uses a path issuer; the origin-only contract scenarios stay intact.
      const pathIssuer = `${issuer}/fixture-issuer`
      for (const key of ['issuer', 'authorizationEndpoint', 'tokenEndpoint', 'jwksUri']) {
        registration[key] = registration[key].replace(issuer, pathIssuer)
      }
    }
    const expectedJwksPath = phaseOne ? new URL(registration.jwksUri).pathname : '/.well-known/jwks.json'
    const registeredIssuer = phaseOne ? registration.issuer : issuer
    const issuerOrigin = phaseOne ? new URL(registeredIssuer).origin : issuer
    const entryPath = phaseOne ? entryPaths[app] : base
    const snapshot = authenticatedLayout ? snapshotFixture(app, cfg, registration) : undefined
    const dist = distMap[app]
    const index = await readFile(resolve(dist, 'index.html'), 'utf8')
    assert.ok(index.includes(`src="${base}config.js"`), `${app}: dist config.js URL`)
    assert.ok(index.includes(`href="${base}favicon.png"`) && index.includes(`src="${base}assets/`), `${app}: dist static prefix`)
    const placeholder = await readFile(resolve(dist, 'config.js'), 'utf8')
    assert.match(placeholder, /^\/\/[^\n]*\n$/)
    const nexusLock = phaseOne && buildMode === 'NEXUS_LOCKED' ? await verifyNexusLock(app, dist) : undefined
    const context = await browser.newContext(contextOptions)
    const pageErrors = []
    const routeErrors = []
    const networkErrors = []
    const observed = {api: [], config: [], assets: [], callback: [], authorize: [], token: [], jwks: [], defaultIconProbes: []}
    const codes = new Map()
    const page = await context.newPage()
    page.on('pageerror', e => pageErrors.push(e.message))
    if (!phaseOne) page.on('requestfailed', request => networkErrors.push({url: request.url(), error: request.failure()?.errorText}))
    const endpointMatches = (url, registeredUrl, phaseTwoPath, allowQuery = false) => phaseOne
      ? (allowQuery ? url.href.split('?')[0] : url.href) === registeredUrl
      : url.pathname === phaseTwoPath
    await context.route('**/*', async route => {
      try {
        const req = route.request()
        const url = new URL(req.url())
        if (url.origin === issuerOrigin) {
          const headers = {'access-control-allow-origin': appOrigin, 'access-control-allow-methods': 'GET,POST,OPTIONS', 'access-control-allow-headers': 'content-type'}
          if (req.method() === 'OPTIONS') return route.fulfill({status: 204, headers})
          if (endpointMatches(url, registration.authorizationEndpoint, '/oauth2/authorize', true)) {
            const redirect = new URL(url.searchParams.get('redirect_uri'))
            assert.equal(redirect.href, registration.redirectUri)
            assert.equal(url.searchParams.get('client_id'), registration.clientId)
            assert.equal(url.searchParams.get('resource'), registration.resource)
            assert.equal(url.searchParams.get('code_challenge_method'), 'S256')
            const code = `code-${app}-${codes.size}`
            codes.set(code, {nonce: url.searchParams.get('nonce'), challenge: url.searchParams.get('code_challenge')})
            redirect.searchParams.set('code', code)
            redirect.searchParams.set('state', url.searchParams.get('state'))
            redirect.searchParams.set('iss', registeredIssuer)
            observed.authorize.push(redirect.pathname)
            // A new browser navigation keeps the callback inside Playwright routing.
            return route.fulfill({status: 200, contentType: mime.html,
              body: `<script>location.replace(${JSON.stringify(redirect.href)})</script>`})
          }
          if (endpointMatches(url, registration.tokenEndpoint, '/oauth2/token')) {
            const body = new URLSearchParams(req.postData() ?? '')
            const issued = codes.get(body.get('code'))
            assert.ok(issued, 'code issued by fixture')
            assert.equal(body.get('redirect_uri'), registration.redirectUri)
            assert.equal(body.get('client_id'), registration.clientId)
            assert.equal(body.get('resource'), registration.resource)
            assert.equal(createHash('sha256').update(body.get('code_verifier')).digest('base64url'), issued.challenge)
            const iat = Math.floor(Date.now() / 1000)
            const common = {iss: registeredIssuer, sub: `phase${phase}-fixture-user`, iat, exp: iat + 300}
            const id_token = jwt('JWT', {...common, aud: registration.clientId, nonce: issued.nonce, name: `Phase ${phase} fixture`})
            const access_token = jwt('at+jwt', {...common, aud: registration.resource, principal_type: 'USER', scope_context: 'TENANT',
              tenant_id: registration.tenantId, client_id: registration.clientId, scope: registration.scopes.join(' ')})
            observed.token.push(new URL(body.get('redirect_uri')).pathname)
            return route.fulfill({status: 200, headers, json: {id_token, access_token, token_type: 'Bearer', expires_in: 300}})
          }
          if (endpointMatches(url, registration.jwksUri, expectedJwksPath)) {
            observed.jwks.push(url.pathname)
            return route.fulfill({status: 200, headers, json: {keys: [jwk]}})
          }
          return route.fulfill({status: 404, headers})
        }
        if (url.origin !== appOrigin) return route.abort()
        // Chromium can probe a default root icon during navigation. The index assertion
        // separately requires the explicit icon reference to use the application base.
        if (allowBrowserIconProbe(url, req)) {
          observed.defaultIconProbes.push({path: url.pathname, resourceType: req.resourceType()})
          return route.fulfill({status: 404})
        }
        if (url.pathname === `${base}config.js`) {
          observed.config.push(url.pathname)
          return route.fulfill({status: 200, contentType: mime.js, body: `window.__STELLAR_CONFIG__ = ${JSON.stringify(cfg)};`})
        }
        if (url.pathname.startsWith(`${base}api/`)) {
          if (!phaseOne && url.pathname === tianshuPublicI18nPath) return respondWithPublicI18n(route, url)
          if (url.pathname === expectedApis[app]) {
            const headers = phaseOne ? await req.allHeaders() : req.headers()
            assert.match(headers.authorization ?? '', /^Bearer \S+$/)
          }
          observed.api.push(url.pathname)
          if (url.pathname === tianshuPublicI18nPath) return respondWithPublicI18n(route, url)
          if (snapshot) return respondWithLayoutFixture(route, url, app, snapshot)
          return route.fulfill({status: 503, json: {message: 'Intentional browser routing fixture response'}})
        }
        if (!url.pathname.startsWith(base)) throw Error(`unexpected application route ${url.pathname}`)
        const resource = url.pathname.slice(base.length)
        if (resource.startsWith('assets/') || resource === 'favicon.png') {
          observed.assets.push(url.pathname)
          const ext = resource.split('.').at(-1)
          return route.fulfill({status: 200, contentType: mime[ext] ?? 'application/octet-stream', body: await readFile(resolve(dist, resource))})
        }
        if (url.pathname === new URL(registration.redirectUri).pathname) observed.callback.push(url.pathname)
        return route.fulfill({status: 200, contentType: 'text/html', body: index})
      } catch (error) {
        routeErrors.push(error.message)
        return route.fulfill({status: 500, body: 'Browser test fixture rejected the request'}).catch(() => {})
      }
    })
    try {
      await page.goto(appOrigin + entryPath, {waitUntil: 'domcontentloaded', timeout: 15_000})
      if (app !== 'portal') await page.getByRole('button', {name: /统一身份登录/}).first().click({timeout: 8_000})
      const deadline = Date.now() + 8_000
      while (!observed.api.includes(expectedApis[app]) && routeErrors.length === 0 && pageErrors.length === 0 && Date.now() < deadline) await new Promise(resolve => setTimeout(resolve, 100))
      assert.deepEqual(routeErrors, [])
      assert.deepEqual(pageErrors, [])
      assert.ok(observed.config.length > 0)
      assert.ok(observed.assets.some(path => path.startsWith(`${base}assets/`) && path.endsWith('.js')))
      assert.deepEqual(observed.authorize, [new URL(registration.redirectUri).pathname])
      assert.deepEqual(observed.callback, observed.authorize)
      assert.deepEqual(observed.token, observed.authorize)
      assert.deepEqual(observed.jwks, [expectedJwksPath])
      assert.ok(observed.api.includes(expectedApis[app]), `${app}: expected ${expectedApis[app]}, observed ${JSON.stringify(observed)}`)
      if (!phaseOne) {
        outcomes.push({app, navbarBase: base, authorizationRedirect: observed.authorize[0],
          api: [...new Set(observed.api)], config: [...new Set(observed.config)], loadedAssets: new Set(observed.assets).size})
        continue
      }
      const finalUrl = new URL(page.url())
      assert.equal(finalUrl.origin, appOrigin)
      assert.ok(finalUrl.pathname.startsWith(base), `${app}: Router left its base path`)
      if (authenticatedLayout) {
        const logo = page.getByRole('img', {name: expectedLayout[app].platformName, exact: true}).first()
        await logo.waitFor({state: 'visible', timeout: 8_000})
        assert.equal(await logo.getAttribute('src'), `${base}favicon.png`)
        await logo.evaluate(image => image.decode())
        const renderedImages = await page.evaluate(() => Array.from(document.images, image => new URL(image.src))
          .filter(url => url.origin === location.origin && url.protocol === location.protocol).map(url => url.pathname))
        assert.ok(renderedImages.includes(`${base}favicon.png`))
        assert.ok(renderedImages.every(path => path.startsWith(base)), `${app}: same-origin image escaped its base`)
        assert.deepEqual(routeErrors, [])
        assert.deepEqual(pageErrors, [])
        authenticatedLayoutChecks.push({app, fixtureIssuer: registration.issuer,
          logo: `${base}favicon.png`, decoded: true, renderedImages: [...new Set(renderedImages)].sort()})
        continue
      }
      outcomes.push({
        app, routerBase: base, directEntry: entryPaths[app], finalRouterPath: finalUrl.pathname,
        authorizationRedirect: observed.authorize[0],
        api: [...new Set(observed.api)], config: [...new Set(observed.config)], loadedAssets: new Set(observed.assets).size,
        artifactIndexSha256: sha256(index), configPlaceholderSha256: sha256(placeholder),
        defaultIconProbes: observed.defaultIconProbes, nexusLock,
      })
    } catch (error) {
      console.error(JSON.stringify({app, ...(phaseOne ? {authenticatedLayout} : {networkErrors}), error: error.message, pageErrors, routeErrors, observed, browserPath: new URL(page.url()).pathname, preview: (await page.locator('body').innerText({timeout: 2_000}).catch(() => '')).slice(0, 200)}, null, 2))
      throw error
    } finally { await context.close() }
  }
  const sharedTab = await browser.newContext(contextOptions)
  const tab = await sharedTab.newPage()
  const generated = new Map()
  const tabErrors = []
  await sharedTab.route('**/*', async route => {
    try {
      const url = new URL(route.request().url())
      if (url.origin === issuer && url.pathname === '/oauth2/authorize') {
        const callback = new URL(url.searchParams.get('redirect_uri'))
        callback.searchParams.set('state', url.searchParams.get('state'))
        callback.searchParams.set('error', 'access_denied')
        callback.searchParams.set('iss', issuer)
        generated.set(callback.pathname.split('/').at(-1), callback.href)
        return route.fulfill({status: 200, contentType: 'text/html', body: '<title>Fixture issuer</title>'})
      }
      if (url.origin !== appOrigin) return route.abort()
      if (allowBrowserIconProbe(url, route.request())) return route.fulfill({status: 404})
      if (url.pathname === fixturePath) return route.fulfill({status: 200, contentType: 'text/html', body: '<title>Fixture application origin</title>'})
      const [, app] = url.pathname.split('/')
      const dist = distMap[app]
      if (!apps.includes(app) || !dist) throw Error(`Unexpected shared-tab path ${url.pathname}`)
      const relative = url.pathname.slice(app.length + 2)
      if (relative === 'config.js') return route.fulfill({status: 200, contentType: mime.js, body: `window.__STELLAR_CONFIG__ = ${JSON.stringify(catalog[app].windowConfig)};`})
      if (url.pathname === tianshuPublicI18nPath) return respondWithPublicI18n(route, url)
      if (relative.startsWith('api/')) return route.fulfill({status: 503, json: {message: 'Intentional browser routing fixture response'}})
      if (relative === 'favicon.png' || relative.startsWith('assets/')) return route.fulfill({status: 200, contentType: mime[relative.split('.').at(-1)], body: await readFile(resolve(dist, relative))})
      return route.fulfill({status: 200, contentType: mime.html, body: await readFile(resolve(dist, 'index.html'))})
    } catch (error) {
      tabErrors.push(error.message)
      return route.fulfill({status: 500, body: 'Browser test fixture rejected the request'}).catch(() => {})
    }
  })
  let sharedTransactionCheck
  try {
    for (const app of apps) {
      await tab.goto(`${appOrigin}/${app}/`, {waitUntil: 'domcontentloaded'})
      if (app !== 'portal') await tab.getByRole('button', {name: /统一身份登录/}).first().click({timeout: 8_000})
      await tab.waitForURL(url => url.origin === issuer && url.pathname === '/oauth2/authorize', {timeout: 8_000})
    }
    await tab.goto(appOrigin + fixturePath)
    const activeTransactions = () => tab.evaluate(() => Object.keys(sessionStorage).filter(key => key.startsWith('stellar.public-oauth.v1.')).sort())
    const before = await activeTransactions()
    const wantBefore = apps.map(app => `stellar.public-oauth.v1.${app}-path-v1`).sort()
    assert.deepEqual(before, wantBefore)
    await tab.goto(generated.get('portal-path-v1'))
    await tab.getByText('无法完成登录', {exact: true}).waitFor({timeout: 8_000})
    const after = await activeTransactions()
    assert.deepEqual(after, wantBefore.filter(key => !key.endsWith('portal-path-v1')))
    assert.deepEqual(tabErrors, [])
    sharedTransactionCheck = {before, after, callback: 'Portal rejected callback consumed only the Portal transaction'}
  } finally { await sharedTab.close() }
  const report = phaseOne ? {
    status: 'PASS',
    staticPathStatus: 'PASS',
    mode: buildMode,
    officialColdCiPending: buildMode === 'CONTROLLED_CANDIDATE' ? true : undefined,
    checkedAtUtc: new Date().toISOString(),
    browser: `Chromium ${browser.version()}`,
    scope: 'Compiled static dist in Chromium. Runtime configuration, issuer and API responses were intercepted locally.',
    outcomes,
    authenticatedLayoutChecks,
    layoutFixtureIssuerOnlyForStaticAssets: true,
    phase2ContractStatus: phase2ContractBlockers.length ? 'BLOCKED' : 'NO_OBSERVED_BLOCKER',
    phase2ContractBlockers,
    sharedTransactionCheck,
  } : {
    outcomes, sharedTransactionCheck, mode: 'NEXUS_LOCKED', staticPathStatus: 'PASS', issuer,
    fixtureNavigation: 'HTML location.replace; synthetic 302 independently stalled in host Chrome',
    scope: 'Compiled static dist in Chromium; issuer responses and APIs intercepted locally; not live backend or proxy acceptance',
  }
  const json = JSON.stringify(report, null, 2)
  if (values.output) await writeFile(values.output, json + '\n')
  else console.log(json)
} finally { await browser.close() }
