
import os
from google import genai
from PIL import Image
from dotenv import load_dotenv
import time

load_dotenv()
api_key = os.getenv("GEMINI_API_KEY")

if not api_key:
    print("No API Key found")
    exit()

client = genai.Client(api_key=api_key)
# Try a list of models to see which one works
models_to_try = [
    "gemini-2.0-flash", 
    "gemini-2.5-flash", 
    "gemini-2.0-flash-lite-preview", 
    "gemini-2.0-flash-lite-001",
    "gemini-flash-lite-latest",
    "gemini-2.0-flash-001"
]

# Create a dummy image
img = Image.new('RGB', (200, 200), color=(0, 255, 0)) # Green box

prompt = "What color is this box? Respond in JSON: {\"color\": \"...\"}"

for model_id in models_to_try:
    try:
        print(f"\n--- Testing Gemini with {model_id} ---")
        response = client.models.generate_content(
            model=model_id,
            contents=[prompt, img]
        )
        print(f"SUCCESS with {model_id}!")
        print(f"Response: {response.text}")
        break # Stop if one works
    except Exception as e:
        print(f"FAILED with {model_id}: {e}")
        if "429" in str(e):
            print("Quota exhausted for this model. Trying next...")
        time.sleep(1)
