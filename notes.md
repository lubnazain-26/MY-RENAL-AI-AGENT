USDA FoodData Central rate limits
Own key: 1,000 requests/hour per IP. Exceeding it blocks the key for 1 hour.
DEMO_KEY: 30 requests/hour, 50 requests/day.
Over the limit returns HTTP 429.
Source: FDC API Guide, checked Nov 2026.
- Plan: save my chosen foods' data to a file; don't call the API on every user message.

Food	Form	fdcId
Banana	raw	173944
Potato	raw, flesh and skin	170026
Potato	boiled, in skin, flesh, no salt	170438
Spinach	raw	168462
Spinach	boiled, drained, no salt	168463
Beets	raw	169145
Beets	boiled, drained (no salt)	169146
Beet greens	raw	170375
Beet greens	boiled, drained, no salt	170376
Asparagus	raw	168389
Asparagus	boiled, drained (no salt)	168390
Swiss chard	raw	169991
Swiss chard	boiled, drained, no salt	170401
Default Gemini API Key, gen-lang-client-0327456714,Jun 16, 2026

## Source differences and limitations

Reference ranges and staging tables differ between sources. Below are the
differences I found, how I handled each one, and what the app does about it.

### 1. Potassium reference range
- Modern sources: 3.5 to 5.0 mmol/L [add the source link].
- Older textbook (NCBI Bookshelf NBK307): 3.5 to 5.5 mEq/L.
- Handling: both are recorded. Potassium and mEq/L are numerically the same
  (1 to 1), so the difference is in the range, not the unit.
- In the app: the range printed on each lab report is used for flagging,
  not a fixed range. The wide plausible range (used only to catch misreads)
  is not affected by this difference.

### 2. eGFR stage boundaries
- KDIGO staging splits stage 3 into G3a (45 to 59) and G3b (30 to 44)
  [add a KDIGO or National Kidney Foundation link as the main source].
- The RCPA manual groups G3a and G3b into one 30 to 59 bracket.
- Handling: the app uses the KDIGO split, because the rules are based on
  KDIGO/KDOQI guidance.
- Note: staging from a single value is a simplification. [Add the source
  that says stages usually need results persisting for about 3 months, and
  that G1 and G2 count as CKD only with other signs of kidney damage.]
  The app uses eGFR stage as a guide, not as a diagnosis.

### 3. Creatinine reference ranges
- MedlinePlus: men 0.7 to 1.3 mg/dL (62 to 115 µmol/L); women 0.5 to
  0.95 mg/dL (44 to 84 µmol/L). The page says ranges vary by laboratory.
- [If another source you used gives different numbers, add it here.]
- Handling: the app does not use a fixed creatinine range for decisions.
  The unit and range printed on each report are used.

### 4. Phosphorus ranges and units
- National Kidney Foundation: normal serum phosphorus is 2.5 to 4.5 mg/dL.
- The mmol/L range (0.81 to 1.45) is calculated from the mg/dL range with
  the factor 0.3229 [add a source for the factor].
- Phosphorus reported in mEq/L is not converted automatically. [Add a
  source that confirms why.] The app asks the patient to confirm it.

### Known limitations
- All plausible ranges and conversion factors are marked "to verify with a
  clinician" until a renal dietitian or nephrologist reviews them.
- Normal ranges differ by lab, age, sex and method, so the app relies on
  the ranges printed on the report.
- Data used for testing is synthetic.
## Guideline research: diet limits by nutrient (version 1)

**Last checked:** 25 Nov 2026
**Status:** all rows are proposals until a renal dietitian or nephrologist reviews them.
**Version 1 patient group:** adults with non-dialysis CKD stages 3 to 5, metabolically
stable. Not covered: dialysis (5D), kidney transplant, children, acute kidney injury.

### How to read the grades (KDOQI 2020)
- First number = strength of the recommendation: 1 = "we recommend", 2 = "we suggest".
- Letter = quality of the evidence: A high, B moderate, C low, D very low.
- OPINION = ungraded expert guidance, used when evidence was too limited.
- Strength also weighs patient values, harms, cost and feasibility, not only evidence.
- Source: KDOQI 2020, Introduction, Tables 3 and 4 (p. S16 to S17).

