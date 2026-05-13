import os
os.environ["ZHIPU_API_KEY"] = "bf335c6e7ab847dfab8ec5866c7c45ba.CEvcZWV0qNk92npW"
from ai_assistant import parse_expense_with_ai
print("Testing API...")
print(parse_expense_with_ai("Bought food for 10 rupees"))
