import requests
import json

url = "http://localhost:11434/api/tags"

print(f"Querying {url}...")
try:
    response = requests.get(url, timeout=10)
    if response.status_code == 200:
        models = response.json().get('models', [])
        print("Available models via API:")
        for m in models:
            print(f" - {m['name']}")
    else:
        print(f"Error: {response.status_code} - {response.text}")
except Exception as e:
    print(f"Exception: {e}")
