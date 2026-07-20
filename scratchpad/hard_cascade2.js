export const meta = {
  name: 'hard-cascade',
  description: 'Hard pile (judges disagreed): fresh AI agent + web + Claude vision → matched / single / held',
  phases: [{ title: 'Agent' }, { title: 'Web' }, { title: 'Vision' }],
}
const HARD = [{"cat": "cold-drinks-juices", "akey": "blinkit_743302", "bkey": "instamart_VDBOYI0NP4", "pair": "monster vs monster", "sim": 0.851, "a": {"name": "Monster Pipeline Punch Energy Drink - 350 ml - Pack of 2", "brand": "monster", "size": "350ml x2"}, "b": {"name": "Monster Energy Drink", "brand": "monster", "size": "350ml x2"}, "img_a": "/home/roshan/Music/ClyminCI_product/scratchpad/images/blinkit_743302.jpg", "img_b": "/home/roshan/Music/ClyminCI_product/scratchpad/images/instamart_VDBOYI0NP4.jpg"}, {"cat": "cold-drinks-juices", "akey": "instamart_3IF57P0AVQ", "bkey": "zepto_2a01f522-1b4e-554b-aef9-a8633eb76913", "pair": "red bull vs red bull", "sim": 0.849, "a": {"name": "Red Bull Energy Drink - Sugar Free, 250 ml", "brand": "red bull", "size": "250ml x6"}, "b": {"name": "Red Bull Energy Drink | Ready to Drink Beverage", "brand": "red bull", "size": "250ml x6"}, "img_a": "/home/roshan/Music/ClyminCI_product/scratchpad/images/instamart_3IF57P0AVQ.jpg", "img_b": "/home/roshan/Music/ClyminCI_product/scratchpad/images/zepto_2a01f522-1b4e-554b-aef9-a8633eb76913.jpg"}, {"cat": "cold-drinks-juices", "akey": "instamart_FD8G8XANZO", "bkey": "zepto_c45b41ef-d188-5aa9-9aa0-b66771c8a49e", "pair": "red bull vs red bull", "sim": 0.848, "a": {"name": "Red Bull Energy Drink - Sugar Free, 250 ml", "brand": "red bull", "size": "250ml x1"}, "b": {"name": "Red Bull Energy Drink | Ready to Drink Beverage", "brand": "red bull", "size": "250ml x1"}, "img_a": "/home/roshan/Music/ClyminCI_product/scratchpad/images/instamart_FD8G8XANZO.jpg", "img_b": "/home/roshan/Music/ClyminCI_product/scratchpad/images/zepto_c45b41ef-d188-5aa9-9aa0-b66771c8a49e.jpg"}, {"cat": "cold-drinks-juices", "akey": "blinkit_528335", "bkey": "instamart_AQ8YGSGZK0", "pair": "monster vs monster", "sim": 0.822, "a": {"name": "Monster Zero Sugar Ultra Energy Drink - Pack of 6", "brand": "monster", "size": "350ml x6"}, "b": {"name": "Monster Energy Drink", "brand": "monster", "size": "350ml x6"}, "img_a": "/home/roshan/Music/ClyminCI_product/scratchpad/images/blinkit_528335.jpg", "img_b": "/home/roshan/Music/ClyminCI_product/scratchpad/images/instamart_AQ8YGSGZK0.jpg"}, {"cat": "cold-drinks-juices", "akey": "blinkit_486086", "bkey": "zepto_2a01f522-1b4e-554b-aef9-a8633eb76913", "pair": "red bull vs red bull", "sim": 0.818, "a": {"name": "Red Bull Energy Drink (Sugar Free) - 250 ml - Pack of 6", "brand": "red bull", "size": "250ml x6"}, "b": {"name": "Red Bull Energy Drink | Ready to Drink Beverage", "brand": "red bull", "size": "250ml x6"}, "img_a": "/home/roshan/Music/ClyminCI_product/scratchpad/images/blinkit_486086.jpg", "img_b": "/home/roshan/Music/ClyminCI_product/scratchpad/images/zepto_2a01f522-1b4e-554b-aef9-a8633eb76913.jpg"}, {"cat": "cold-drinks-juices", "akey": "instamart_CPJYA4PNKN", "bkey": "zepto_74a25f07-2835-5d04-a8df-d9f4394a0e9b", "pair": "red bull vs red bull", "sim": 0.812, "a": {"name": "Red Bull Energy Drink - Sugar Free, 250 ml", "brand": "red bull", "size": "250ml x2"}, "b": {"name": "Red Bull Energy Drink | Ready to Drink Beverage | Combo", "brand": "red bull", "size": "250ml x2"}, "img_a": "/home/roshan/Music/ClyminCI_product/scratchpad/images/instamart_CPJYA4PNKN.jpg", "img_b": "/home/roshan/Music/ClyminCI_product/scratchpad/images/zepto_74a25f07-2835-5d04-a8df-d9f4394a0e9b.jpg"}, {"cat": "cold-drinks-juices", "akey": "blinkit_785519", "bkey": "zepto_7cb017b2-ffa3-55ee-8790-1dcb5a5ea624", "pair": "hell energy vs hell energy drink", "sim": 0.807, "a": {"name": "Hell Energy Classic Zero Sugar Energy Drink", "brand": "hell energy", "size": "250ml x1"}, "b": {"name": "HELL Energy Drink | Classic | Canned Beverage", "brand": "hell energy drink", "size": "250ml x1"}, "img_a": "/home/roshan/Music/ClyminCI_product/scratchpad/images/blinkit_785519.jpg", "img_b": "/home/roshan/Music/ClyminCI_product/scratchpad/images/zepto_7cb017b2-ffa3-55ee-8790-1dcb5a5ea624.jpg"}];
const V={type:'object',properties:{verdict:{type:'string',enum:['same','different','unsure']},reason:{type:'string'}},required:['verdict','reason']};
const CTX=(c)=>`Two q-commerce listings from different apps. Two earlier judges DISAGREED, so this is a hard case.
Decide if they are the SAME product (one product sold on both apps) or DIFFERENT products.
A: ${c.a.name} | brand=${c.a.brand} | ${c.a.size}
B: ${c.b.name} | brand=${c.b.brand} | ${c.b.size}
SAME = the identical product, just named/written differently by the two apps.
DIFFERENT = a different variant, sub-brand line, flavour, grade or pack format (e.g. "Gold Care" vs plain "Gold").
If you genuinely cannot tell, answer "unsure" — do NOT guess.`;

