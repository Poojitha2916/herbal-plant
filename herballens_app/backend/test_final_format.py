
import requests
import json

def test_chat():
    url = "http://localhost:5000/chat"
    # Testing new entries: bad breath (small), mosquito bites (small), sepsis (big/serious)
    queries = [
        "suggest herbal plant for bad breath",
        "herbal remedy for mosquito bites",
        "what to do for sepsis"
    ]
    
    headers = {"Content-Type": "application/json"}
    
    for query in queries:
        print(f"\nTesting query: {query}")
        payload = {"query": query}
        try:
            response = requests.post(url, json=payload, headers=headers)
            print(f"Status Code: {response.status_code}")
            print(f"Response: {response.text}")
        except Exception as e:
            print(f"Error: {e}")

if __name__ == "__main__":
    test_chat()
