import urllib.request, json
url = "https://open.bigmodel.cn/api/paas/v4/chat/completions"
headers = {
    "Authorization": "Bearer bf335c6e7ab847dfab8ec5866c7c45ba.CEvcZWV0qNk92npW",
    "Content-Type": "application/json"
}
data = {"model": "glm-4", "messages": [{"role": "user", "content": "Hello"}]}
req = urllib.request.Request(url, data=json.dumps(data).encode('utf-8'), headers=headers)
try:
    res = urllib.request.urlopen(req)
    print("Zhipu Success:", res.read().decode())
except Exception as e:
    print("Zhipu Error:", e)
