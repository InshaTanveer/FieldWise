"""Rule-based personalised feeding guidance for cattle and buffaloes.

Estimates use widely published extension rules of thumb (ICAR / NDDB style):
dry-matter intake as % of body weight, concentrate per litre of milk, mineral
mixture and water allowances. All figures are approximate ranges, never a ration.
"""
from typing import Literal, Optional
from pydantic import BaseModel

DISCLAIMER = ("Nutrition guidance is general and depends on the animal's individual condition. "
              "Consult a qualified veterinarian or livestock nutritionist before making major changes to the feeding plan.")

# group, typical adult female weight range (kg), milk fat %, breed-specific considerations
BREED_PROFILES = {
    "Gir": ("Indian zebu dairy", (310, 420), 4.6, [
        "Gir is a heat-tolerant zebu breed that uses coarse local fodder efficiently, so good-quality green and dry fodder should form the base of the diet.",
        "Its milk is rich in fat; keep calcium and phosphorus supply steady through a mineral mixture during lactation.",
        "Gir cows are sensitive to sudden feed changes — introduce any new concentrate gradually over 7–10 days."]),
    "Sahiwal": ("Indian zebu dairy", (300, 450), 4.8, [
        "Sahiwal is among the best-yielding Indian zebu breeds; productive cows respond well to balanced concentrate matched to milk yield.",
        "Its loose skin and heat tolerance suit hot climates, but shade and water access during summer still help maintain feed intake.",
        "Sahiwal grows steadily on good green fodder; avoid over-conditioning young stock with excess grain."]),
    "Red Sindhi": ("Indian zebu dairy", (300, 350), 4.9, [
        "Red Sindhi is a compact, heat-adapted breed with a lower body weight, so absolute feed quantities are smaller than for large dairy breeds.",
        "It tolerates tick and heat stress well and performs on moderate-quality forage supplemented with concentrate.",
        "High milk fat means mineral mixture should not be skipped during lactation."]),
    "Rathi": ("Indian zebu dual-purpose", (280, 350), 4.5, [
        "Rathi is a desert-adapted breed traditionally raised on dry fodder and grazing; include legumes or green fodder whenever available to lift protein supply.",
        "In arid regions, ensure clean water is always accessible because intake drops sharply when water is scarce.",
        "Rathi responds well to modest concentrate supplementation rather than high-grain feeding."]),
    "Kankrej": ("Indian zebu dual-purpose", (320, 420), 4.8, [
        "Kankrej is a heavy, powerful dual-purpose breed; working bullocks and pregnant cows need extra energy on work or late-gestation days.",
        "The breed is hardy on coarse roughage but benefits from green fodder for vitamin A and protein.",
        "Strong bone and frame make a steady mineral (calcium/phosphorus) supply important in growing stock."]),
    "Tharparkar": ("Indian zebu dual-purpose", (300, 400), 4.9, [
        "Tharparkar is drought-resilient and efficient on sparse grazing; supplement with dry fodder plus a small concentrate allowance when grazing is poor.",
        "Water availability is the most limiting factor in desert conditions — provide water at least 3–4 times a day.",
        "Tharparkar cows maintain body condition on low inputs; avoid sudden large increases in grain."]),
    "Jersey": ("Exotic dairy", (350, 450), 5.0, [
        "Jersey cows produce very high-fat milk relative to body size, so energy and calcium demand per kg of body weight is high during lactation.",
        "Jerseys are prone to low blood calcium around calving — avoid excess calcium in late pregnancy and supply mineral mixture after calving as advised by a vet.",
        "Being an exotic breed, Jerseys are less heat tolerant; feed more during cooler hours in hot weather."]),
    "Holstein Friesian": ("Exotic dairy", (550, 700), 3.5, [
        "Holstein Friesian is a high-yielding, large-framed breed and needs an energy-dense diet with good-quality fodder to sustain production.",
        "HF cows are heat sensitive; in hot weather feed intake falls, so offer feed in cooler hours, provide shade and plenty of water.",
        "High producers need a larger concentrate share, which raises the risk of acidity — introduce concentrate gradually and maintain enough fibre (dry fodder)."]),
    "Murrah": ("Buffalo dairy", (450, 650), 7.0, [
        "Murrah buffalo milk contains about 7% fat, so each litre needs more energy than cow milk — concentrate is allotted at roughly 1 kg per 2 litres.",
        "Murrah buffaloes convert coarse roughage efficiently but still need good green fodder for high yields.",
        "Buffaloes have fewer sweat glands; wallowing or water sprinkling in summer helps maintain feed intake."]),
    "Jaffarabadi": ("Buffalo dairy", (550, 750), 7.5, [
        "Jaffarabadi is one of the heaviest buffalo breeds, so its absolute fodder and water requirement is high.",
        "Very high milk fat means concentrate is allotted at about 1 kg per 2 litres of milk.",
        "Its large frame needs steady mineral supply; provide wallowing or sprinkling to reduce heat stress."]),
    "Mehsana": ("Buffalo dairy", (400, 550), 6.6, [
        "Mehsana buffaloes have a long lactation; maintain consistent concentrate and mineral supply across the lactation rather than only at peak.",
        "They perform well on crop residues supplemented with green fodder.",
        "Provide cooling (shade, wallowing or sprinkling) in hot months to protect feed intake."]),
    "Surti": ("Buffalo dairy", (350, 450), 7.5, [
        "Surti is a medium-sized buffalo, so total feed quantities are lower than for Murrah or Jaffarabadi.",
        "Its milk is very rich in fat — allot concentrate at about 1 kg per 2 litres of milk.",
        "Surti buffaloes manage well on local roughage; add green fodder for vitamin A and better fertility."]),
}
GENERIC_PROFILE = {
    "Cattle": ("Cattle (breed profile not available)", None, 4.0, ["Breed-specific nutrition data is not available for this breed, so general cattle guidance is used."]),
    "Buffalo": ("Buffalo (breed profile not available)", None, 7.0, ["Breed-specific nutrition data is not available for this breed, so general buffalo guidance is used."]),
}


