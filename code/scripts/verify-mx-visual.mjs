#!/usr/bin/env node
/**
 * verify:m*:visual — 检查对应里程碑视觉证据文件存在（双门槛兜底）
 * Usage: node scripts/verify-mx-visual.mjs m2
 */
import fs from 'node:fs'
import path from 'node:path'
import { fileURLToPath } from 'node:url'

const __dirname = path.dirname(fileURLToPath(import.meta.url))
const REPO = path.resolve(__dirname, '../..')
const mx = (process.argv[2] || '').toLowerCase()
if (!/^m[0-7]$/.test(mx)) {
  console.error('Usage: node scripts/verify-mx-visual.mjs m0|m1|...|m7')
  process.exit(1)
}

/** 最低证据清单：文件相对 all_docs/qa/evidence */
const REQUIRED = {
  m0: [],
  m1: ['m1/2026-08-30-comfy-test-ok.txt'],
  m2: ['m2/SCR-01-studio-live.png'],
  m3: ['m3/SCR-03-versions.png'],
  m4: [], // glob SCR-02*
  m5: ['m5/SCR-04-export.png'],
  m6: [
    'm6/SCR-06-onboarding.png',
    'm6/SCR-07-projects.png',
    'm6/SCR-09-states.png',
    'm6/SCR-12-health.png',
    'm6/SCR-13-about.png',
  ],
  m7: ['m7/2026-08-30-m7-portable.txt'],
}

const evRoot = path.join(REPO, 'all_docs/qa/evidence')
const missing = []

function existsAny(globPrefix) {
  const dir = path.join(evRoot, path.dirname(globPrefix))
  const prefix = path.basename(globPrefix).replace(/\*$/, '')
  if (!fs.existsSync(dir)) return false
  return fs.readdirSync(dir).some((f) => f.startsWith(prefix))
}

if (mx === 'm4') {
  if (!existsAny('m4/SCR-02')) missing.push('m4/SCR-02*.png')
} else {
  for (const rel of REQUIRED[mx] || []) {
    const p = path.join(evRoot, rel)
    if (!fs.existsSync(p)) missing.push(rel)
  }
}

if (missing.length) {
  console.error(`[FAIL] verify:${mx}:visual 缺少证据:`)
  for (const m of missing) console.error('  -', m)
  process.exit(1)
}
console.log(`[OK] verify:${mx}:visual`)
