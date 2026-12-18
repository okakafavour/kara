class LLMProviderRegistry:
    """
    Stores and retrieves registered LLM providers.
    """

    def __init__(self):
        self._providers = {}

    def register(self, name: str, provider) -> None:
        if not name:
            raise ValueError("Provider name cannot be empty.")

        self._providers[name] = provider

    def get(self, name: str):
        return self._providers.get(name)

    def has(self, name: str) -> bool:
        return name in self._providers

    def available_providers(self) -> list[str]:
        return list(self._providers.keys())
