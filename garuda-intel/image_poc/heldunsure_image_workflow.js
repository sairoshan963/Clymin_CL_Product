export const meta = {
  name: 'heldunsure-image',
  description: 'Two AI judges re-check each held/unsure group WITH the image signal → promote / hold / split',
  phases: [{ title: 'Recheck' }],
}
const GROUPS = typeof args === 'string' ? JSON.parse(args) : args

const SCHEMA = {
  type: 'object',
  properties: {
    verdict: { type: 'string', enum: ['same', 'different', 'unsure'] },
    reason: { type: 'string' },
  },
  required: ['verdict', 'reason'],
}

const RULES = `A held/unsure group is a set of q-commerce listings the rules engine did NOT certify (held = might mix
two different SKUs; unsure = matched but a price gap looked odd). Re-judge WHETHER the whole group is ONE product.
You are given each listing (platform, name, brand, size, price) AND pairwise IMAGE similarity (0-1) as a hint.
Return:
  "same"      = every listing is the SAME single product across apps (a clean cross-app match). Names/wording may
                differ; a genuine price gap is fine. High image similarity + matching brand/size/variant supports this.
  "different" = the group contains 2+ different products/SKUs (e.g. cubes vs spread, 5L vs 10L, A2 vs regular,
                different flavour). Should NOT be one match.
  "unsure"    = genuinely cannot tell from the data.
Image similarity is a HINT, not the decision — brand/size/variant in the text decide. Low image sim supports "different".`

function prompt(g, role) {
  const lens = role === 'adversarial'
    ? 'You are the STRICT judge: only answer "same" when it is unambiguously one product; any variant/size doubt → "different".'
    : 'You are a fair judge: answer "same" for a genuine single product despite naming/price differences.'
  const lines = g.members.map(m => `  ${m.key} | ${m.platform} | ${m.name} | brand=${m.brand} | size=${m.size} | ₹${m.price ?? '?'}`).join('\n')
  const sims = Object.entries(g.img_sims || {}).map(([k, v]) => `  ${k} = ${v}`).join('\n') || '  (single listing)'
  return `${RULES}\n\n${lens}\n\nStatus now: ${g.status}\nListings:\n${lines}\n\nImage similarities:\n${sims}\n\nReturn {verdict, reason}.`
}

phase('Recheck')
const results = await parallel(GROUPS.map(g => () =>
  parallel([
    () => agent(prompt(g, 'neutral'), { label: `neu:${g.status}:${g.cly}`, phase: 'Recheck', schema: SCHEMA, effort: 'low' }),
    () => agent(prompt(g, 'adversarial'), { label: `adv:${g.status}:${g.cly}`, phase: 'Recheck', schema: SCHEMA, effort: 'low' }),
  ]).then(([nj, aj]) => ({ cly: g.cly, status: g.status, cat: g.cat, sub: g.sub,
                           neutral: nj?.verdict, adversarial: aj?.verdict,
                           nreason: nj?.reason, areason: aj?.reason }))
))

// combine (precision-first): PROMOTE only if BOTH say same; SPLIT if either says different; else HOLD
let promote = 0, split = 0, hold = 0
const detail = results.filter(Boolean).map(r => {
  let outcome
  if (r.neutral === 'same' && r.adversarial === 'same') { outcome = 'promote'; promote++ }
  else if (r.neutral === 'different' || r.adversarial === 'different') { outcome = 'split'; split++ }
  else { outcome = 'hold'; hold++ }
  return { ...r, outcome }
})
log(`held/unsure ${GROUPS.length} → promote(→matched) ${promote} · split(confirm multi-SKU) ${split} · still-hold ${hold}`)
return { total: GROUPS.length, promote, split, hold, detail }
