from google import genai
from src.core.config import TOkEN_IA

client = genai.Client(api_key=TOkEN_IA)
for model in client.models.list():
    print(model.name)