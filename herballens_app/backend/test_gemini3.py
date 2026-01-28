import os
from google import genai
from dotenv import load_dotenv

load_dotenv()

api_key = os.environ.get("GEMINI_API_KEY")
client = genai.Client(api_key=api_key)

print("Trying gemini-3-flash-preview...")
try:
    response = client.models.generate_content(
        model='gemini-3-flash-preview',
        contents="Hi"
    )
    print("SUCCESS with gemini-3-flash-preview")
    print(response.text)
except Exception as e:
    print(f"FAILED gemini-3-flash-preview: {e}")
