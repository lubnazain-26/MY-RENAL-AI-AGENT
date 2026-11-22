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