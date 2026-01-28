import os
from google import genai
from dotenv import load_dotenv

load_dotenv()

api_key = os.environ.get("GEMINI_API_KEY")
client = genai.Client(api_key=api_key)

models_to_try = [
    'gemini-2.0-flash',
    'gemini-2.0-flash-lite',
    'gemini-1.5-flash',
    'gemini-1.5-flash-8b',
    'gemini-flash-latest'
]

for model_id in models_to_try:
    print(f"\nTrying model: {model_id}")
    try:
        response = client.models.generate_content(
            model=model_id,
            contents="Hi"
        )
        print(f"SUCCESS with {model_id}")
        break
    except Exception as e:
        print(f"FAILED {model_id}: {e}")
