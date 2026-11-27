
from rich.console import Console

from app.assistant.assistant import KaraAssistant


console = Console()


def main():
    console.print("""
[bold cyan]
╔══════════════════════════════════════╗
║             KARA AI                  ║
║        DESKTOP ASSISTANT             ║
╚══════════════════════════════════════╝
[/bold cyan]
""")

    kara = KaraAssistant()
    kara.start()


if __name__ == "__main__":
    main()
