import asyncio
from openai import AsyncOpenAI
from app.core.config import settings

async def main():
    client = AsyncOpenAI(
        base_url="https://openrouter.ai/api/v1",
        api_key=settings.GEMINI_API_KEY,
    )
    models = await client.models.list()
    
    print("🚀 Доступные Gemini модели на OpenRouter:")
    for model in models.data:
        if "gemini" in model.id:
            print(f"- {model.id}")

if __name__ == "__main__":
    asyncio.run(main())