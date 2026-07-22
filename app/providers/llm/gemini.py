from openai import AsyncOpenAI
from app.core.config import settings
from app.providers.interfaces import LLMProvider


class GeminiLLMProvider(LLMProvider):
    """Провайдер для работы с бесплатными моделями через OpenRouter с автоподбором."""

    def __init__(self) -> None:
        if not settings.GEMINI_API_KEY:
            raise ValueError("GEMINI_API_KEY не задан в файле .env!")

        self.client = AsyncOpenAI(
            base_url="https://openrouter.ai/api/v1",
            api_key=settings.GEMINI_API_KEY,
        )
        # Приоритетный список моделей (в порядке предпочтения)
        self.priority_models = [
            "google/gemini-2.0-flash-exp:free",
            "google/gemini-2.0-flash-lite-preview-02-05:free",
            "google/gemini-flash-1.5:free",
            "meta-llama/llama-3.3-70b-instruct:free",
            "deepseek/deepseek-r1:free",
        ]

    async def _get_active_free_model(self) -> str:
        """Динамически запрашивает список доступных бесплатных моделей."""
        try:
            models_list = await self.client.models.list()
            available_ids = {m.id for m in models_list.data}

            # 1. Ищем первую совпавшую из нашего списка приоритетов
            for model_id in self.priority_models:
                if model_id in available_ids:
                    return model_id

            # 2. Если наших приоритетов нет, берем ЛЮБУЮ модель с суффиксом :free
            free_models = [m.id for m in models_list.data if m.id.endswith(":free")]
            if free_models:
                return free_models[0]
        except Exception:
            pass

        # Дефолтный фолбэк, если список получить не удалось
        return "google/gemini-2.0-flash-exp:free"

    async def generate_response(self, prompt: str, context: str | None = None) -> str:
        try:
            final_prompt = f"Контекст:\n{context}\n\nВопрос: {prompt}" if context else prompt

            # Автоматически получаем активный бесплатный слаг
            active_model = await self._get_active_free_model()

            response = await self.client.chat.completions.create(
                model=active_model,
                messages=[{"role": "user", "content": final_prompt}],
            )
            return response.choices[0].message.content or "Пустой ответ"
        except Exception as e:
            return f"❌ Ошибка генерации OpenRouter API: {str(e)}"