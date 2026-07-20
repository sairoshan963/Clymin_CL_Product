export const meta = {
  name: 'garuda-stage5-cascade',
  description: 'Stage 5 held gate: 3 independent checks (fresh agent + web + vision) on held cases',
  phases: [{ title: 'Cascade', detail: 'fresh agent + web + vision, 2-of-3 wins' }],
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
          held: { type: 'integer' },
          verdict: { type: 'string', enum: ['SAME', 'DIFFERENT', 'UNSURE'] },
          confidence: { type: 'number' },
          reason: { type: 'string' },
        },
        required: ['held', 'verdict'],
      },
    },
  },
  required: ['lines'],
}

const BASE = `Indian FMCG Q-Commerce (Blinkit/Instamart/Zepto). Each HELD case is a candidate pair that was NOT settled yet. Decide for EACH whether the two are the SAME sellable product, DIFFERENT, or UNSURE.
Rules: SAME needs same brand + same variant/flavour + same size + same pack-count. Size/pack/sugar/real-flavour differences => DIFFERENT. A different-brand look-alike => DIFFERENT. When you cannot tell => UNSURE (never guess).`

function render(lines) {
  return (lines || []).sort((a, b) => a.held - b.held)
    .map(l => `HELD ${l.held}: ${l.verdict} | ${l.confidence ?? ''} | ${(l.reason || '').replace(/\n/g, ' ')}`)
    .join('\n')
}

async function check(sub, kind, instr, agentType) {
  const out = await agent(
    `${BASE}\n${instr}\n\nRead the file ${scratch}/cascade_${sub}.txt (numbered HELD cases). Return a verdict for EVERY held index.`,
    { label: `${kind}:${sub}`, phase: 'Cascade', schema: SCHEMA, model: 'sonnet', effort: 'low',
      ...(agentType ? { agentType } : {}) },
  )
  return render(out?.lines)
}

const results = await parallel(
  subs.map(sub => async () => {
    const [agentChk, webChk, visionChk] = await parallel([
      () => check(sub, 'agent', 'CHECK 1 — FRESH REASONER: use only the product logic in the names/pack. Do not use web or images.'),
      () => check(sub, 'web', 'CHECK 2 — WEB: use web search to verify whether these are the same real product (brand/variant/size). Base your verdict on what you find online.', 'general-purpose'),
      () => check(sub, 'vision', 'CHECK 3 — VISION: fetch the two PHOTO_ urls in each case and judge by what the PACKS actually show (brand/variant/pack-count). If you cannot view an image, return UNSURE for that case.', 'general-purpose'),
    ])
    return { sub, agent: agentChk, web: webChk, vision: visionChk }
  }),
)

log(`cascaded ${results.filter(Boolean).length}/${subs.length} subcats`)
return results.filter(Boolean)
