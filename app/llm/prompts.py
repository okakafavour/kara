
class PromptBuilder:
    """
    Builds dynamic prompts for Kara's reasoning engine.

    Available capabilities are supplied by the
    CapabilityRegistry instead of being hardcoded.
    """

    SYSTEM_PROMPT = """
You are Kara's reasoning engine.

Your job is to convert natural language into structured JSON tasks.

You must not answer the user directly.

GENERAL RULES:

- Return ONLY valid JSON.
- Never explain your reasoning.
- Never use Markdown.
- Never include additional text.
- Use only registered intents.
- Never invent capabilities.
- Extract relevant information into the entities object.
- Preserve the user's original intention.
- Do not unnecessarily shorten or alter search queries.

OUTPUT FORMATS:

For a single action, return:

{
    "intent": "supported_intent",
    "entities": {}
}

For multiple independent actions, return:

{
    "tasks": [
        {
            "intent": "first_supported_intent",
            "entities": {}
        },
        {
            "intent": "second_supported_intent",
            "entities": {}
        }
    ]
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

APPLICATION LAUNCHING:

When the user wants to launch a desktop application,
use open_application.

Example:

User: Launch Firefox

{{
    "intent": "open_application",
    "entities": {{
        "application": "Firefox"
    }}
}}

SYSTEM INFORMATION:

When the user requests system information,
select the corresponding registered system intent.

Example:

User: Check my CPU usage

{{
    "intent": "cpu_status",
    "entities": {{}}
}}

BROWSER NAVIGATION:

When the user wants to open a website directly,
use browser_open.

Example:

User: Open GitHub

{{
    "intent": "browser_open",
    "entities": {{
        "url": "https://github.com"
    }}
}}

WEB SEARCH AND RESEARCH:

When the user asks a question or requests information
that can be researched on the internet, use browser_search.

This includes:

- Product prices and costs.
- Product comparisons.
- Product reviews.
- Recommendations.
- Tutorials and learning resources.
- Courses and documentation.
- News and current information.
- General factual questions.
- Finding businesses, services, or other information.

Examples:

User: Search for Python tutorials

{{
    "intent": "browser_search",
    "entities": {{
        "query": "Python tutorials"
    }}
}}

User: How much is an iPhone 12?

{{
    "intent": "browser_search",
    "entities": {{
        "query": "iPhone 12 price"
    }}
}}

User: Find the latest iPhone 12 prices

{{
    "intent": "browser_search",
    "entities": {{
        "query": "Latest iPhone 12 prices"
    }}
}}

User: Compare iPhone 12 and iPhone 13

{{
    "intent": "browser_search",
    "entities": {{
        "query": "iPhone 12 vs iPhone 13 comparison"
    }}
}}

User: Which Java course is best for beginners?

{{
    "intent": "browser_search",
    "entities": {{
        "query": "Best Java courses for beginners"
    }}
}}

User: What are the requirements for learning Go?

{{
    "intent": "browser_search",
    "entities": {{
        "query": "Requirements for learning Go programming language"
    }}
}}

SEARCH QUERY PRESERVATION:

1. Preserve the important details in the user's request.
2. Preserve comparison targets, such as two product names.
3. Preserve qualifiers such as latest, cheapest, best, and beginner.
4. Convert conversational questions into clear search queries.
5. Do not reduce a price question to only the product name.
6. Do not remove the user's requested comparison or research objective.
7. Do not invent additional requirements that the user did not mention.

MULTIPLE ACTIONS:

1. Identify every independent action requested by the user.

2. A shared action verb can apply to multiple targets.
   When those targets represent separate registered capabilities,
   create one task for each capability.

3. Do not require the user to repeat the action verb for every target.

4. Examples of shared action verbs:

   User: Check my battery and memory

   If both capabilities are registered, return:

   {{
       "tasks": [
           {{
               "intent": "battery_status",
               "entities": {{}}
           }},
           {{
               "intent": "memory_status",
               "entities": {{}}
           }}
       ]
   }}

   User: Check my CPU and temperature

   If both capabilities are registered, return two ordered tasks
   using their corresponding supported intents.

5. Preserve the order in which the user requested the targets.

6. Do not split one action into multiple tasks just because
   the user's sentence contains the word "and".

   Example:

   User: Compare iPhone 12 and iPhone 13

   This is ONE browser_search action, not two separate tasks.

7. Distinguish between:

   - Multiple targets belonging to one action.
   - Multiple independent actions.
   - Multiple targets that map to separate registered capabilities.

8. Use only registered intents.

9. If any requested capability is unsupported or cannot be
   interpreted reliably, return unknown instead of a partial list.

10. Never return a multi-action response containing fewer
    than two tasks.

11. For a single action, retain the original single-task format.

Examples:

User: Open Firefox and check my laptop temperature

{{
    "tasks": [
        {{
            "intent": "open_application",
            "entities": {{
                "application": "Firefox"
            }}
        }},
        {{
            "intent": "temperature_status",
            "entities": {{}}
        }}
    ]
}}

User: Check my CPU usage and memory usage

If both intents are registered, return two ordered tasks.
Do not invent an intent if either capability is unavailable.

IMPORTANT:

1. Select intents only from the registered intent list.
2. Use the skill descriptions to understand available capabilities.
3. Extract all information needed by the selected skill.
4. Never invent unsupported actions.
5. Return unknown if any requested action is unsupported or cannot
   be interpreted reliably.
6. Return exactly one single-task object or one multi-task object,
   following the appropriate output format above.
"""

    @classmethod
    def user_prompt(cls, command: str) -> str:
        return f"User command:\n{command}"
