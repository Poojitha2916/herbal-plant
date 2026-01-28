
import requests
import os
from PIL import Image

url = "http://127.0.0.1:5000/predict"

# Create a dummy image
img = Image.new('RGB', (224, 224), color = 'red')
img.save('test_plant.jpg')

try:
    with open('test_plant.jpg', 'rb') as f:
        files = {'image': f}
        try:
            response = requests.post(url, files=files)
            print(f"Status Code: {response.status_code}")
            try:
                print(f"Response: {response.json()}")
            except:
                print(f"Response (not JSON): {response.text}")
        except Exception as e:
            print(f"Error: {e}")
finally:
    if os.path.exists('test_plant.jpg'):
        try:
            os.remove('test_plant.jpg')
            print("Cleanup successful.")
        except Exception as e:
            print(f"Cleanup failed: {e}")
