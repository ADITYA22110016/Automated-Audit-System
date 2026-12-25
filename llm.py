from openai import OpenAI

from config import settings


class NemotronClient:
    def __init__(self):
        if not settings.nvidia_api_key:
            raise RuntimeError(
                "NVIDIA_API_KEY is not set. Copy .env.example to .env and add your key "
                "(get one at https://build.nvidia.com)."
            )
        self._client = OpenAI(base_url=settings.nvidia_base_url, api_key=settings.nvidia_api_key)

    def complete(self, system_prompt: str, user_prompt: str, temperature: float = 0.2, max_tokens: int = 1024) -> str:
        response = self._client.chat.completions.create(
            model=settings.nemotron_model,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            temperature=temperature,
            max_tokens=max_tokens,
            extra_body={"chat_template_kwargs": {"enable_thinking": settings.nemotron_reasoning}},
        )
        return (response.choices[0].message.content or "").strip()


_client: NemotronClient | None = None


def get_llm() -> NemotronClient:
    global _client
    if _client is None:
        _client = NemotronClient()
    return _client
