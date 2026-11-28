from app.skills.manager import SkillManager
from app.llm.manager import LLMManager
from app.llm.prompts import PromptBuilder

skill_manager = SkillManager()
registry = skill_manager.registry

manager = LLMManager()
system_prompt = PromptBuilder.build_system_prompt(registry)

commands = [
    "search for Python tutorials",
    "how much is an iPhone 12?",
    "find the latest iPhone 12 prices",
    "compare iPhone 12 and iPhone 13",
    "search for the best Java Spring Boot courses",
]

for command in commands:
    print("\n" + "=" * 60)
    print("USER COMMAND:", command)

    response = manager.ask(
        command,
        system_prompt=system_prompt,
    )

    if response.success:
        print("\nRAW MODEL RESPONSE:")
        print(response.content)
    else:
        print("\nERROR:")
        print(response.error)
