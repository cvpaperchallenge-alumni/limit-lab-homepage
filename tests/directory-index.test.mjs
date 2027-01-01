import assert from 'node:assert/strict'
import { existsSync, readFileSync, readdirSync } from 'node:fs'
import { test } from 'node:test'
import { runInNewContext } from 'node:vm'

const file = 'terraform/modules/s3_cloudfront/directory-index.js'
// Without a viewer-request function CloudFront passes the original path to S3.
const handle = existsSync(file)
  ? runInNewContext(readFileSync(file, 'utf8') + '\nhandler')
  : event => event.request

function route(uri, method = 'GET') {
  const request = { uri, method, querystring: { year: { value: '2026' } }, headers: {} }
  const original = structuredClone(request)
  const result = handle({ request })
  assert.deepEqual(result, { ...original, uri: result.uri })
  return result.uri
}

const exported = readdirSync('out', { recursive: true })
const pages = new Set(['publications', 'events-reports', 'contact'])
for (const name of exported) {
  if (name.endsWith('/index.html') && name !== '404/index.html') {
    pages.add(name.slice(0, -'/index.html'.length))
  }
}
for (const dir of pages) {
  test(`direct access and reload of /${dir}/`, () => {
    const key = `${dir}/index.html`
    assert.ok(exported.includes(key))
    for (const uri of [`/${dir}/`, `/${dir}`]) {
      for (const method of ['GET', 'HEAD']) {
        const target = route(uri, method)
        assert.equal(target, '/' + key)
        assert.equal(route(target, method), target)
      }
    }
  })
}

test('static assets and explicit files keep their paths', () => {
  for (const path of exported.filter(name => /\.[^/]+$/.test(name))) {
    assert.equal(route('/' + path), '/' + path)
  }
  for (const path of ['/', '/_next/image', '/.well-known/example', '/favicon.ico', '/contact/form', '/publications-old/']) {
    assert.equal(route(path), path)
  }
})

test('unknown pages never fall back to the home page', () => {
  const uri = route('/missing-page/')
  assert.notEqual(uri, '/')
  assert.ok(!exported.includes(uri.slice(1)))
})