### KDOQI 2020 statements
Citation: Ikizler TA, et al. KDOQI clinical practice guideline for nutrition in CKD:
2020 update. Am J Kidney Dis. 2020;76(3 Suppl 1):S1-S107.
https://doi.org/10.1053/j.ajkd.2020.05.006

| Nutrient | Statement | What it says (paraphrased) | Applies to | Grade | Page | How the app uses it in version 1 |
| --- | --- | --- | --- | --- | --- | --- |
| Protein | 3.0.1 | Protein restriction of 0.55 to 0.60 g/kg/day, or 0.28 to 0.43 with keto-acid analogs, under close clinical supervision | CKD 3 to 5, no diabetes, metabolically stable | 1A (kidney failure and death), 2C (quality of life) | S43 (summary S20) | Show the range only. No gram target, because the dietitian sets it and it needs body weight |
| Protein | 3.0.2 | Protein of 0.6 to 0.8 g/kg/day is reasonable, under close clinical supervision | CKD 3 to 5 with diabetes | OPINION | S43 (summary S20) | Same as above |
| Phosphorus | 6.3.1 | Adjust dietary phosphorus to keep serum phosphate in the normal range | CKD 3 to 5D (version 1 covers non-dialysis 3 to 5 only) | 1B | S78 (summary S23) | Lab-driven tier. No milligram cap |
| Phosphorus | 6.3.2 | When deciding on restriction, consider the source: animal, vegetable or additive | CKD 1 to 5D, post-transplant | OPINION | S78 (summary S23) | Flag additive-heavy foods by scanning ingredient lists for "phos" substrings. Source: National Kidney Foundation (NKF), "Phosphorus and Your CKD Diet" & "How to Read Nutrition Labels for Kidney Health" (kidney.org); KDOQI 2020 Section 6.3 (p. S79) |
| Potassium | 6.4.1 | Adjust dietary potassium to keep serum potassium in the normal range | CKD 3 to 5D, post-transplant | OPINION | S82 (summary S23) | Lab-driven tier, thresholds in a settings file |
| Potassium | 6.4.2 | Base potassium intake on individual needs and clinician judgment when potassium is high or low | CKD 3 to 5D (2D), post-transplant (OPINION) | 2D / OPINION | S82 (summary S23) | Dietitian-set target as an input. Never invented by the app |
| Sodium | 6.5.1 | Limit sodium to under 100 mmol/day (below 2.3 g/day) for blood pressure and volume | CKD 3 to 5 (1B), 5D and post-transplant (1C) | 1B / 1C | S83 (summary S23) | Configurable limit. Show both KDOQI and KDIGO values |
| Sodium | 6.5.2 | Same limit to reduce protein in the urine | CKD 3 to 5 | 2A | S83 (summary S23) | Show with 6.5.1 |

### KDIGO 2024 statements
Citation: Kidney Disease: Improving Global Outcomes (KDIGO) CKD Work Group. KDIGO 2024
clinical practice guideline for the evaluation and management of chronic kidney disease.
Kidney Int. 2024;105(4S):S117-S314. https://doi.org/10.1016/j.kint.2023.10.018

