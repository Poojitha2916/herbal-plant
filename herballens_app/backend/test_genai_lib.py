import os
import google.generativeai as genai
from dotenv import load_dotenv

load_dotenv()

api_key = os.environ.get("GEMINI_API_KEY")
genai.configure(api_key=api_key)

print("Trying with google.generativeai library...")
try:
    model = genai.GenerativeModel('gemini-1.5-flash')
    response = model.generate_content("Hi")
    print("SUCCESS with gemini-1.5-flash")
    print(response.text)
except Exception as e:
    print(f"FAILED gemini-1.5-flash: {e}")

try:
    model = genai.GenerativeModel('gemini-pro')
    response = model.generate_content("Hi")
    print("SUCCESS with gemini-pro")
    print(response.text)
except Exception as e:
    print(f"FAILED gemini-pro: {e}")
