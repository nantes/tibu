import requests
import json
import time

url = "http://localhost:11434/api/pull"
payload = {
    "name": "llama3.1:8b",
    "stream": False
}

print(f"Triggering pull for {payload['name']} on {url}...")
print("This tells the background server to recognize/download the model.")
print("It might take a moment if it needs to copy files...")

try:
    start_time = time.time()
    response = requests.post(url, json=payload, timeout=300) # Long timeout for pull
    print(f"Status Code: {response.status_code}")
    if response.status_code == 200:
        print("Success! Model should now be available via API.")
        print(response.json())
    else:
        print(f"Error: {response.text}")
    print(f"Time taken: {time.time() - start_time:.2f}s")
except Exception as e:
    print(f"Exception during pull: {e}")
