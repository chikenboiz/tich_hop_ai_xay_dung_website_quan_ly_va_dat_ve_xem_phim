import os
from google import genai
from google.genai import types
from dotenv import load_dotenv

load_dotenv()
try:
    print("Import successful")
    # Just checking types
    c = types.Content(role="user", parts=[types.Part(text="test")])
    print("Content creation successful")
except Exception as e:
    print(f"Error: {e}")