class NutritionRequest(BaseModel):
    animal_type: str
    breed: str
    age_value: Optional[float] = None
    age_unit: Literal["years", "months"] = "years"
    sex: Optional[str] = None
    weight_kg: Optional[float] = None
    pregnancy: Optional[str] = None
    pregnancy_stage: Optional[str] = None
    lactation: Optional[str] = None
    milk_litres: Optional[float] = None


def _r(low, high, unit, digits=1):
    fmt = lambda v: f"{v:.{digits}f}".rstrip("0").rstrip(".") if digits else f"{round(v)}"
    return f"{fmt(low)}–{fmt(high)} {unit}"


def _stage(age_m, sex, animal, lactating, pregnant):
    if age_m is None:
        return "adult" if (lactating or pregnant) else "unknown"
    old = 144 if animal == "Buffalo" else 120
    if age_m < 3: return "young_calf"
    if age_m < 6: return "calf"
    if age_m < 12: return "growing"
    if age_m < 36 and not lactating and not pregnant:
        return "heifer" if sex == "Female" else "young_male"
    if age_m >= old: return "older"
    return "adult"


STAGE_LABELS = {
    "young_calf": "Young calf (under 3 months)", "calf": "Calf (3–6 months)", "growing": "Growing animal (6–12 months)",
    "heifer": "Heifer (12–36 months)", "young_male": "Young growing male (12–36 months)", "adult": "Adult",
    "older": "Older animal", "unknown": "Age not provided",
}


