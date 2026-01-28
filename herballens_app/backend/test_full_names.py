import os
from google import genai
from dotenv import load_dotenv

load_dotenv()

api_key = os.environ.get("GEMINI_API_KEY")
client = genai.Client(api_key=api_key)

print("Trying with models/ prefix...")
try:
    response = client.models.generate_content(
        model='models/gemini-1.5-flash',
        contents="Hi"
    )
    print("SUCCESS with models/gemini-1.5-flash")
except Exception as e:
    print(f"FAILED models/gemini-1.5-flash: {e}")

try:
    response = client.models.generate_content(
        model='models/gemini-1.5-flash-8b',
        contents="Hi"
    )
    print("SUCCESS with models/gemini-1.5-flash-8b")
except Exception as e:
    print(f"FAILED models/gemini-1.5-flash-8b: {e}")
