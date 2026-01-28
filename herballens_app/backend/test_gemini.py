import os
from google import genai
from dotenv import load_dotenv

load_dotenv()

api_key = os.environ.get("GEMINI_API_KEY")
print(f"Using API Key: {api_key[:10]}...")

try:
    client = genai.Client(api_key=api_key)
    response = client.models.generate_content(
        model='gemini-flash-latest',
        contents="Tell me about hairfall treatment with herbs."
    )
    print("Response text:")
    print(response.text)
except Exception as e:
    print(f"Error: {e}")
