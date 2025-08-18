from dotenv import load_dotenv
import os
from openai import AsyncOpenAI

load_dotenv()

openai_api_key = os.getenv("OPENAI_API_KEY")
openai_client = AsyncOpenAI(api_key=openai_api_key)
