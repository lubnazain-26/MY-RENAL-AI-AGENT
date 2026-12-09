in_price = 0.30    # USD per 1M input tokens, from the pricing page
out_price = 2.50   # USD per 1M output tokens, from the pricing page

per_question = (1965 * in_price + 107 * out_price) / 1_000_000
print(f"Cost per answered question: ${per_question:.5f}")
print(f"Cost per 1,000 questions:   ${per_question * 1000:.2f}")
