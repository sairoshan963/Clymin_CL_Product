#!/usr/bin/env python3
"""Rule-based segment classifier for chips-namkeen / chips-wafers.
Splits into real cross-shop SEGMENTS by product identity + flavour (flavour baked into TYPE for
potato chips, because the scraped `flavour` field is unreliable — many distinct flavours are tagged
"regular"). Emits _segments_chips-wafers.json = [{id,type,tier,note}].
"""
import json, re, os

SRC = "/tmp/claude-1000/-home-roshan-Music-ClyminCI-product/63bb9905-4861-4eb8-9e45-5db4a83bb00c/scratchpad/products_chips-namkeen__chips-wafers.json"
OUT = "/home/roshan/Music/ClyminCI_product/garuda-intel/chips-namkeen/_segments_chips-wafers.json"

prods = json.load(open(SRC))

PREMIUM = {"pringles","kettle studio","red rock deli","4700bc","beyond snack","to be honest",
 "tbh - to be honest","open secret","herbolina","akunka","snack it up","natch","nongshim","doki",
 "troovy","ritebite","the baker's dozen","superyou","lo foods","snackible","farmley","kari kari",
 "sweet karam coffee","flavours of calicut","kappo","noice","brb","kab's jackpot","taali",
 "vs mani & co.","adukale","the cinnamon kitchen","the healthy binge","let's try","piknik",
 "protein chef"}
MASS = {"lay's","bingo","bingo!","bingo mad angles","bingo tedhe medhe","kurkure","uncle chipps",
 "haldiram's","haldiram's nagpur","crax","balaji","yellow diamond","too yumm","too yumm!","cheetos",
 "peppy","fun flips","garden","veerabhadra","modern kitchens","a2b","bikano","britannia 5050","freshbury"}

def tier_of(brand):
    b = brand.strip().lower()
    if b in PREMIUM: return "premium"
    if b in MASS: return "mass"
    return "mass"

def potato_flavour(n):
    # order: most-specific distinct flavours FIRST (each is its own cross-shop segment so a shopper
    # picking "korean" chips is never benchmarked against "truffle"), then the generic chilli/spicy
    # family, then salted(default). Distinct flavours split out so they never falsely read as "exact".
    if re.search(r"cream\s*&?\s*(and\s*)?onion|sour cream", n): return "cream-onion"
    if "korean" in n: return "korean"
    if "truffle" in n: return "truffle"
    if re.search(r"tomato", n): return "tomato"
    if re.search(r"\blime\b|lemon|basil", n): return "lime"
    if re.search(r"bbq|barbeque|barbecue|smoky|smoke", n): return "bbq"
    if re.search(r"peprika|paprika", n): return "paprika"
    if re.search(r"masala|tadka|chatpata|magic masala|pudina|spice treat|desi masala", n): return "masala"
    if re.search(r"chilli|chili|hot|spicy|west indies|sizzling|peri|naagin|chipotle|jalapen|"
                 r"bhoot|tangy|chatka|kashmiri|buldak|scorch|red hot|greek|risotto|dynamite", n): return "spicy"
    return "salted"

