
import sys
import os
import json

# Add current directory to path
sys.path.append(os.path.dirname(__file__))

from app import app

def test_chat():
    client = app.test_client()
    print("Testing /chat endpoint with 'cold'...")
    response = client.post('/chat', json={'query': 'cold'})
    data = response.get_json()
    print(f"Response Status: {response.status_code}")
    print(f"Response Data: {json.dumps(data, indent=2)}")
    
    if "Ginger" in data.get("response", ""):
        print("SUCCESS: Found Ginger in response.")
    else:
        print("FAILURE: Ginger NOT found in response.")

def test_predict_fail():
    client = app.test_client()
    print("\nTesting /predict endpoint with empty image (should be 400)...")
    response = client.post('/predict', data={})
    print(f"Response Status: {response.status_code}")
    print(f"Response Data: {response.get_json()}")

if __name__ == "__main__":
    test_chat()
    test_predict_fail()
