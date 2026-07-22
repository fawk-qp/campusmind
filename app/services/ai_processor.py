import json
from app.providers.llm.gemini import GeminiLLMProvider
import logging

logger = logging.getLogger(__name__)

class MessageAIProcessor:
    """Сервис для AI-обработки и категоризации сообщений."""

    def __init__(self):
        self.llm = GeminiLLMProvider()
        
        # Строгий системный промпт, чтобы нейросеть не болтала лишнего, а выдавала только JSON
        self.system_prompt = """
        Ты — умный AI-модератор Telegram-чата. Твоя задача: проанализировать сообщение и извлечь из него суть.
        
        Правила:
        1. Если сообщение — это флуд, короткое согласие ("ок", "спс", "да"), стикер, или не несет смысловой нагрузки -> is_useful: false.
        2. Если сообщение полезное -> is_useful: true.
        3. Категорию (category_name) выбирай из списка или придумай короткую метку (например: "Учеба", "Документы", "Поступление", "Общежитие", "Вопросы"). Если это флуд, пиши "Флуд".
        4. Напиши summary (1-2 предложения) — о чем конкретно сообщение. Если is_useful: false, summary может быть null.
        
        Формат ответа — СТРОГО валидный JSON без markdown-разметки (без ```json ... ```):
        {
            "is_useful": true,
            "category_name": "Документы",
            "summary": "Список документов для поступления в ИТМО."
        }
        """

    async def process_message(self, text: str) -> dict:
        """Отправляет текст в LLM и возвращает разобранный JSON."""
        
        # Если сообщение совсем короткое (например, просто "Да" или смайл), 
        # нет смысла даже тратить API-запросы, отсекаем сразу.
        if len(text.strip()) <= 3:
            return {"is_useful": False, "category_name": "Флуд", "summary": None}

        prompt = f"{self.system_prompt}\n\nСообщение для анализа:\n{text}"

        try:
            # Запрашиваем ответ у нашей LLM (OpenRouter)
            response_text = await self.llm.generate_response(prompt=prompt)
            
            # Очищаем ответ от markdown, если нейросеть всё же его добавила
            clean_text = response_text.replace("```json", "").replace("```", "").strip()
            
            # Парсим JSON
            parsed_data = json.loads(clean_text)
            
            return {
                "is_useful": bool(parsed_data.get("is_useful", False)),
                "category_name": str(parsed_data.get("category_name", "Без категории")),
                "summary": parsed_data.get("summary")
            }

        except json.JSONDecodeError:
            logger.error(f"LLM вернула невалидный JSON: {response_text}")
            # Фолбэк на случай, если нейросеть сошла с ума
            return {"is_useful": True, "category_name": "Неразобранное", "summary": text[:100]}
        except Exception as e:
            logger.error(f"Ошибка при обработке сообщения: {e}")
            return {"is_useful": True, "category_name": "Ошибка AI", "summary": text[:100]}