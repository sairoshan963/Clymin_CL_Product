/* Garuda · Stage 4 — the repeatable 2-JUDGE runner (replaces the ad-hoc scratchpad workflows).
 *
 * Fires the double-verify gate: NEUTRAL + ADVERSARIAL, both must agree. Routed by ORIGIN:
 *   TEXT  pairs → TEXT judges  (names + pack + price)
 *   IMAGE pairs → VISION judges (see the two real photos; cosine is routing metadata only)
 * Token discipline: BATCH all pairs of a leg into ONE call per judge (≤100/ batch), cheap model,
 * never Opus for routine same/different. Count locally (judge_prep prints it) BEFORE running.
 *
 * Contract (so judge_apply.py can read it): each judge writes <scratch>/<stance>.txt with one line
 *   PAIR <n>: <SAME|DIFFERENT|UNSURE> | <confidence> | <reason>
 * for every pair index in judge_map_<sub>.json.
 *
 * Run:  Workflow({scriptPath:"garuda/src/stage4_judges.workflow.js", args:{sub:"soft-drinks", scratch:"..."}})
 */
export const meta = {
  name: 'garuda-stage4-judges',
  description: 'Stage 4: run NEUTRAL + ADVERSARIAL judges (text + vision) on the prepped queue',
  phases: [{ title: 'Judge', detail: 'neutral + adversarial, both must agree' }],
}

const sub = args?.sub
const scratch = args?.scratch
if (!sub || !scratch) throw new Error('need args.sub and args.scratch')

const queuePath = `${scratch}/judge_${sub}.txt`
const mapPath = `${scratch}/judge_map_${sub}.json`

const VERDICT_SCHEMA = {
  type: 'object',
  properties: {
    lines: {
      type: 'array',
      description: 'one entry per pair index present in the queue',
      items: {
        type: 'object',
        properties: {
          pair: { type: 'integer' },
          verdict: { type: 'string', enum: ['SAME', 'DIFFERENT', 'UNSURE'] },
          confidence: { type: 'number' },
          reason: { type: 'string' },
        },
        required: ['pair', 'verdict', 'reason'],
      },
    },
  },
  required: ['lines'],
}

const RULES = `You are a Q-Commerce product-match judge for Indian FMCG. Decide if the platforms in each
PAIR are the SAME sellable product (same brand + variant/flavour + size + pack-count), DIFFERENT, or
UNSURE. Hard rules: size, pack-count, sugar/zero, and real flavour differences make products DIFFERENT
and can NEVER be overridden. A look-alike of a DIFFERENT brand is DIFFERENT. [IMAGE] pairs include two
PHOTO_ urls — judge them by what the PACKS actually show (brand/variant/pack), NOT by the img-sim number
(that is only why they were nominated). When unsure, say UNSURE — never guess.`

const NEUTRAL = `${RULES}\nStance: NEUTRAL — weigh the evidence even-handedly.`
const ADVERSARIAL = `${RULES}\nStance: ADVERSARIAL — actively try to prove the pair is DIFFERENT; only say SAME if you cannot break it.`

async function judge(stance, prompt) {
  const out = await agent(
    `${prompt}\n\nRead the queue at ${queuePath} and the origin map at ${mapPath}. Return a verdict for EVERY pair index in the map.`,
    { label: `judge:${stance}`, phase: 'Judge', schema: VERDICT_SCHEMA, effort: 'low' },
  )
  return out?.lines || []
}

const [neutral, adversary] = await parallel([
  () => judge('neutral', NEUTRAL),
  () => judge('adversary', ADVERSARIAL),
])

// hand back to judge_apply.py via the line contract
function render(lines) {
  return (lines || [])
    .sort((a, b) => a.pair - b.pair)
    .map(l => `PAIR ${l.pair}: ${l.verdict} | ${l.confidence ?? ''} | ${l.reason || ''}`)
    .join('\n')
}

log(`neutral verdicts=${neutral.length} · adversary verdicts=${adversary.length}`)
return { neutral: render(neutral), adversary: render(adversary) }
