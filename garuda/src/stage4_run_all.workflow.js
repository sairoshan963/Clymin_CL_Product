export const meta = {
  name: 'garuda-stage4-all',
  description: 'Stage 4: run neutral+adversarial judges (Sonnet) on every prepped subcat queue',
  phases: [{ title: 'Judge', detail: '2 judges per subcat, both must agree' }],
}

const A = typeof args === 'string' ? JSON.parse(args) : args
const subs = A.subs
const scratch = A.scratch

const SCHEMA = {
  type: 'object',
  properties: {
    lines: {
      type: 'array',
      items: {
        type: 'object',
        properties: {
          pair: { type: 'integer' },
          verdict: { type: 'string', enum: ['SAME', 'DIFFERENT', 'UNSURE'] },
          confidence: { type: 'number' },
          reason: { type: 'string' },
        },
        required: ['pair', 'verdict'],
      },
    },
  },
  required: ['lines'],
}

const RULES = `You are a Q-Commerce product-match judge for Indian FMCG (Blinkit/Instamart/Zepto). Decide for EACH numbered PAIR whether the platforms are the SAME sellable product, DIFFERENT, or UNSURE.
Rules:
- SAME requires: same brand AND same variant/flavour AND same size (net weight/volume) AND same pack-count.
- Size, pack-count, sugar/zero, and real variant/flavour differences => DIFFERENT (never override these).
- A look-alike of a DIFFERENT brand is DIFFERENT (e.g. Thums Up vs Coca-Cola).
- If the brand is merely WRITTEN differently but variant+size+pack all match => SAME (e.g. "Nestle Munch Max" vs "Munch Max"; "Wafer Bar" vs "Wafer Chocolate Bar"; "Pack of 2" vs "38.5 g x 2").
- [IMAGE] pairs were nominated by photo similarity; judge by the actual brand/variant/size in the NAMES, not the img-sim number.
- If names genuinely cannot settle it and only the physical pack photo could => UNSURE.
Return a verdict for EVERY pair index in the file.`

async function judge(sub, stance, extra) {
  const out = await agent(
    `${RULES}\nStance: ${stance}. ${extra}\n\nRead the queue file: ${scratch}/judge_${sub}.txt\nIt contains numbered PAIRs. Return one verdict per pair index.`,
    { label: `${stance === 'NEUTRAL' ? 'neu' : 'adv'}:${sub}`, phase: 'Judge', schema: SCHEMA, model: 'sonnet', effort: 'low' },
  )
  return (out?.lines || [])
    .sort((a, b) => a.pair - b.pair)
    .map(l => `PAIR ${l.pair}: ${l.verdict} | ${l.confidence ?? ''} | ${(l.reason || '').replace(/\n/g, ' ')}`)
    .join('\n')
}

const results = await parallel(
  subs.map(sub => async () => {
    const [neutral, adversary] = await parallel([
      () => judge(sub, 'NEUTRAL', 'Weigh the evidence even-handedly.'),
      () => judge(sub, 'ADVERSARIAL', 'Actively try to prove each pair is DIFFERENT; only say SAME if you cannot break it.'),
    ])
    return { sub, neutral, adversary }
  }),
)

log(`judged ${results.filter(Boolean).length}/${subs.length} subcats`)
return results.filter(Boolean)
