import logging

from rich.console import Console

from app.assistant.assistant import KaraAssistant


logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s: %(message)s",
)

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