def build_plan(req: NutritionRequest, breed_doc: Optional[dict]) -> dict:
    animal = req.animal_type
    is_buffalo = animal == "Buffalo"
    group, wt_range, fat, breed_notes = BREED_PROFILES.get(req.breed) or GENERIC_PROFILE[animal]
    age_m = None
    if req.age_value is not None and req.age_value >= 0:
        age_m = req.age_value * (12 if req.age_unit == "years" else 1)
    sex = req.sex if req.sex in ("Male", "Female") else None
    w = req.weight_kg if req.weight_kg and req.weight_kg > 0 else None
    notes_missing, why, warnings = [], [], []

    female = sex == "Female"
    can_breed = female and (age_m is None or age_m >= 15)
    pregnant = can_breed and req.pregnancy == "Pregnant"
    lactating = can_breed and req.lactation == "Lactating"
    milk = req.milk_litres if lactating and req.milk_litres and req.milk_litres > 0 else None
    p_stage = req.pregnancy_stage if pregnant and req.pregnancy_stage in ("Early", "Mid", "Late") else None

    if sex == "Male" and (req.pregnancy in ("Pregnant",) or req.lactation in ("Lactating",)):
        warnings.append("Pregnancy and lactation details were ignored because the animal is male.")
    if female and age_m is not None and age_m < 15 and (req.pregnancy == "Pregnant" or req.lactation == "Lactating"):
        warnings.append("Pregnancy/lactation details were ignored because the animal is too young to breed.")

    stage = _stage(age_m, sex, animal, lactating, pregnant)

    # --- missing information
    if age_m is None: notes_missing.append("Age not provided — life-stage specific guidance (calf, heifer, adult, older) could not be applied; adult guidance is assumed.")
    if sex is None: notes_missing.append("Sex not provided — pregnancy and lactation needs could not be considered.")
    if w is None: notes_missing.append("Body weight not provided — daily dry-matter, fodder, concentrate, water and mineral quantities cannot be estimated, so only general guidance is shown.")
    if female and can_breed and not req.pregnancy: notes_missing.append("Pregnancy status not provided — extra allowance for late pregnancy is not included.")
    if pregnant and not p_stage: notes_missing.append("Pregnancy stage not provided — late-pregnancy (steaming-up) allowance could not be confirmed; general pregnancy guidance is shown.")
    if female and can_breed and not req.lactation: notes_missing.append("Lactation status not provided — milk-production allowance is not included.")
    if lactating and milk is None: notes_missing.append("Daily milk production not provided — the production concentrate allowance cannot be calculated; only maintenance is estimated.")

    # --- weight sanity
    if w and wt_range and stage in ("adult", "older") and (w < wt_range[0] * 0.6 or w > wt_range[1] * 1.5):
        warnings.append(f"The entered weight ({w:g} kg) is far outside the usual adult range for {req.breed} ({wt_range[0]}–{wt_range[1]} kg). Please re-check the weight; estimates below use the value entered.")

    if w and stage in ("young_calf", "calf") and w > 250:
        warnings.append(f"The entered weight ({w:g} kg) is unusually high for a calf. Please re-check the age and weight; estimates below use the values entered.")
    per_l = 2.0 if is_buffalo else 2.5 if (group == "Exotic dairy" or fat >= 4.5) else 3.0

    # --- parameters by stage
    late = p_stage == "Late"
    if stage == "young_calf":
        dmi_pct, cp, tdn = None, (20, 22), (75, 80)
    elif stage == "calf":
        dmi_pct, cp, tdn = (2.5, 3.0), (16, 18), (68, 72)
    elif stage == "growing":
        dmi_pct, cp, tdn = (2.5, 3.0), (14, 16), (62, 66)
    elif stage in ("heifer", "young_male"):
        dmi_pct, cp, tdn = (2.2, 2.6), (12, 14), (58, 62)
    else:
        if lactating:
            y = milk or 0
            base = (2.5, 3.0) if is_buffalo else (2.6, 3.2)
            dmi_pct = base
            cp = (12, 14) if y < 10 else (14, 16) if y < 20 else (16, 18)
            tdn = (60, 64) if y < 10 else (64, 68) if y < 20 else (68, 72)
        elif late:
            dmi_pct, cp, tdn = (2.0, 2.5), (12, 14), (58, 62)
        else:
            dmi_pct, cp, tdn = (2.0, 2.5), (8, 10), (50, 55)
        if stage == "older":
            cp = (cp[0] + 1, cp[1] + 1)

    q = {}  # quantity table rows: key -> (label, value, basis)
    conc_low = conc_high = None
    if w:
        if stage == "young_calf":
            q["milk_feed"] = ("Whole milk", _r(w * 0.08, w * 0.10, "L/day"), "About 1/10 of calf body weight, split into 2–3 feeds")
            q["starter"] = ("Calf starter", "small handfuls from week 2 (up to ~0.5 kg by 3 months)", "Encourages rumen development")
            q["water"] = ("Clean drinking water", "fresh water available at all times", "Separate from milk feeding")
            q["mineral"] = ("Mineral mixture", "via calf starter", "Usually included in calf starter")
        else:
            dmi = (w * dmi_pct[0] / 100, w * dmi_pct[1] / 100)
            if stage == "calf": conc_low, conc_high = 0.5, 1.0
            elif stage == "growing": conc_low, conc_high = 1.0, 1.5
            elif stage in ("heifer", "young_male"): conc_low, conc_high = 1.0, 2.0
            else:
                conc_low, conc_high = (1.0, 1.5) if w < 450 else (1.5, 2.0)
                if lactating and milk:
                    conc_low += milk / (per_l + 0.5); conc_high += milk / per_l
                if late:
                    conc_low += 1.0; conc_high += 1.5
                elif pregnant and p_stage == "Mid":
                    conc_low += 0.25; conc_high += 0.5
            conc_high = min(conc_high, dmi[1] * 0.6 / 0.9)
            conc_low = min(conc_low, conc_high)
            rough = (max(dmi[0] - conc_high * 0.9, dmi[0] * 0.4), max(dmi[1] - conc_low * 0.9, dmi[1] * 0.4))
            green = (rough[0] * 0.4 / 0.2, rough[1] * 0.5 / 0.2)
            dry = (rough[0] * 0.5 / 0.9, rough[1] * 0.6 / 0.9)
            q["dmi"] = ("Total dry-matter intake", _r(*dmi, "kg DM/day"), f"{dmi_pct[0]}–{dmi_pct[1]}% of {w:g} kg body weight")
            q["green"] = ("Green fodder (fresh)", _r(*green, "kg/day", 0), "About 40–50% of roughage dry matter; fresh green fodder is ~80% water")
            q["dry"] = ("Dry fodder (straw / stover)", _r(*dry, "kg/day"), "About 50–60% of roughage dry matter")
            q["concentrate"] = ("Concentrate mixture", _r(conc_low, conc_high, "kg/day"), _conc_basis(stage, lactating, milk, late, is_buffalo, pregnant, p_stage))
            q["protein"] = ("Crude protein in total diet", _r(dmi[0] * cp[0] / 100, dmi[1] * cp[1] / 100, "kg/day", 2), f"{cp[0]}–{cp[1]}% of dry matter")
            q["energy"] = ("Energy (TDN) in total diet", _r(dmi[0] * tdn[0] / 100, dmi[1] * tdn[1] / 100, "kg TDN/day"), f"{tdn[0]}–{tdn[1]}% TDN in dry matter")
            mm = {"calf": (10, 20), "growing": (20, 30), "heifer": (30, 40), "young_male": (30, 40)}.get(stage, (40, 50))
            if lactating: mm = (50 + (milk or 0) * 2, min(60 + (milk or 0) * 3, 120))
            elif late: mm = (50, 70)
            q["mineral"] = ("Area-specific mineral mixture", _r(*mm, "g/day", 0), "Plus 25–30 g common salt for adults" if stage not in ("calf", "growing") else "Plus 10–20 g common salt")
            wl, wh = w * 0.06, w * 0.09
            if stage in ("calf", "growing"): wl, wh = w * 0.10, w * 0.12
            if lactating and milk: wl += milk * 3; wh += milk * 4
            if late: wl += 5; wh += 10
            if is_buffalo: wl *= 1.1; wh *= 1.1
            q["water"] = ("Drinking water", _r(wl, wh, "L/day", 0), "Higher in hot weather" + (" and for buffaloes" if is_buffalo else "") + (f"; includes ~3–4 L per litre of milk" if lactating and milk else ""))

    # --- why this guidance
    why.append(f"Breed: {req.breed} is treated as {group}" + (f" with typical adult female weight of {wt_range[0]}–{wt_range[1]} kg and milk fat around {fat}%." if wt_range else "."))
    why.append(f"Animal type: {'Buffaloes produce higher-fat milk and use coarse roughage efficiently, so concentrate per litre is higher and water/cooling needs are greater.' if is_buffalo else 'Cattle milk has lower fat than buffalo milk, so less concentrate is needed per litre; zebu and exotic cattle differ in heat tolerance.'}")
    why.append(f"Age: {STAGE_LABELS[stage]}" + (f" ({_fmt_age(age_m)})" if age_m is not None else "") + f" — protein target {cp[0]}–{cp[1]}% and energy {tdn[0]}–{tdn[1]}% TDN in dry matter.")
    if sex: why.append(f"Sex: {sex}." + (" Pregnancy and lactation are not applicable." if sex == "Male" else ""))
    if w: why.append(f"Body weight: {w:g} kg was used to scale dry-matter intake, fodder, water and mineral quantities.")
    if pregnant: why.append(f"Pregnancy: {p_stage or 'stage unknown'} — " + ("the last 2–3 months add a steaming-up allowance of about 1–1.5 kg concentrate for foetal growth and the coming lactation." if late else "early/mid pregnancy needs little extra feed beyond maintenance; avoid both under- and over-feeding."))
    if lactating: why.append("Lactation: " + (f"{milk:g} L/day adds about {milk / (per_l + 0.5):.1f}–{milk / per_l:.1f} kg concentrate and higher protein/energy density." if milk else "lactating but yield unknown, so only the maintenance allowance is estimated."))
    elif female and req.lactation == "Not lactating" and can_breed: why.append("Lactation: not lactating (dry), so no production allowance is added.")

    sections = _sections(stage, animal, is_buffalo, sex, lactating, milk, pregnant, p_stage, late, cp, tdn, w, q, group)

    return {
        "profile": {
            "animal_type": animal, "breed": req.breed, "age": _fmt_age(age_m) if age_m is not None else "Not provided",
            "life_stage": STAGE_LABELS[stage], "sex": sex or "Not provided", "weight": f"{w:g} kg" if w else "Not provided",
            "pregnancy": None if not can_breed else (req.pregnancy or "Not provided") + (f" ({p_stage} stage)" if p_stage else ""),
            "lactation": None if not can_breed else (req.lactation or "Not provided"),
            "milk": (f"{milk:g} L/day" if milk else "Not provided") if lactating else None,
        },
        "breed_group": group,
        "quantities": [{"key": k, "label": v[0], "value": v[1], "basis": v[2]} for k, v in q.items()],
        "quantities_available": bool(q),
        "sections": sections,
        "breed_considerations": breed_notes,
        "why": why,
        "missing_info": notes_missing,
        "warnings": warnings,
        "disclaimer": DISCLAIMER,
    }


