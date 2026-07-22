from app.providers.interfaces import LLMProvider


class DummyLLMProvider(LLMProvider):
    """
    Тестовый провайдер LLM. 
    Вместо обращения к платному API он просто возвращает текст, 
    показывая, как именно система собрала контекст для нейросети.
    """

    async def generate_response(self, prompt: str, context: str | None = None) -> str:
        # В реальном продакшене здесь будет вызов openai.ChatCompletion.acreate(...)
        
        response = (
            "🤖 [MOCK LLM ANSWER]\n"
            "Я тестовая нейросеть. Вот какой контекст я получила от векторной базы данных "
            "для ответа на вопрос пользователя:\n\n"
            "===================================\n"
            f"{prompt}\n"
            "===================================\n"
            "Если бы я была настоящей LLM, я бы сгенерировала краткий ответ на основе этого текста."
        )
        return response