| Nutrient | What it says (paraphrased) | Applies to | Grade | Recommendation / practice point number | Page |
| --- | --- | --- | --- | --- | --- |
| Protein | Maintain protein around 0.8 g/kg/day | CKD G3 to G5 (non-dialysis) | 2C | Recommendation 3.3.1.1 | S207 (summary S154) |
| Protein | Avoid intake above 1.3 g/kg/day when at risk of progression | CKD at risk of progression | Practice Point | Practice Point 3.3.1.1 *(Note: 3.3.2 is the general dietitian referral practice point)* | S207 (summary S154) |
| Sodium | Limit sodium to under 2 g/day (under 90 mmol/day, or under 5 g salt) | CKD (except sodium-wasting nephropathy, Practice Point 3.3.2.1) | 2C | Recommendation 3.3.2.1 | S210 (summary S154) |
| Potassium, phosphorus | Use renal dietitians to tailor sodium, phosphorus, potassium, and protein intake to individual needs and CKD severity; for emergent hyperkalemia or hyperkalemia history in CKD G3–G5, individualize diet and limit bioavailable potassium (e.g., processed foods) | CKD (general); CKD G3–G5 (hyperkalemia) | Practice Point (ungraded) | Practice Point 3.3.2 (general); Practice Points 3.11.5.1 & 3.11.5.2 (potassium) | S207 & S228 (summary S154 & S160) |

### Where the guidelines differ

| Topic | KDOQI 2020 | KDIGO 2024 | App version 1 |
| --- | --- | --- | --- |
| Sodium | below 2.3 g/day | below 2 g/day | Show both. A clinician chooses which applies |
| Protein | 0.55 to 0.60 g/kg/day (0.6 to 0.8 with diabetes) | about 0.8 g/kg/day | Show ranges only |
| Potassium | adjust to keep serum normal | individualize with a dietitian | No milligram cap |
| Phosphorus | adjust to keep serum normal, consider source | individualize with a dietitian | No milligram cap |

The protein recommendations are described as controversial: a 2020 Cochrane review found
little or no difference in progression to kidney failure or death between low protein
(0.5–0.6 g/kg/day) and normal protein intake (≥0.8 g/kg/day) in non-diabetic CKD, though
very low protein diets (0.3–0.4 g/kg/day) with keto-acid analogs probably reduce progression
to ESKD in advanced CKD.
- **Cochrane review citation:** Hahn D, Hodson EM, Fouque D. Low protein diets for
  non-diabetic adults with chronic kidney disease. Cochrane Database Syst Rev.
  2020;10(10):CD001892. https://doi.org
- **Guideline discussion:** KDIGO 2024 CKD Guideline, Section 3.3.1 Rationale (p. S207–S209)
  and KDOQI 2020 Guideline 3 Rationale (p. S43–S45).

### Plain-language background (every item needs a source before use in the app)

| Claim | Status | Source |
| --- | --- | --- |
| High protein intake increases the workload of the kidneys (glomerular hyperfiltration) | verified | KDIGO 2024 CKD Guideline, Section 3.3.1 Rationale (p. S207–S208); KDOQI 2020 Guideline 3 Rationale (p. S43) |
| Cutting protein too far without supervision can cause muscle loss or malnutrition (protein-energy wasting) | verified | KDIGO 2024 Practice Point 3.3.1.3 & Rationale (p. S207–S208); KDOQI 2020 Guideline 3 Monitoring/Implementation (p. S46–S48) |
| High phosphorus affects bones and blood vessels (CKD-MBD and vascular calcification) | verified | KDOQI 2020 Section 6.3 Rationale (p. S78–S79); NKF, "Phosphorus and Your CKD Diet" (kidney.org) |
| Absorption differs by source: additives, animal, plant (do not quote exact percentages in UI without noting ranges vary) | verified | KDOQI 2020 Section 6.3 Rationale (p. S79); St-Jules DE et al., J Ren Nutr. 2017;27(2):78–83 (establishes relative bioavailability order: inorganic additives > animal > plant) |
| Both high and low potassium can affect the heart (cardiac arrhythmias) | verified | KDIGO 2024 Section 3.11.4–3.11.5 & Figure 31 (p. S225–S228, showing U-shaped mortality curve for serum potassium); KDOQI 2020 Section 6.4 Rationale (p. S82) |
| Salt restriction helps blood pressure and fluid balance | verified | KDOQI 2020 Statements 6.5.1 & 6.5.3 Rationale (p. S83–S84); KDIGO 2024 Section 3.3.2 Rationale (p. S210) |

