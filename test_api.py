import requests

key = "bf335c6e7ab847dfab8ec5866c7c45ba.CEvcZWV0qNk92npW"
headers = {"Authorization": f"Bearer {key}"}
try:
    res = requests.get("https://openrouter.ai/api/v1/auth/key", headers=headers)
    print("OpenRouter status:", res.status_code)
    print("OpenRouter response:", res.text)
except Exception as e:
    print(e)
