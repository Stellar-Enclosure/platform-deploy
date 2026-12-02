import assert from 'node:assert/strict'
import {createHash, generateKeyPairSync, sign} from 'node:crypto'
import {readFile} from 'node:fs/promises'
import {createRequire} from 'node:module'
import {resolve} from 'node:path'

const cwd = process.cwd()
const repoByApp = {portal: 'portal', jianshen: 'tianquan-jianshen-web', yuheng: 'yuheng-web', tianshu: 'tianshu-web'}
const distOverride = process.env.STELLAR_PHASE2_DIST_MAP ? JSON.parse(process.env.STELLAR_PHASE2_DIST_MAP) : {}
const playwright = createRequire(resolve(process.env.STELLAR_PHASE2_PLAYWRIGHT_ROOT ?? resolve(cwd, 'tianquan-jianshen-web'), 'package.json'))('playwright')
const catalog = JSON.parse(await readFile(resolve(cwd, 'platform-deploy/docs/egon/spec/2026-12-02-tenant-ingress-phase0/config-snapshots.example.json'), 'utf8'))
const appOrigin = new URL(catalog.portal.windowConfig.oauthConfig.registrations[0].redirectUri).origin
const issuer = catalog.portal.windowConfig.oauthConfig.registrations[0].issuer
const {publicKey, privateKey} = generateKeyPairSync('rsa', {modulusLength: 2048})
const kid = 'phase2-fixture'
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
const browser = await playwright.chromium.launch({headless: true, executablePath: process.env.STELLAR_PHASE2_CHROME ?? '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'})
const publicBundle = url => ({pageCode:'tianshu.auth',locale:url.searchParams.get('locale')??'zh-CN',defaultLocale:'zh-CN',version:'phase2-fixture',messages:{'auth.login':'统一身份登录','auth.title':'登录','auth.description':'本地协议夹具'}})
const outcomes = []
try {
  for (const [app, repo] of Object.entries(repoByApp)) {
    const base = `/${app}/`
    const cfg = catalog[app].windowConfig
    const registration = (cfg.oauthConfig.registrations ?? cfg.oauthConfig.workspaces.yuheng)[0]
    const dist = resolve(distOverride[app] ?? resolve(cwd, repo, 'dist'))
    const index = await readFile(resolve(dist, 'index.html'), 'utf8')
    assert.ok(index.includes(`src="${base}config.js"`), `${app}: dist config.js URL`)
    assert.ok(index.includes(`href="${base}favicon.png"`) && index.includes(`src="${base}assets/`), `${app}: dist static prefix`)
    assert.match(await readFile(resolve(dist, 'config.js'), 'utf8'), /^\/\/[^\n]*\n$/)
    const context = await browser.newContext({locale: 'zh-CN'})
    const pageErrors = []
    const routeErrors = []
    const networkErrors = []
    const observed = {api: [], config: [], assets: [], callback: [], authorize: [], token: [], jwks: []}
    const codes = new Map()
    const page = await context.newPage()
    page.on('pageerror', e => pageErrors.push(e.message))
    page.on('requestfailed', r => networkErrors.push({url:r.url(),error:r.failure()?.errorText}))
    await context.route('**/*', async route => {
      try {
        const req = route.request()
        const url = new URL(req.url())
        if (url.origin === issuer) {
          const headers = {'access-control-allow-origin': appOrigin, 'access-control-allow-methods': 'GET,POST,OPTIONS', 'access-control-allow-headers': 'content-type'}
          if (req.method() === 'OPTIONS') return route.fulfill({status: 204, headers})
          if (url.pathname === '/oauth2/authorize') {
            const redirect = new URL(url.searchParams.get('redirect_uri'))
            assert.equal(redirect.href, registration.redirectUri)
            assert.equal(url.searchParams.get('client_id'), registration.clientId)
            assert.equal(url.searchParams.get('resource'), registration.resource)
            assert.equal(url.searchParams.get('code_challenge_method'), 'S256')
            const code = `code-${app}-${codes.size}`
            codes.set(code, {nonce: url.searchParams.get('nonce'), challenge: url.searchParams.get('code_challenge')})
            redirect.searchParams.set('code', code)
            redirect.searchParams.set('state', url.searchParams.get('state'))
            redirect.searchParams.set('iss', issuer)
            observed.authorize.push(redirect.pathname)
            // Chrome/Playwright on this host stalls synthetic cross-origin 302, reproduced without any application.
            // Simulate the authorization server's final browser navigation with a fixture document.
            return route.fulfill({status: 200, contentType: 'text/html', body: `<script>location.replace(${JSON.stringify(redirect.href)})</script>`})
          }
          if (url.pathname === '/oauth2/token') {
            const body = new URLSearchParams(req.postData() ?? '')
            const issued = codes.get(body.get('code'))
            assert.ok(issued, 'code issued by fixture')
            assert.equal(body.get('redirect_uri'), registration.redirectUri)
            assert.equal(body.get('client_id'), registration.clientId)
            assert.equal(body.get('resource'), registration.resource)
            assert.equal(createHash('sha256').update(body.get('code_verifier')).digest('base64url'), issued.challenge)
            const iat = Math.floor(Date.now() / 1000)
            const common = {iss: issuer, sub: 'phase2-fixture-user', iat, exp: iat + 300}
            const id_token = jwt('JWT', {...common, aud: registration.clientId, nonce: issued.nonce, name: 'Phase 2 fixture'})
            const access_token = jwt('at+jwt', {...common, aud: registration.resource, principal_type: 'USER', scope_context: 'TENANT',
              tenant_id: registration.tenantId, client_id: registration.clientId, scope: registration.scopes.join(' ')})
            observed.token.push(new URL(body.get('redirect_uri')).pathname)
            return route.fulfill({status: 200, headers, json: {id_token, access_token, token_type: 'Bearer', expires_in: 300}})
          }
          if (url.pathname === '/.well-known/jwks.json') {
            observed.jwks.push(url.pathname)
            return route.fulfill({status: 200, headers, json: {keys: [jwk]}})
          }
          return route.fulfill({status: 404, headers})
        }
        if (url.origin !== appOrigin) return route.abort()
        if (url.pathname === `${base}config.js`) {
          observed.config.push(url.pathname)
          return route.fulfill({status: 200, contentType: mime.js, body: `window.__STELLAR_CONFIG__ = ${JSON.stringify(cfg)};`})
        }
        if (url.pathname.startsWith(`${base}api/`)) {
          if (url.pathname === '/tianshu/api/v1/tianshu/i18n/public/bundle') return route.fulfill({status:200,json:{success:true,data:publicBundle(url)}})
          if (url.pathname === expectedApis[app]) assert.match(req.headers().authorization ?? '', /^Bearer \S+$/)
          observed.api.push(url.pathname)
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
      await page.goto(appOrigin + base, {waitUntil: 'domcontentloaded', timeout: 15_000})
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
      assert.deepEqual(observed.jwks, ['/.well-known/jwks.json'])
      assert.ok(observed.api.includes(expectedApis[app]), `${app}: expected ${expectedApis[app]}, observed ${JSON.stringify(observed)}`)
      outcomes.push({app, navbarBase: base, authorizationRedirect: observed.authorize[0], api: [...new Set(observed.api)], config: [...new Set(observed.config)], loadedAssets: new Set(observed.assets).size})
    } catch (error) {
      console.error(JSON.stringify({app, error: error.message, pageErrors, routeErrors, networkErrors, observed, browserPath: new URL(page.url()).pathname, preview: (await page.locator('body').innerText({timeout: 2_000}).catch(() => '')).slice(0, 200)}, null, 2))
      throw error
    } finally { await context.close() }
  }
  const sharedTab = await browser.newContext({locale: 'zh-CN'})
  const tab = await sharedTab.newPage()
  const generated = new Map()
  const tabErrors = []
  const roots = new Map(Object.entries(repoByApp).map(([app, repo]) => [app, resolve(distOverride[app] ?? resolve(cwd, repo, 'dist'))]))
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
      if (url.pathname === '/phase2-fixture/') return route.fulfill({status: 200, contentType: 'text/html', body: '<title>Fixture application origin</title>'})
      const [, app] = url.pathname.split('/')
      const dist = roots.get(app)
      if (!dist) throw Error(`Unexpected shared-tab path ${url.pathname}`)
      const relative = url.pathname.slice(app.length + 2)
      if (relative === 'config.js') return route.fulfill({status: 200, contentType: mime.js, body: `window.__STELLAR_CONFIG__ = ${JSON.stringify(catalog[app].windowConfig)};`})
      if (url.pathname === '/tianshu/api/v1/tianshu/i18n/public/bundle') return route.fulfill({status:200,json:{success:true,data:publicBundle(url)}})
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
    for (const app of Object.keys(repoByApp)) {
      await tab.goto(`${appOrigin}/${app}/`, {waitUntil: 'domcontentloaded'})
      if (app !== 'portal') await tab.getByRole('button', {name: /统一身份登录/}).first().click({timeout: 8_000})
      await tab.waitForURL(url => url.origin === issuer && url.pathname === '/oauth2/authorize', {timeout: 8_000})
    }
    await tab.goto(appOrigin + '/phase2-fixture/')
    const activeTransactions = () => tab.evaluate(() => Object.keys(sessionStorage).filter(key => key.startsWith('stellar.public-oauth.v1.')).sort())
    const before = await activeTransactions()
    const wantBefore = Object.keys(repoByApp).map(app => `stellar.public-oauth.v1.${app}-path-v1`).sort()
    assert.deepEqual(before, wantBefore)
    await tab.goto(generated.get('portal-path-v1'))
    await tab.getByText('无法完成登录', {exact: true}).waitFor({timeout: 8_000})
    const after = await activeTransactions()
    assert.deepEqual(after, wantBefore.filter(key => !key.endsWith('portal-path-v1')))
    assert.deepEqual(tabErrors, [])
    sharedTransactionCheck = {before, after, callback: 'Portal rejected callback consumed only the Portal transaction'}
  } finally { await sharedTab.close() }
  console.log(JSON.stringify({outcomes, sharedTransactionCheck, mode: 'NEXUS_LOCKED', staticPathStatus: 'PASS', issuer, fixtureNavigation: 'HTML location.replace; synthetic 302 independently stalled in host Chrome', scope: 'Compiled static dist in Chromium; issuer responses and APIs intercepted locally; not live backend or proxy acceptance'}, null, 2))
} finally { await browser.close() }
