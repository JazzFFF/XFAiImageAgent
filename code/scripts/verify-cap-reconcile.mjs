#!/usr/bin/env node
/**
 * verify:cap / verify:cap:go — 冻结集 ⊇ 对账表门禁（禁假完成）
 *
 * Usage:
 *   node scripts/verify-cap-reconcile.mjs           # default = verify:cap
 *   node scripts/verify-cap-reconcile.mjs --go      # verify:cap:go
 *   node scripts/verify-cap-reconcile.mjs --mode=cap
 */
import fs from 'node:fs'
import path from 'node:path'
import { fileURLToPath } from 'node:url'

const __dirname = path.dirname(fileURLToPath(import.meta.url))
const CODE_ROOT = path.resolve(__dirname, '..')
const REPO_ROOT = path.resolve(CODE_ROOT, '..')
const FREEZE = path.join(REPO_ROOT, 'all_docs/qa/本期必有CAP冻结.md')
const TABLE = path.join(REPO_ROOT, 'all_docs/qa/CAP-CASE对账表.md')

const args = process.argv.slice(2)
const goMode = args.includes('--go') || args.includes('--mode=go')

function read(p) {
  if (!fs.existsSync(p)) throw new Error(`缺少文件: ${p}`)
  return fs.readFileSync(p, 'utf8')
}

/** Extract CAP-IDs from markdown table rows */
function parseCapIds(md) {
  const ids = new Set()
  for (const line of md.split(/\r?\n/)) {
    const m = line.match(/^\|\s*(CAP-[A-Z]+(?:-[A-Z0-9]+)*)\s*\|/)
    if (m && m[1] !== 'CAP-ID') ids.add(m[1])
  }
  return ids
}

/**
 * Parse reconcile table rows into objects.
 * Columns: CAP-ID | 分期 | 摘录 | CASE | 行为 | 视觉 | 状态 | 备注
 */
function parseTableRows(md) {
  const rows = []
  for (const line of md.split(/\r?\n/)) {
    if (!/^\|\s*CAP-[A-Z]+(?:-[A-Z0-9]+)*\s*\|/.test(line)) continue
    if (/^\|\s*CAP-ID\s*\|/.test(line)) continue
    const cells = line
      .split('|')
      .slice(1, -1)
      .map((c) => c.trim())
    if (cells.length < 7) {
      throw new Error(`对账表行列数不足: ${line}`)
    }
    rows.push({
      id: cells[0],
      phase: cells[1],
      excerpt: cells[2],
      cases: cells[3],
      behavior: cells[4],
      visual: cells[5],
      status: cells[6],
      note: cells[7] || '',
      raw: line,
    })
  }
  return rows
}

function normStatus(s) {
  return (s || '').trim()
}

function isDefer(row) {
  const s = normStatus(row.status)
  if (s === 'DEFER') return true
  return /用户书面\s*DEFER|书面\s*DEFER/i.test(row.note)
}

function isPass(row) {
  return normStatus(row.status) === 'PASS'
}

function isSoftPass(row) {
  const s = normStatus(row.status)
  // 禁止「软 PASS」：状态写 PASS 但 CASE/行为证据为空占位
  if (s !== 'PASS') return false
  const emptyCase = !row.cases || row.cases === '—' || row.cases === '-'
  const emptyBeh = !row.behavior || row.behavior === '—' || row.behavior === '-'
  if (emptyCase && emptyBeh) return true
  return false
}

function needsVisual(row) {
  // UI / 视觉相关 CAP：视觉列不得长期为空（允许 N/A）
  if (/^CAP-UI-/.test(row.id)) return true
  if (/SCR-|视觉|mock/i.test(row.excerpt + row.note)) return true
  return false
}

function visualMissing(row) {
  const v = (row.visual || '').trim()
  if (!v || v === '—' || v === '-') return true
  if (v.toUpperCase() === 'N/A') return false
  return false
}

const freezeMd = read(FREEZE)
const tableMd = read(TABLE)
if (!tableMd.includes('cap-reconcile:v1')) {
  console.error('[FAIL] CAP-CASE对账表缺少标记 <!-- cap-reconcile:v1 -->')
  process.exit(1)
}
if (!freezeMd.includes('cap-freeze:v1')) {
  console.error('[FAIL] 本期必有CAP冻结.md 缺少标记 <!-- cap-freeze:v1 -->')
  process.exit(1)
}

const freezeIds = parseCapIds(freezeMd)
const rows = parseTableRows(tableMd)
const byId = new Map()
for (const r of rows) {
  if (byId.has(r.id)) {
    console.error(`[FAIL] 对账表重复 CAP: ${r.id}`)
    process.exit(1)
  }
  byId.set(r.id, r)
}

const errors = []
const warns = []

// 表 ⊇ 冻结集
for (const id of freezeIds) {
  if (!byId.has(id)) {
    errors.push(`冻结 CAP 未出现在对账表: ${id}`)
  }
}

// 冻结行分期不得被偷降（对账表分期须含「本期必有」或等价）
for (const id of freezeIds) {
  const r = byId.get(id)
  if (!r) continue
  if (r.phase && !/本期必有|Wave1|必有/.test(r.phase)) {
    errors.push(`疑似自裁分期（冻结 CAP 分期被改）: ${id} → ${r.phase}`)
  }
}

for (const id of freezeIds) {
  const r = byId.get(id)
  if (!r) continue
  if (isSoftPass(r)) {
    errors.push(`软 PASS（无 CASE/行为证据）: ${id}`)
  }
  if (needsVisual(r) && isPass(r) && visualMissing(r)) {
    errors.push(`视觉双门槛：UI CAP 标 PASS 但视觉列空: ${id}`)
  }
  if (goMode) {
    if (!isPass(r) && !isDefer(r)) {
      errors.push(
        `GO 要求冻结 CAP 为 PASS 或书面 DEFER，当前 ${id}=${normStatus(r.status)}`,
      )
    }
  } else {
    // verify:cap：允许进行中/PARTIAL，但禁止假 PASS；提示未收口
    const s = normStatus(r.status)
    if (!['PASS', 'DEFER', '进行中', 'PARTIAL', '未开始', '已计划'].includes(s) && s) {
      warns.push(`未知状态 ${id}=${s}`)
    }
    if (['进行中', 'PARTIAL', '未开始', '已计划'].includes(s)) {
      warns.push(`尚未收口 ${id}=${s}`)
    }
  }
}

console.log(`[verify:cap${goMode ? ':go' : ''}] freeze=${freezeIds.size} table=${rows.length}`)
for (const w of warns) console.warn(`[WARN] ${w}`)
if (errors.length) {
  for (const e of errors) console.error(`[FAIL] ${e}`)
  process.exit(1)
}
console.log('[OK] verify:cap' + (goMode ? ':go' : '') + ' passed')