def _fmt_age(m):
    if m < 24: return f"{m:g} months"
    return f"{m / 12:g} years"


def _conc_basis(stage, lactating, milk, late, is_buffalo, pregnant, p_stage):
    if stage in ("calf",): return "Calf starter / concentrate for growth"
    if stage == "growing": return "For steady growth of a young animal"
    if stage in ("heifer", "young_male"): return "Growth allowance; adjust to keep good body condition"
    parts = ["Maintenance 1–2 kg"]
    if lactating and milk: parts.append(f"+ about 1 kg per {'2' if is_buffalo else '2.5–3'} L of milk")
    if late: parts.append("+ 1–1.5 kg steaming-up for late pregnancy")
    elif pregnant and p_stage == "Mid": parts.append("+ small mid-pregnancy allowance")
    return " ".join(parts)


def _sections(stage, animal, is_buffalo, sex, lactating, milk, pregnant, p_stage, late, cp, tdn, w, q, group):
    qv = lambda k: q[k][1] if k in q else None
    S = {}
    if stage == "young_calf":
        S["general"] = "Calves under 3 months depend mainly on milk. Feed colostrum within the first hour of birth, then whole milk at about one-tenth of body weight per day. Introduce calf starter and soft green fodder from the second week so the rumen develops."
        S["green"] = "Offer small amounts of tender, chopped green fodder (legumes such as berseem or lucerne) from 2–3 weeks of age."
        S["dry"] = "Good-quality soft hay can be offered from 2–3 weeks; coarse straw is not suitable for young calves."
        S["concentrate"] = "Use a calf starter with high protein (about 20–22% crude protein). Start with a handful and increase gradually."
        S["protein"] = f"Very high protein requirement ({cp[0]}–{cp[1]}% of diet dry matter) for rapid growth, supplied mainly from milk and calf starter."
        S["energy"] = "Energy comes mainly from milk fat and lactose; calf starter adds energy as milk is reduced."
        S["minerals"] = "Minerals are mostly supplied by milk and calf starter. Do not give adult mineral doses to young calves."
        S["vitamins"] = "Colostrum provides vitamin A and immunity. Consult a vet about vitamin A/D supplementation if colostrum intake was poor."
        S["water"] = "Provide clean, fresh water separately from milk from the first week."
        S["special"] = "Weaning is commonly done at 2–3 months for cow calves and around 3 months for buffalo calves, once the calf eats starter well. Keep calves dry, warm and deworm as advised by a vet."
        return S
    S["general"] = {
        "calf": "Calves of 3–6 months are moving from milk to solid feed. They need high-quality, highly digestible feed with more protein than adults to support skeletal and rumen growth.",
        "growing": "Growing animals of 6–12 months need a protein-rich diet for steady weight gain; poor feeding at this stage delays maturity.",
        "heifer": "Heifers should gain weight steadily so they reach breeding weight on time (roughly 60–65% of adult weight). Avoid both under-feeding (delays puberty) and over-fattening (affects future milk yield).",
        "young_male": "Young males need balanced energy and protein for frame and muscle development; avoid excess grain which causes fat deposition rather than growth.",
        "adult": "Adult animals need a maintenance diet built on roughage, with additional concentrate only for milk production, late pregnancy or work.",
        "older": "Older animals may chew and digest less efficiently. Offer softer, chopped, good-quality fodder and maintain body condition with a slightly higher protein diet.",
        "unknown": "Age was not provided, so general adult maintenance guidance is used.",
    }[stage]
    if sex == "Male" and stage in ("adult", "older"):
        S["general"] += " For breeding bulls or working males, maintain moderate body condition; working days need extra energy (about 1–2 kg more concentrate), and breeding bulls need good green fodder for vitamin A and fertility."
    if lactating:
        S["general"] += f" This {'buffalo' if is_buffalo else 'cow'} is lactating" + (f" with {milk:g} L/day, which substantially increases energy, protein, mineral and water needs." if milk else "; enter the daily milk yield to estimate the production allowance.")
    elif pregnant:
        S["general"] += " This animal is pregnant" + (" in late gestation, when the foetus grows fastest and the body prepares for lactation." if late else f" ({(p_stage or 'stage not specified').lower()} stage); needs are close to maintenance until the last 2–3 months.")
    elif sex == "Female" and stage in ("adult", "older"):
        S["general"] += " This female is neither lactating nor pregnant, so a maintenance diet that keeps good body condition for the next breeding is appropriate."

    g = qv("green"); d = qv("dry"); c = qv("concentrate")
    S["green"] = (f"Estimated {g} of fresh green fodder. " if g else "") + (
        "Include leguminous fodder (berseem, lucerne, cowpea) for protein along with cereal fodder (maize, sorghum, napier)." if stage not in ("adult", "older") or lactating or late else
        "Cereal green fodder (maize, sorghum, napier) with some legumes is sufficient for maintenance.") + (
        " Buffaloes consume green fodder well and use coarse varieties efficiently." if is_buffalo else "")
    S["dry"] = (f"Estimated {d} of dry fodder. " if d else "") + (
        "Use soft, good-quality straw or hay; chop coarse stover for young animals." if stage in ("calf", "growing") else
        "Wheat/paddy straw or maize/sorghum stover provide fibre needed for rumen health and milk fat." + (" Buffaloes digest straw-based rations better than cattle." if is_buffalo else ""))
    S["concentrate"] = (f"Estimated {c}. {q['concentrate'][2]}. " if c else "") + (
        "Divide concentrate into two feeds at milking time." if lactating else
        "Steaming-up: increase concentrate gradually in the last 2 months before calving." if late else
        "Use a balanced concentrate mixture (oil cake, grain, bran, mineral mixture).")
    S["protein"] = (f"Estimated {qv('protein')} of crude protein. " if qv("protein") else "") + f"Target {cp[0]}–{cp[1]}% crude protein in diet dry matter" + (
        f"; higher-yielding animals need the upper end." if lactating else "; oil cakes and legume fodder are good protein sources.")
    S["energy"] = (f"Estimated {qv('energy')}. " if qv("energy") else "") + f"Target {tdn[0]}–{tdn[1]}% TDN" + (
        "; buffalo milk's high fat content increases the energy needed per litre." if lactating and is_buffalo else
        "; high-yielding exotic cows need an energy-dense ration." if lactating and group == "Exotic dairy" else ".")
    m = qv("mineral")
    S["minerals"] = (f"Estimated {m} of area-specific mineral mixture. " if m else "Provide an area-specific mineral mixture daily. ") + (
        "Calcium and phosphorus are critical during lactation." if lactating else
        "In late pregnancy avoid excess calcium; restore supply after calving as advised by a vet to reduce milk-fever risk." if late else
        "Calcium and phosphorus support bone growth." if stage in ("calf", "growing", "heifer", "young_male") else
        "Regular minerals support fertility and coat condition.")
    S["vitamins"] = "Green fodder supplies carotene (vitamin A precursor); sunlight supports vitamin D." + (
        " Vitamin E and selenium in late pregnancy can help reduce retained placenta — consult a vet." if late else
        " Ensure green fodder for vitamin A to support milk yield and fertility." if lactating else
        " Vitamin A is especially important for growth and fertility in young stock." if stage in ("calf", "growing", "heifer", "young_male") else "")
    wv = qv("water")
    S["water"] = (f"Estimated {wv}. " if wv else "") + "Provide clean water at all times, at least 3–4 times a day." + (
        " Lactating animals drink much more; water shortage directly reduces milk yield." if lactating else "") + (
        " Buffaloes also benefit from wallowing or water sprinkling in hot weather." if is_buffalo else "")
    special = []
    if lactating and milk and milk >= 15: special.append("High yield: risk of acidity with high concentrate — add buffer (sodium bicarbonate) only as advised and maintain dry fodder.")
    if late: special.append("Late pregnancy: keep the animal in good (not fat) condition; avoid sudden feed changes in the final weeks.")
    if pregnant and not late: special.append("Early/mid pregnancy: maintain feed quality; no major increase in concentrate is needed yet.")
    if stage == "older": special.append("Older animal: check teeth and offer chopped or soaked fodder; monitor body condition monthly.")
    if stage in ("heifer",): special.append("Heifer: monitor weight gain monthly to plan first breeding at the right body weight.")
    if sex == "Male": special.append("Male: pregnancy and lactation guidance does not apply.")
    if is_buffalo: special.append("Buffalo: provide shade, wallowing or sprinkling in summer to protect feed intake and fertility.")
    if not special: special.append("Introduce any feed change gradually over 7–10 days and monitor body condition.")
    S["special"] = " ".join(special)
    return S