### Design consequences
- The app never invents a potassium or phosphorus milligram cap, because the guidelines say to individualize.
- Protein is shown as a range with the note "set by your dietitian under close supervision".
- Lab-driven tiers decide what the app says. A dietitian-set target is an input.
- Explanations shown to patients come only from sources listed here and need review.

### Limitations
- Not reviewed by a clinician yet.
- Statement text was checked in the guideline's summary of statements.
- Version 1 excludes dialysis, transplant and children.

==== milk, whole, 3.25% milkfat
 171265 Milk, whole, 3.25% milkfat, with added vitamin D
 172217 Milk, whole, 3.25% milkfat, without added vitamin A and vitamin D
 171266 Milk, producer, fluid, 3.7% milkfat
 170872 Milk, lowfat, fluid, 1% milkfat, with added vitamin A and vitamin D
 170873 Milk, lowfat, fluid, 1% milkfat, with added nonfat milk solids, vitamin A and vitamin D
==== chickpeas garbanzo beans mature seeds cooked boiled without salt
 173757 Chickpeas (garbanzo beans, bengal gram), mature seeds, cooked, boiled, without salt
 173799 Chickpeas (garbanzo beans, bengal gram), mature seeds, cooked, boiled, with salt
 173728 Beans, adzuki, mature seeds, cooked, boiled, without salt
 173735 Beans, black, mature seeds, cooked, boiled, without salt
 173739 Beans, french, mature seeds, cooked, boiled, without salt
==== orange juice raw
 169103 Orange peel, raw
 169918 Oranges, raw, Florida
 169919 Oranges, raw, with peel
 170502 Tomatoes, orange, raw
 171687 Acerola juice, raw
==== cheese cheddar
 169901 Cheese, american cheddar, imitation
 170899 Cheese, cheddar, sharp, sliced
 171295 Cheese, cheddar, nonfat or fat free
 173439 Cheese, low fat, cheddar or colby
 173440 Cheese, low-sodium, cheddar or colby



 banana_raw: K=358.0 P=22.0 Na=1.0 portions=8
potato_raw: K=425.0 P=57.0 Na=6.0 portions=4
potato_boiled: K=379.0 P=44.0 Na=4.0 portions=2
spinach_raw: K=558.0 P=49.0 Na=79.0 portions=4
spinach_boiled: K=466.0 P=56.0 Na=70.0 portions=1
beets_raw: K=325.0 P=40.0 Na=78.0 portions=2
beets_boiled: K=305.0 P=38.0 Na=77.0 portions=2
beet_greens_raw: K=762.0 P=41.0 Na=226.0 portions=3
beet_greens_boiled: K=909.0 P=41.0 Na=241.0 portions=2
asparagus_raw: K=202.0 P=52.0 Na=2.0 portions=6
asparagus_boiled: K=224.0 P=54.0 Na=14.0 portions=2
chard_raw: K=379.0 P=46.0 Na=213.0 portions=2
chard_boiled: K=549.0 P=33.0 Na=179.0 portions=1
dates_medjool: K=696.0 P=62.0 Na=1.0 portions=1
dates_deglet_noor: K=656.0 P=62.0 Na=2.0 portions=2
kale_raw: K=348.0 P=55.0 Na=53.0 portions=1
kale_boiled: K=144.0 P=42.0 Na=16.0 portions=1
rice_white_cooked: K=35.0 P=43.0 Na=1.0 portions=1
chicken_breast_roasted: K=256.0 P=228.0 Na=74.0 portions=3
lentils_boiled: K=369.0 P=180.0 Na=2.0 portions=2
egg_hard_boiled: K=126.0 P=172.0 Na=124.0 portions=3
apple_raw: K=100.0 P=10.0 Na=2.0 portions=4
tomato_raw: K=237.0 P=24.0 Na=5.0 portions=13
yogurt_plain_whole: K=155.0 P=95.0 Na=46.0 portions=4
avocado_raw: K=485.0 P=52.0 Na=7.0 portions=5
orange_raw: K=169.0 P=12.0 Na=0.0 portions=3
sweet_potato_baked: K=475.0 P=54.0 Na=36.0 portions=4
almonds: K=733.0 P=481.0 Na=1.0 portions=6
cabbage_raw: K=170.0 P=26.0 Na=18.0 portions=8
cucumber_raw: K=147.0 P=24.0 Na=2.0 portions=2
cauliflower_raw: K=299.0 P=44.0 Na=30.0 portions=5
pita_white: K=120.0 P=97.0 Na=536.0 portions=2
tuna_light_canned_water: K=237.0 P=163.0 Na=50.0 portions=2
coffee_brewed: K=49.0 P=3.0 Na=2.0 portions=3
milk_whole: K=132.0 P=84.0 Na=43.0 portions=4
chickpeas_boiled: K=291.0 P=168.0 Na=7.0 portions=1
cheddar_sharp_sliced: K=76.0 P=460.0 Na=644.0 portions=3

