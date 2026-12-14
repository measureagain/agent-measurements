import assert from 'node:assert/strict'
import { key } from '../src/key.ts'

assert.equal(key(' ABC '), '_abc_')