phase('Agent');
const A = await parallel(HARD.map((c,i)=>()=>agent(
  `${CTX(c)}\n\nYou are a FRESH reasoner (the earlier judges are deadlocked — ignore them). Reason from product knowledge alone. Return {verdict, reason}.`,
  {label:`agent:${i}`,phase:'Agent',schema:V,model:'sonnet',effort:'low'})));

phase('Web');
const W = await parallel(HARD.map((c,i)=>()=>agent(
  `${CTX(c)}\n\nUse WebSearch to check whether these are the same product or two different products/lines from that brand. Web is a JUDGE (verify a fact), never a data source. Return {verdict, reason}.`,
  {label:`web:${i}`,phase:'Web',schema:V,model:'sonnet',effort:'low'})));

phase('Vision');
const I = await parallel(HARD.map((c,i)=>()=>agent(
  `${CTX(c)}\n\nUse the Read tool to LOOK at BOTH product photos:\n  A: ${c.img_a}\n  B: ${c.img_b}\nRead what is printed on each pack (brand, variant/flavour, sub-line, weight). Decide from the PACKS themselves. Return {verdict, reason}.`,
  {label:`vision:${i}`,phase:'Vision',schema:V,model:'sonnet',effort:'low'})));

const out=HARD.map((c,i)=>{
  const v=[A[i]?.verdict,W[i]?.verdict,I[i]?.verdict];
  const same=v.filter(x=>x==='same').length, diff=v.filter(x=>x==='different').length;
  let outcome='held';
  if(same>=2 && same>diff) outcome='matched';
  else if(diff>=2 && diff>same) outcome='single';
  return {cat:c.cat,akey:c.akey,bkey:c.bkey,pair:c.pair,a:c.a.name,b:c.b.name,
          agent:v[0],web:v[1],vision:v[2],outcome};
});
const t={matched:0,single:0,held:0}; out.forEach(r=>t[r.outcome]++);
log(`hard pile ${out.length} → matched ${t.matched} · single ${t.single} · held ${t.held}`);
return {total:out.length, ...t, detail:out};
