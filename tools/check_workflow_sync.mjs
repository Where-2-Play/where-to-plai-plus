// Check that each bundled workflow script still says what its run plan says.
//
// The run plan (skills/<skill>/references/run-plan.md) is the source; the script in
// workflows/ is a frozen copy of it. This check compares the two directly:
//   1. every answer shape in the run plan (`NAME`: + ```json block) equals the script's
//      `const NAME = {...}` schema (key order ignored);
//   2. every prompt line in the run plan (Markdown quote lines, "> ...") appears in the
//      script's prompt strings, in order, with the ‹placeholders› left out.
// tools/freeze_workflows.py --check adds the hash stamp on top.
//
// Usage (from the repo root): node tools/check_workflow_sync.mjs
import fs from 'fs'
import path from 'path'

const PLUGIN = 'plugins/where-to-plai-plus'
const PAIRS = {
  'workflows/wf-market-research.js': 'skills/market-research/references/run-plan.md',
  'workflows/wf-advisory-board.js': 'skills/advisory-board/references/run-plan.md',
  'workflows/wf-customer-discovery.js': 'skills/customer-discovery/references/run-plan.md',
}
const sorted = (o) => JSON.stringify(o, (k, v) =>
  v && typeof v === 'object' && !Array.isArray(v) ? Object.fromEntries(Object.entries(v).sort()) : v)
const squash = (s) => s.replace(/\s+/g, ' ').trim()

let fail = 0
for (const [script, plan] of Object.entries(PAIRS)) {
  const js = fs.readFileSync(path.join(PLUGIN, script), 'utf8')
  const md = fs.readFileSync(path.join(PLUGIN, plan), 'utf8')
  const problems = []

  // 1. answer shapes
  const shapes = [...md.matchAll(/^`([A-Z_]+)`:\s*\n+```json\n([\s\S]*?)```/gm)]
  if (!shapes.length) problems.push('no answer shapes found in the run plan')
  for (const [, name, json] of shapes) {
    const m = js.match(new RegExp(`^const ${name} = (\\{[\\s\\S]*?^\\})`, 'm'))
    if (!m) { problems.push(`shape ${name} is not in the script`); continue }
    const schema = new Function(`return ${m[1]}`)()
    if (sorted(schema) !== sorted(JSON.parse(json))) problems.push(`shape ${name} differs`)
  }

  // 2. prompt lines
  const hay = squash(js
    .replace(/[`'"]\s*\+\s*\n?\s*[`'"]/g, '')   // 'a' + 'b' -> 'ab'
    .replace(/\$\{[^}]*\}/g, '\u0000')
    .replace(/\\n/g, ' '))
  let lines = 0
  for (const line of md.split('\n')) {
    if (!line.startsWith('> ') || line.startsWith('> Answer in this shape')) continue
    lines++
    const text = line.slice(2).replace(/\*\(if [^)]*\)\*\s*/g, '')
    const frags = text.split(/\*?‹[^›]*›\*?/)
      .map((f) => squash(f.replace(/\*/g, '')).replace(/^"|"$/g, '').trim())
      .filter((f) => f.length > 3)
    let pos = 0
    for (const f of frags) {
      const i = hay.indexOf(f, pos)
      if (i < 0) { problems.push(`prompt line not in the script: "${f.slice(0, 90)}"`); break }
      pos = i + f.length
    }
  }
  if (!lines) problems.push('no prompt lines found in the run plan')

  if (problems.length) { fail = 1; console.log(`✗ ${script} vs ${plan}`); problems.forEach((p) => console.log(`    ${p}`)) }
  else console.log(`✓ ${script}: ${shapes.length} shapes and ${lines} prompt lines match ${plan}`)
}
process.exit(fail)
