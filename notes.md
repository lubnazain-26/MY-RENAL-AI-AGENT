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