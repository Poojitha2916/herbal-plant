import os
from google import genai
from dotenv import load_dotenv

load_dotenv()

api_key = os.environ.get("GEMINI_API_KEY")
client = genai.Client(api_key=api_key)

print("Trying gemini-2.5-flash...")
try:
    response = client.models.generate_content(
        model='gemini-2.5-flash',
        contents="Hi"
    )
    print("SUCCESS with gemini-2.5-flash")
except Exception as e:
    print(f"FAILED gemini-2.5-flash: {e}")
