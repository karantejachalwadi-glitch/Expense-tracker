import sys
import os
from dotenv import load_dotenv

# Load environment variables from .env if present
load_dotenv()

print("--- Diagnostic Script ---")
print(f"Python version: {sys.version}")
print(f"Current Directory: {os.getcwd()}")

modules = ["streamlit", "pandas", "plotly", "sklearn", "dotenv", "PIL"]

for mod in modules:
    try:
        __import__(mod)
        print(f"[OK] {mod}")
    except ImportError as e:
        print(f"[ERROR] {mod}: {e}")

print("\n--- API Key Check ---")
api_key = os.environ.get("OPENROUTER_API_KEY")
if not api_key:
    print("[ERROR] OPENROUTER_API_KEY not found in environment or .env file.")
else:
    print(f"[OK] OPENROUTER_API_KEY is set (starts with {api_key[:4]}...)")

print("\n--- End Diagnostic ---")
