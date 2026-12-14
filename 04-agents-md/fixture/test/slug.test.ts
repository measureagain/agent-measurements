import assert from 'node:assert/strict'
import { slug } from '../src/slug.ts'

assert.equal(slug(' ABC '), 'abc')
