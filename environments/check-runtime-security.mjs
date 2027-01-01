import assert from 'node:assert/strict'
import { createRequire } from 'node:module'
import { brotliCompressSync, brotliDecompressSync } from 'node:zlib'

const require = createRequire(import.meta.url)
const [major, minor] = process.versions.node.split('.').map(Number)
assert(major === 24 && minor >= 24, `Node.js 24.24.0 以上の 24 系が必要です。現在は ${process.version} です。`)

const next = require('next/package.json').version
const [nextMajor, nextMinor, nextPatch] = next.split('.').map(Number)
assert(nextMajor === 15 && (nextMinor > 5 || (nextMinor === 5 && nextPatch >= 31)), `Next.js 15.5.31 以上の 15 系が必要です。現在は ${next} です。`)

const input = Buffer.from('Brotli regression')
assert.deepEqual(brotliDecompressSync(brotliCompressSync(input)), input)
console.log(`Node.js ${process.version} / Next.js ${next} / Brotli OK`)
