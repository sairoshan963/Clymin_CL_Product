export const meta = {
  name: 'split-blobs',
  description: 'Two AI judges partition each image-recovered blob into true same-product subgroups',
  phases: [{ title: 'Split' }],
}
const BLOBS = typeof args === 'string' ? JSON.parse(args) : args

const SCHEMA = {
  type: 'object',
  properties: {
    groups: {
      type: 'array',
      description: 'Partition of the member keys — each inner array is ONE real product',
      items: { type: 'array', items: { type: 'string' } },
    },
  },
  required: ['groups'],
}

const RULES = `You are splitting a cluster of q-commerce listings that an image model grouped together.
The image thought they were all the same product, but some may be DIFFERENT variants that share pack art.
Partition the members into groups where each group is ONE real product.
SAME product (keep together): same brand + same size + same variant/flavour, even if the NAME wording differs
  (e.g. "amul pure ghee tuppa" = "amul pure ghee tin" = "amul pure ghee"; duplicate listings on one app stay together).
DIFFERENT product (split apart): different variant/type (A2 vs regular cow milk, salted vs masala, original vs chocolate),
  different size, or different brand. When unsure, SPLIT (precision first).
Return {groups:[[key,...],...]} covering EVERY member key exactly once.`

function prompt(blob, role) {
  const lens = role === 'adversarial'
    ? 'You are the STRICT judge: on ANY doubt that two listings are different variants, put them in SEPARATE groups.'
    : 'You are a fair judge: keep genuinely-identical products together, split only real variant differences.'
  const lines = blob.members.map(m => `  key=${m.key} | ${m.platform} | ${m.name} | brand=${m.brand} | size=${m.size}`).join('\n')
  return `${RULES}\n\n${lens}\n\nCluster ${blob.gid} (${blob.members.length} listings):\n${lines}\n\nReturn the partition as {groups:[[key,...],...]}.`
}

phase('Split')
const results = await parallel(BLOBS.map(blob => () =>
  parallel([
    () => agent(prompt(blob, 'neutral'), { label: `neutral:${blob.gid}`, phase: 'Split', schema: SCHEMA, effort: 'low' }),
    () => agent(prompt(blob, 'adversarial'), { label: `adver:${blob.gid}`, phase: 'Split', schema: SCHEMA, effort: 'low' }),
  ]).then(([nj, aj]) => ({ gid: blob.gid, keys: blob.members.map(m => m.key), neutral: nj, adversarial: aj }))
))

// combine: two keys are SAME only if BOTH judges put them in the same group (precision-first)
function sameSets(res) {
  const map = {} // key -> "same as" partner set from one judge
  const build = (j) => { const s = {}; for (const g of (j && j.groups) || []) for (const a of g) for (const b of g) (s[a] = s[a] || new Set()).add(b); return s }
  const n = build(res.neutral), a = build(res.adversarial)
  // union-find over agreed edges
  const par = {}; const find = x => { par[x] = par[x] ?? x; while (par[x] !== x) { par[x] = par[par[x]]; x = par[x] } return x }
  const uni = (x, y) => { par[find(x)] = find(y) }
  for (const k of res.keys) find(k)
  for (const x of res.keys) for (const y of res.keys) if (x !== y && n[x]?.has(y) && a[x]?.has(y)) uni(x, y)
  const comp = {}; for (const k of res.keys) (comp[find(k)] = comp[find(k)] || []).push(k)
  return Object.values(comp)
}

const out = results.filter(Boolean).map(r => ({ gid: r.gid, subgroups: sameSets(r) }))
const before = BLOBS.length
const after = out.reduce((s, r) => s + r.subgroups.length, 0)
log(`split ${before} blobs → ${after} products (both-judges-agree)`)
return { blobs: before, products_after_split: after, detail: out }
