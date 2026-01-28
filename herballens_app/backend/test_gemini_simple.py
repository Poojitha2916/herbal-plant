import os
from google import genai
from dotenv import load_dotenv

load_dotenv()

api_key = os.environ.get("GEMINI_API_KEY")
client = genai.Client(api_key=api_key)

try:
    response = client.models.generate_content(
        model='gemini-1.5-flash',
        contents="Give me a 1 sentence herbal remedy for cold."
    )
    print("Gemini Response:", response.text)
except Exception as e:
    print("Gemini Error:", e)
