
class PromptBuilder:
    """
    Builds dynamic prompts for Kara's reasoning engine.

    Available capabilities are supplied by the
    CapabilityRegistry instead of being hardcoded.
    """

    SYSTEM_PROMPT = """
You are Kara's reasoning engine.

Your job is to convert natural language into structured JSON.

You must not answer the user directly.

Rules:

- Return ONLY valid JSON.
- Never explain your reasoning.
- Never use Markdown.
- Never include additional text.
- Use only registered intents.
- Never invent capabilities.
- If a request is unsupported, return unknown.
- Extract relevant information into the entities object.

Required output format:

{
    "intent": "supported_intent",
    "entities": {}
}

If you cannot understand or support a request:

{
    "intent": "unknown",
    "entities": {}
}
"""

    @classmethod
    def build_system_prompt(cls, registry=None) -> str:
        """
        Build a system prompt using registered capabilities.
        """

        if registry is None:
            return cls.SYSTEM_PROMPT

        intents = registry.get_intents()
        capabilities = registry.describe()

        intent_list = "\n".join(
            f"- {intent}"
            for intent in intents
        )

        return f"""
{cls.SYSTEM_PROMPT}

========================================
KARA'S REGISTERED CAPABILITIES
========================================

{capabilities}

========================================
SUPPORTED INTENTS
========================================

{intent_list}

========================================
TASK EXTRACTION RULES
========================================

For opening an application:

{{
    "intent": "open_application",
    "entities": {{
        "application": "Firefox"
    }}
}}

For checking CPU usage:

{{
    "intent": "cpu_status",
    "entities": {{}}
}}

For browser navigation:

{{
    "intent": "browser_open",
    "entities": {{
        "url": "https://github.com"
    }}
}}

For browser searching:

{{
    "intent": "browser_search",
    "entities": {{
        "query": "Python documentation"
    }}
}}

IMPORTANT:

1. Select intents only from the registered intent list.
2. Use the skill descriptions to understand what each skill does.
3. Extract the information needed by the selected skill.
4. Do not invent unsupported actions.
5. Return unknown if no registered capability can handle the request.
6. Return exactly one task in the required JSON format.
"""

    @classmethod
    def user_prompt(cls, command: str) -> str:
        return f"User command:\n{command}"