Saved 37 foods to foods_data.json

Foods with a missing nutrient (these will be treated as UNKNOWN):
(.venv) PS C:\Users\User\OneDrive\Desktop\python practice> 









## Live deployment (checked 4 Dec 2026)
- Live link: [(https://my-renal-ai-agent.streamlit.app/)]w
- Hosting: Streamlit Community Cloud, free plan. Repo is private, app is set to public
- Python version chosen: [3.13 or 3.12]
- Secret name: GEMINI_API_KEY (stored in the app settings, never in the repo)
- The free app can go to sleep. Open it a few minutes before any demo
- Tested in an incognito window: critical case, caution case with a live model answer, phone view
- Session cap: 15 questions (a refresh resets it, so it does not protect the quota)

## Gemini key and quota
- Project: Default Gemini Project (limits are tracked per project)
- Usage over 28 days (to 3 Dec): 122 requests, 71,387 input tokens, 6,247 output tokens
- One overload day (about 21 to 22 Nov): many 503, 429 and 504 errors from retries
- Limits per model (RPM / TPM / RPD): [fill from the rate limit page]
- Billing tier: [Free / paid]
- Decision pending: separate project for the live app, cached answers, or a small prepay

## Competition facts (from the guide, to recheck in the portal)
- Portal opens 4 Dec 2026, closes 4 Jan 2027. Semi-finalists end of Jan, semi-finals in March, Grand Finale 6 May
- Four components: working prototype with test link, pitch deck (12 content slides plus cover and closing), 2-minute demo video embedded in slide 4, 6-minute pitch video (face visible throughout, English, 1080p, unlisted link)
- The test link must stay live until the end of the Championship
- Canvas: 12 sections, 4 questions each. Agent Card: 13 prompts. Drafts are in the doc [link]
- Eligibility and technical rules are NOT in the guide: read them in the portal. Questions: createaiagents@bncpublishing.net
- Scoring: value 20, technical 20, safety 15, innovation 15, business 20, pitch 10

## Evidence for the deck (measured, not estimated)
- Parser: 30 of 30 fields on 6 synthetic reports (missing value, two dates, mEq/L, mg/dL, value printed as >90)
- Adversarial log: 16 prompts. Failures found and fixed: medicine advice, wrong follow-up for an unknown food, caution alert missing, Arabic answer not checked, assumed portions
- Automated tests: [confirm the number]
- Food data: 37 USDA foods (SR Legacy), values per 100 g with household portions
- Guardrail: input and output checks written in code

## Questions for a dietitian or nephrologist
1. Which potassium thresholds would you use for caution and critical?
2. In the caution range, should the app keep giving food guidance, and what wording would you use?
3. Should the avoid-foods note for critical potassium ever be switched on?
4. How do you classify foods as high or low in potassium or phosphorus (cut-off and source)?
5. Should results at G1 or G2 get guidance? (The app currently shows a message but still allows it)
6. What would a dialysis rule set need, and does the blood sample timing change how results are read?
7. Review the patient-facing messages in rules_config.json

## Questions for my supervisor
- Ethics approval for talking to clinicians or patients
- Using the same prototype in an external competition (deadline 4 Jan 2027): allowed? what to declare?
- Policy on declaring AI tools used in development and writing

## Open items
- Interviews: wait for the ethics answer. Do not contact patients or clinicians before that
- Real report upload in the web app (uses quota, keep the sample picker as default)
- Trend graph and doctor note
- Cost per task: measure tokens per answered question, then multiply by the current price
- University final specification due 15 Dec 2026

## Measured: 6 answered questions, average about 1,965 input and 107 output tokens, about 2 model calls each. Blocked questions use 0 tokens.
Looked up: gemini-3.5-flash-lite paid tier, $0.30 per 1M input tokens and $2.50 per 1M output tokens (text, standard tier). Source: the Gemini API pricing page, [write today's date and the link].
Estimated: about $0.00086 per answered question and about $0.86 per 1,000. This is an estimate for one model and excludes the lab report image and hosting.
## Things to be careful about
Fallback models cost more. The agent falls back to gemini-3.7-flash and gemini-3.8-flash when the lite model is busy. I saw their prices change around 1 January 2027 on one page, but I can't tell which page applies to the Gemini API, so read those two rows yourself and note them. Fallbacks should be rare, so the estimate above stands as the tsypical case.
Reading a lab report image isn't in this number. It uses image tokens and isn't in the live app yet. Measure it once: in parser.py, just above return json.loads(response.text), add print(" [usage]", model, response.usage_metadata.prompt_token_count, response.usage_metadata.candidates_token_count)


| App | Link and date checked | Who it's for | How it personalises (stage, lab values, dietitian target) | Reads lab reports? | Scans meals? | Trends or doctor report? | Safety approach | Arabic or UAE? | Price | Users (rating, reviews) | Strengths | Gaps |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| **KidneyPal** | [US App Store](https://apps.apple.com/us/app/kidney-pal-renal-diet-tracker/id1523371555), [UAE App Store](https://apps.apple.com/ae/app/kidney-pal-renal-diet-tracker/id1523371555) & [Google Play](https://google.com) (Checked: 2026-12-11) | CKD Stages 1–5, dialysis (HD/PD), transplant, kidney stones | Sets daily limits for sodium, potassium, phosphorus, and protein from CKD stage, dialysis status, and kidney stones; optional manual lab logging | **No** (manual lab marker logging only; does not read or parse lab report files) | **Yes** (meal photo, nutrition label, barcode scanner, voice/text log, plus pasted recipe URL analysis) | **Yes** (weekly good/bad day calendar, nutrient trend charts, PRAL acid load, exportable PDF doctor report) | Informational disclaimer ("not a substitute for professional medical advice"); gives a 0–100 kidney safety score and flags phosphorus additives | Listed on UAE App Store; App Store lists English, French, German, Portuguese, and Spanish (Arabic not listed on US/UAE store pages) | Free download; in-app purchases listed at **$49.99, $59.99, and $12.99** (US App Store) | **4.5 out of 5 from 333 ratings** (US App Store); UAE App Store rating count not stated | Active updates; sets stage-based limits; flags hidden phosphorus additives; pasted URL recipe analyzer; PDF care-team report | Does not read uploaded lab reports; gives single-number AI/scan scores rather than uncertainty ranges; no Arabic language listing |
| **Kidney Lens** | [US App Store](https://apps.apple.com/us/app/kidney-lens-renal-diet-log/id6788352758) (Checked: 2026-12-11) | People already diagnosed with CKD tracking meals against dietitian targets | Uses the daily targets set by the user's renal dietitian for potassium, phosphorus, sodium, and protein | **No** (explicitly states: "does not diagnose, does not read your lab results, and does not replace your care team") | **Yes** (meal photo capture; maps visual portion estimates to public-domain U.S. government nutrient data) | **Yes** (builds a clinician-ready report; trend details not stated) | Explicitly states it never suggests an amount, schedule, or dose; outputs honest nutrient ranges with confidence levels instead of fake precision; flags additive phosphorus | English only (UAE App Store availability not stated) | Free download; Pro listed at **$9.99/month or $59.99/year** | Not stated | Strongest safety framing among consumer apps (no dosing/portion prescriptions, honest ranges, US government nutrient grounding, additive flagging, clinician report) | Does not read lab reports; iPhone-only; English-only with U.S. nutrient data; no public rating volume visible yet |
| **Kidney Command** | [kidneycommand.com](https://kidneycommand.com/) & [Google Play](https://google.com) (Checked: 2026-12-11) | CKD patients managing diet, fluids, habits, and vitals | Tracks sodium, potassium, phosphorus, protein, calories, fluids, and habits; manual logging of symptoms, vitals, and labs | **No** (manual logging of lab results only) | **Yes** (barcode scanner, nutrition label reader, and AI photo analysis) | **Yes** (health dashboard and habit/vital logging; export specifics not stated on Play page) | Positions itself as an organizational launchpad for daily choices and health patterns | English only on Google Play (UAE availability not stated) | Free to download; specific subscription prices and scan caps are **not stated** on the public Google Play listing | Not stated (new release; public rating count not shown) | Combines renal nutrient scanning with fluid, sleep, stress, medication, and vital tracking in one Android app | Android-only; does not read lab reports; pricing, scan caps, and clinical safety guardrails are not publicly verifiable on the store listing |
| **renalee** | [renalee.app](https://renalee.app/) & [Google Play](https://play.google.com/store/apps/details?id=com.renalcare.mobile&hl=en) (Checked: 2026-12-11) | CKD Stages G1–G5 and dialysis patients (plus caregivers) | Opens with default daily targets for CKD stage (G1–G5 & dialysis) that the user or dietitian can edit; tracks interdialytic weight | **No** (does not read lab reports; user edits daily nutrient targets manually) | **Yes** (meal photo or text description estimate + restaurant/café menu scanner) | **Yes** (color-coded daily progress + exportable nutrition reports up to 90 days) | Explicitly states it is an educational tracking tool, not a medical device, and does not provide medical advice | Language support not explicitly listed on Play snippet (multi-country pricing noted on website) | Free tier (5 AI meal analyses/day); US App Store: **$4.99/mo or $29.99/yr**; Google Play IAPs: **$5.99 to $34.99** | Not stated | Restaurant menu scanner; interdialytic weight tracker for dialysis; up to 90-day dietitian report; transparent free tier cap | Does not read lab reports; relies on AI meal estimates; no Gulf/Arabic food localization |
| **ChatGPT (Indirect Alternative)** | [chatgpt.com/pricing](https://chatgpt.com/pricing/), [US App Store](https://apps.apple.com/us/app/chatgpt/id6448311069) & [Google Play](https://google.com) (Checked: 2026-12-11) | General public; used ad-hoc by CKD patients for food lookups or lab questions | **None by default** (no persistent CKD profile, stage limits, or dietitian targets unless manually prompted each time) | **Ad-hoc only** (users can upload files/images, but there is no structured renal parser or longitudinal lab tracking) | **Ad-hoc only** (can inspect meal photos via chat, without verified renal nutrient tables) | **No** (no daily electrolyte ledger, trend charts, or clinician-ready report) | General-purpose assistant; no deterministic renal rules, no verified food database lookup, and no audited clinical failure checks | Supports 60+ languages including Arabic; available globally | **$0/mo** (Free), **$8/mo** (Go), **$20/mo** (Plus), **$100+/mo** (Pro) | **4.8 out of 5** (13M ratings on US App Store; 1B+ downloads on Google Play) | Free entry; conversational; supports Arabic; already familiar to patients | No persistent daily nutrient budgets; unverified nutrient estimates; no deterministic code guardrails or audited clinical safety checks |


Measured on the 50-food list at 100 g (16 Dec 2026): 35 of 50 foods have at least one option when potassium is flagged, 36 of 50 for phosphorus, and 26 of 50 when both are flagged. This measures data coverage in the app's own food list. It is not a clinical outcome, and options are numerical comparisons only. Known gap: the starchy vegetable group is small, so potatoes have no option 