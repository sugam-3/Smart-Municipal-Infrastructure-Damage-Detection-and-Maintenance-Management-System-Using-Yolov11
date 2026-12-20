"""Checks the Gemini settings in backend/.env with one real call and says what is wrong.

Run from the backend folder, with the venv active:   python check_gemini.py
It prints the HTTP result and Google's own error message. The key is never printed.
"""
import json
import os
import ssl
import sys
import urllib.error
import urllib.request

from dotenv import load_dotenv

load_dotenv()
key = os.environ.get("GEMINI_API_KEY", "")
model = os.environ.get("GEMINI_MODEL", "")
base = os.environ.get("GEMINI_URL", "https://generativelanguage.googleapis.com/v1beta/models")

print("LLM_DRAFT_ENABLED =", os.environ.get("LLM_DRAFT_ENABLED", "(not set)"))
print("GEMINI_MODEL      =", model or "(NOT SET)")
print("GEMINI_API_KEY    =", f"set, {len(key)} characters" if key else "(NOT SET)")
if not key or not model:
    sys.exit("Fix the missing value in backend/.env, then run this again.")
if model.startswith("models/"):
    print("Note: GEMINI_MODEL should not start with 'models/'. Remove that part.")

url = f"{base}/{model}:generateContent"
body = json.dumps({"contents": [{"parts": [{"text": "Reply with the single word: ok"}]}]}).encode()
request = urllib.request.Request(url, data=body, headers={
    "Content-Type": "application/json", "x-goog-api-key": key})
try:
    with urllib.request.urlopen(request, timeout=20) as r:
        data = json.loads(r.read().decode())
    print("RESULT: working. Gemini said:", data["candidates"][0]["content"]["parts"][0]["text"].strip())
except urllib.error.HTTPError as error:
    detail = ""
    try:
        detail = json.loads(error.read().decode())["error"]["message"]
    except Exception:
        pass
    print(f"RESULT: Google answered HTTP {error.code}.")
    print("Google says:", detail or "(no message)")
    print({400: "Usually a wrong model name or an invalid key.",
           403: "The key is not allowed to use this API.",
           404: "The model name is wrong. Copy a current one from Google AI Studio.",
           429: "Free limit reached. Wait and try again."}.get(error.code, ""))
except urllib.error.URLError as error:
    reason = error.reason
    print("RESULT: could not connect:", type(reason).__name__, "-", reason)
    if isinstance(reason, ssl.SSLError) or "CERTIFICATE" in str(reason).upper():
        print("This is a certificate problem on this computer (antivirus or network filtering HTTPS).")
    else:
        print("Check the internet connection, a VPN or firewall, and that Google is reachable.")
except TimeoutError:
    print("RESULT: no answer within 20 seconds. Check the connection.")
