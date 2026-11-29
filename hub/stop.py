import urllib.request, sys
try:
    urllib.request.urlopen(urllib.request.Request("http://127.0.0.1:8777/api/shutdown", method="POST"), timeout=3).read()
    print("GCM Hub 已关闭")
except Exception as e:
    print("GCM Hub 未在运行:", e)
