from google import genai
from app import config

client = genai.Client(api_key=config.GEMINI_API_KEY)
print("Model in .env:", config.GEMINI_MODEL)
try:
    r = client.models.generate_content(model=config.GEMINI_MODEL, contents="Say hi")
    print("OK:", r.text)
except Exception as e:
    print("ERROR:", e)
    print("\nModels your key can use:")
    for m in client.models.list():
        if "generateContent" in (m.supported_actions or []):
            print("  ", m.name)