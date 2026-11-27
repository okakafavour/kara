
class CapabilityRegistry:
    """
    Central registry of capabilities available to Kara.

    It provides:
    - Registered skills
    - Supported intents
    - Capability descriptions
    - Skill lookup by intent
    """

    def __init__(self, skills=None):
        self.skills = []
        self._intent_map = {}

        if skills:
            for skill in skills:
                self.register(skill)

    def register(self, skill):
        """
        Register a skill and its supported intents.
        """

        if skill in self.skills:
            return

        for intent in skill.intents:
            existing = self._intent_map.get(intent)

            if existing and existing is not skill:
                raise ValueError(
                    f"Intent '{intent}' is already registered "
                    f"by skill '{existing.name}'."
                )

        self.skills.append(skill)

        for intent in skill.intents:
            self._intent_map[intent] = skill

    def find_skill(self, intent: str):
        """
        Find the skill responsible for an intent.
        """

        return self._intent_map.get(intent)

    def supports(self, intent: str) -> bool:
        """
        Check whether Kara supports an intent.
        """

        return intent in self._intent_map

    def get_intents(self) -> list[str]:
        """
        Return all registered intents.
        """

        return sorted(self._intent_map.keys())

    def get_capabilities(self) -> list[dict]:
        """
        Return metadata for every registered skill.
        """

        return [
            skill.metadata()
            for skill in self.skills
        ]

    def describe(self) -> str:
        """
        Convert registered capabilities into
        readable information for the LLM.
        """

        descriptions = []

        for skill in self.skills:
            descriptions.append(
                f"Skill: {skill.name}\n"
                f"Description: {skill.description}\n"
                f"Supported intents: {', '.join(skill.intents)}"
            )

        return "\n\n".join(descriptions)
