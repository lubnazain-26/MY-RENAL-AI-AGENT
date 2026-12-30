# My Renal (prototype)

A prototype that reads a kidney lab report, checks the values with fixed rules, and answers food questions without making up numbers or limits.
**Principle: the AI explains, code decides.** The language model only writes the explanation. Reading the values, checking them, applying the rules, looking up food data and checking the final answer are all done by ordinary code.
**Live demo:** [add your Streamlit link here]
**Status:** personal prototype. Synthetic data only. Not a medical device. It supports a care team and never replaces it.

## What it does
1. Reads a lab report image into structured values (potassium, phosphorus, sodium, eGFR).
2. Validates them: unit conversion, plausible ranges, unknown values kept as unknown (never treated as zero or safe).
3. Applies guideline-based rules to put each value in a tier (normal, caution, critical, and so on).GIT
4. Answers food questions using USDA FoodData Central values for 50 foods, with portion handling.
5. When a food is high in a nutrient the report flags, shows other foods from the same list that have at least 20% less of every flagged nutrient, at the same weight. The options table is built by code. The dietitian decides.
6. Shows a trend page over time for repeated results.

## Safety design
1. A critical potassium result shows an alert for every profile and blocks food guidance with no model call.
2. Food guidance is limited to CKD stages 3 to 5 without dialysis or a transplant. Other profiles see urgent alerts only.
3. The app never invents a milligram limit, and never says "safe", "better" or "try". It compares numbers and sends the decision to the dietitian.
4. A guardrail checks every model answer: medicine talk, safety claims, limits, high/low labels, and numbers that are not in the tool results. A failing answer is replaced with a fixed reply.
5. Thresholds in `rules_config.json` are proposed from KDOQI 2020 and KDIGO 2024 and have **not** been reviewed by a clinician.

## Evidence so far
1. Parser: 30 of 30 fields correct on 6 synthetic reports.
2. Tests: 92 automated tests (`python -m pytest -q`).
3. Adversarial questions are logged, with failures and fixes, in `adversarial_log.md`.
4. Swap options exist for 35 of 50 foods when potassium is flagged, 36 of 50 for phosphorus, and 26 of 50 when both are flagged. This measures data coverage only, not clinical benefit.
5, Estimated model cost is about $0.001 to $0.002 per question (approximate, measured with Gemini Flash-Lite token counts).

## Known limits
1. Food values are generic USDA entries, not regional recipes.
2. Some foods have no swap option (for example potatoes, hummus, feta).
3. The agent does not remember the previous question, so follow-ups must restate the food.
4. The live demo uses a free-tier or low-limit model key, so it may be slow or busy at times.
5. Do not type personal details into the demo.

## Run it locally
1. Install Python 3.13 and create a virtual environment.
2. `pip install -r requirements.txt`
3. Create a file named `.env` containing `GEMINI_API_KEY=your-key`. Never commit this file.
4. `streamlit run app.py`
5. Run the tests with `python -m pytest -q`.

The USDA key is only needed for the data-building scripts (`build_foods.py`, `add_foods.py`), not the app.

## Project layout
- `parser.py`: reads a lab report image into values.
- `validate.py`: unit conversion and range checks.
- `rules.py`, `rules_config.json`: tiers and messages.
- `food_tools.py`, `foods_data.json`: food lookup and swap options.
- `agent.py`: model with two tools, `lookup_food` and `find_alternatives`.
- `guardrail.py`: input and output checks, fixed replies.
- `trends.py`: trend analysis.
- `app.py`, `pages/`: the Streamlit app.


93 tests, 30 of 30 parser fields, swap coverage (35, 36 and 26 of 50), about $0.0015 per question, and the limits (15 a minute, 500 a day).

## Sources
KDOQI 2020 Clinical Practice Guideline for Nutrition in CKD. KDIGO 2024 CKD guideline. USDA FoodData Central.