def classify(p):
    n = p["name"].lower(); b = p["brand"].strip().lower(); tier = tier_of(p["brand"])

    # ---- EXCLUSIONS (not real chips-wafers members) ----
    if b == "freshbury" or ("tapioca" in n and "maragenasu" in n):
        return "exclude","mass","raw tapioca root/vegetable, not a chip"
    if "roasted chana" in n:
        return "exclude","mass","roasted chana = namkeen, not a chip/wafer"
    if b == "right shift":
        return "exclude","premium","roasted millet/chana namkeen mixture, not a chip"
    if b == "protein chef" or ("coated peanuts" in n):
        return "exclude","premium","coated peanut namkeen, not a chip"
    if "murukku" in n or "chakli" in n:
        return "exclude","premium","murukku/chakli = traditional namkeen (own subcat)"
    if b == "bikano" or ("namkeen" in n and "kurkure" not in b and "playz" not in n):
        return "exclude","mass","namkeen mixture leak"
    if "potazos" in n:
        return "exclude","mass","Britannia 50-50 Potazos = biscuit/bis-chip hybrid"

    # ---- distinct product families ----
    if "banana" in n:
        return "banana-chips", tier, "banana chips"
    if "tapioca" in n or "cassava" in n:
        return "tapioca-chips", tier, "tapioca/cassava chips"
    if "ragi" in n:
        return "ragi-chips", tier, "ragi/millet healthy chips"
    if "nachos" in n:
        return "nachos-corn", tier, "corn tortilla nachos"
    if "pretzel" in n:
        return "pretzels", tier, "pretzels"
    if "grissini" in n or "bread stick" in n or "lavash" in n or "flatbread" in n:
        return "bread-crisps", tier, "bakery bread-crisp/lavash"
    if "crackers" in n and "shrimp" not in n:
        return "millet-crackers", tier, "baked millet crackers"
    if "popped" in n:
        # popped chips differ by BASE material (corn vs rice vs potato) — a shopper does NOT cross-shop
        # a corn-popped chip with a rice-popped one, so base is part of the segment (web-confirmed:
        # 4700BC = 100% corn-popped, BRB = rice-popped — genuinely different products).
        if "rice" in n: base = "rice"
        elif "corn" in n: base = "corn"
        elif "potato" in n or "aloo" in n: base = "potato"
        else: base = "other"
        return "popped-"+base, tier, "popped "+base+"-based chips"
    if "shrimp" in n:
        return "shrimp-crackers", tier, "shrimp crackers (imported)"
    if "chicken chips" in n:
        return "meat-chips", tier, "chicken/meat chips"
    if "makha shaka" in n or "makhana" in n or "makha" in n:
        return "makhana-snack", tier, "makhana/foxnut snack"

    # cheese balls / puffs (spherical)
    if "whoopies" in n or "cheese ball" in n or ("cheese" in n and "balls" in n) or "biggies" in n:
        return "cheese-balls", tier, "cheese balls/puffs"

    # Bingo Mad Angles = triangular corn crisps (own product)
    if "mad angles" in n or "mad angles" in b:
        return "corn-triangle-crisps", tier, "Bingo Mad Angles triangle corn crisps"

    # besan/gram tube sticks
    if "tedhe medhe" in n or "tedhe medhe" in b or "takatak" in n:
        return "besan-sticks", tier, "tedhe-medhe/takatak besan sticks"

    # POTATO chips (fried flat-cut) — brand or explicit potato/aloo/hot-chips/wafer
    potato_brands = {"lay's","bingo","bingo!","uncle chipps","haldiram's","haldiram's nagpur",
                     "pringles","kettle studio","red rock deli","vs mani & co.","yellow diamond",
                     "let's try","adukale","balaji","modern kitchens"}
    is_potato = ("potato" in n or "aloo" in n or "wafer" in n or "hot chips" in n or
                 "truffle fries" in n or (b in potato_brands and "chips" in n and
                 not any(k in n for k in ["corn","puff","ring","curl","pipe","noodle","fritt",
                 "fryumm","wheel","cornado","stix","stick"])))
    # Too Yumm potato chips (baked, mass)
    if "too yumm" in b and "potato chips" in n:
        return "potato-"+potato_flavour(n), "mass", "Too Yumm baked potato chips"
    if is_potato:
        return "potato-"+potato_flavour(n), tier, "potato chips ("+potato_flavour(n)+")"

    # veggie / vegetable / root-veg / fruit healthy chips
    if any(k in n for k in ["veggie","vegetable","beetroot","sweet potato","broccoli","cauliflower",
                            "jackfruit","mix veg","veg chips"]):
        return "veggie-chips", tier, "veggie/root/fruit healthy chips"

    # multigrain / protein grain chips & puffs
    # protein/multigrain PUFFS only — do NOT trigger on plain "corn" puffs (Crax Corn Rings, Too Yumm
    # Cornado are ordinary corn puffs, not protein snacks; they belong in the corn-puffs segment below).
    if "puffs" in n and any(k in n for k in ["protein","multigrain","jowar","millet","gluten"]):
        return "protein-puffs", tier, "protein/multigrain puffs"
    if any(k in n for k in ["multigrain","protein"]):
        return "multigrain-chips", tier, "multigrain/protein chips"

    # corn puffs / curls / rings / kurkure / fritts / fryumms / cornado / fun flips / cheetos
    corn_brands = {"kurkure","crax","fun flips","cheetos","peppy"}
    if (b in corn_brands or any(k in n for k in ["corn ring","curl","crunchy pipe","fritt","fryumm",
        "puffcorn","cornado","noodle puffs","corn puff","discs","fun flips","wheel"])):
        # flavour of corn puff
        if re.search(r"cheese|cream|onion|swiss|butter", n): cf = "cheese"
        elif re.search(r"masala|tomato|chilli|chili|tadka|chatpata|mania|punch|spice|tangy|peri|hot|"
                       r"chataka|naughty", n): cf = "masala"
        else: cf = "plain"
        if "wheel" in n: return "fryums", tier, "wheel/fryum snack"
        return "corn-puffs-"+cf, tier, "corn puff/curl ("+cf+")"

    # Too Yumm karare / veggie stix / munchy = baked multigrain sticks
    if "too yumm" in b:
        return "baked-sticks", "mass", "Too Yumm baked karare/stix"

    # rice chips (Natch)
    if "rice chips" in n:
        return "rice-chips", tier, "rice chips (imported)"

    # Kab's / generic crisps fallback -> premium crunchy snack (isolated)
    return "other-crunchy", tier, "misc crunchy snack ("+p["brand"]+")"

out = [dict(id=p["id"], **dict(zip(("type","tier","note"), classify(p)))) for p in prods]
json.dump(out, open(OUT,"w"), indent=1)

from collections import Counter
c = Counter((o["type"],o["tier"]) for o in out)
for k,v in sorted(c.items(), key=lambda x:-x[1]): print(f"{v:3d}  {k[0]:26s} {k[1]}")
print("TOTAL", len(out), "| excluded", sum(1 for o in out if o['type']=='exclude'))
