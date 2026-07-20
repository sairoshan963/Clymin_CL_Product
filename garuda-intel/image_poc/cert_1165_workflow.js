export const meta = {
  name: 'cert-1165',
  description: 'Two independent AI judges certify the 1,165 image-found candidate matches',
  phases: [{ title: 'Judge' }],
}
const A = typeof args === 'string' ? JSON.parse(args) : args
const PATH = A.path, N = A.count, BATCH = 25

const SCHEMA = {
  type: 'object',
  properties: {
    verdicts: {
      type: 'array',
      items: {
        type: 'object',
        properties: {
          key: { type: 'string' },
          verdict: { type: 'string', enum: ['same', 'different'] },
          reason: { type: 'string' },
        },
        required: ['key', 'verdict', 'reason'],
      },
    },
  },
  required: ['verdicts'],
}

const RULES = `You are certifying whether two q-commerce listings are the SAME product (for a cross-app price comparison).
Each candidate has listing A and B: platform, name, brand, size. Images already looked similar — your job is the TEXT/identity call.
SAME only if: same BRAND, same SIZE, same VARIANT/FLAVOUR/type. Names may differ harmlessly (biscuit vs cookies, word
order, spelling like "choco"/"choc", brand prefix) — that is still SAME. But a different FLAVOUR or variant
(piri-piri vs pizza, original vs chocolate, salted vs masala, regular vs zero-sugar) = DIFFERENT. Different brand or size = DIFFERENT.`

function batches() { const b = []; for (let s = 0; s < N; s += BATCH) b.push([s, Math.min(s + BATCH, N)]); return b }
function prompt(lo, hi, role) {
  const lens = role === 'adversarial'
    ? `You are the ADVERSARIAL judge — strict. On ANY doubt about flavour/variant, answer "different". Only clear same-product survive.`
    : `You are a fair judge — mark "same" when it is genuinely the same product despite naming differences.`
  return `${RULES}\n\n${lens}\n\nRead the JSON array at "${PATH}". Judge ONLY elements at 0-based index ${lo} through ${hi-1}.
For each, return {key (exact), verdict, reason}. Consider name, brand, size of A and B.`
}

phase('Judge')
const batchList = batches()
const [neutral, adversarial] = await parallel([
  () => parallel(batchList.map(([lo, hi]) => () =>
    agent(prompt(lo, hi, 'neutral'), { label: `neutral:${lo}`, phase: 'Judge', schema: SCHEMA, effort: 'low' })
      .then(r => (r && r.verdicts) || []))),
  () => parallel(batchList.map(([lo, hi]) => () =>
    agent(prompt(lo, hi, 'adversarial'), { label: `adver:${lo}`, phase: 'Judge', schema: SCHEMA, effort: 'low' })
      .then(r => (r && r.verdicts) || []))),
])
const merge = (parts) => { const m = {}; for (const p of parts) for (const v of (p || [])) if (v && v.key) m[v.key] = v.verdict; return m }
const nj = merge(neutral), aj = merge(adversarial)
const keys = new Set([...Object.keys(nj), ...Object.keys(aj)])
let judged = 0; const certifiedKeys = []
for (const k of keys) { judged++; if (nj[k] === 'same' && aj[k] === 'same') certifiedKeys.push(k) }
log(`judged ${judged}/${N} · BOTH-judges-same (certified) = ${certifiedKeys.length}`)
return { total: N, judged, certified: certifiedKeys.length, certifiedKeys,
         neutral_same: Object.values(nj).filter(v => v === 'same').length,
         adversarial_same: Object.values(aj).filter(v => v === 'same').length }
