import os
from google import genai
from dotenv import load_dotenv

load_dotenv()

api_key = os.environ.get("GEMINI_API_KEY")
client = genai.Client(api_key=api_key)

try:
    print("Trying gemini-pro-latest...")
    response = client.models.generate_content(
        model='gemini-pro-latest',
        contents="Hi"
    )
    print("SUCCESS with gemini-pro-latest")
except Exception as e:
    print(f"FAILED gemini-pro-latest: {e}")
