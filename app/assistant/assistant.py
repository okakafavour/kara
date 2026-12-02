
from rich.console import Console

from app.monitoring.alert_manager import AlertManager
from app.monitoring.alert_dispatcher import AlertDispatcher
from app.monitoring.health_evaluator import HealthEvaluator
from app.monitoring.system_monitor import SystemMonitor
from app.notifications.desktop_notifier import DesktopNotifier
from app.speech.voice_alerter import VoiceAlerter
from app.skills.system.system_info import SystemInfo

from app.brain.brain import Brain
from app.context.context import ContextManager
from app.context.resolver import ContextResolver
from app.conversation.manager import ConversationManager
from app.decision.engine import DecisionEngine
from app.execution.engine import ExecutionEngine
from app.planner.planner import Planner
from app.projects.context import ProjectContext
from app.projects.manager import ProjectManager
from app.response.formatter import ResponseFormatter
from app.session.manager import SessionManager
from app.skills.manager import SkillManager


console = Console()


class KaraAssistant:
    """
    Kara's main entry point.

    Coordinates reasoning, capabilities, planning,
    decisions, execution, and conversation state.
    """

    def __init__(self):

        # -----------------------------
        # State
        # -----------------------------

        self.context = ContextManager()
        self.session = SessionManager()
        self.conversation = ConversationManager()

        # -----------------------------
        # Project State
        # -----------------------------

        self.project_manager = ProjectManager()

        self.project_context = ProjectContext(
            manager=self.project_manager
        )

        # -----------------------------
        # Skills and Capabilities
        # -----------------------------

        self.skill_manager = SkillManager(
            project_context=self.project_context
        )

        # -----------------------------
        # Brain / Reasoning
        # -----------------------------

        self.brain = Brain(
            capability_registry=self.skill_manager.registry
        )

        # -----------------------------
        # Context Resolver
        # -----------------------------

        self.context_resolver = ContextResolver(
            session=self.session
        )

        # -----------------------------
        # Planner
        # -----------------------------

        self.planner = Planner()

        # -----------------------------
        # Response Formatter
        # -----------------------------

        self.formatter = ResponseFormatter()

        # -----------------------------
        # Decision Engine
        # -----------------------------

        self.decision_engine = DecisionEngine()

        # -----------------------------
        # Execution Engine
        # -----------------------------

        self.execution_engine = ExecutionEngine(
            skill_manager=self.skill_manager,
            context=self.context,
            session=self.session,
        )

        # -----------------------------
        # Proactive System Monitoring
        # -----------------------------

        self.system_monitor = SystemMonitor(
            system_info=SystemInfo(),
            evaluator=HealthEvaluator(),
            alert_manager=AlertManager(),
            dispatcher=AlertDispatcher(
                desktop_notifier=DesktopNotifier(),
                voice_alerter=VoiceAlerter(),
            ),
        )

    # =================================================
    # Process Command
    # =================================================

    def process(self, command: str):

        command = command.strip()

        if not command:
            return "Please enter a command."

        # =============================================
        # Conversation Reply
        # =============================================

        if self.conversation.is_reply(command):

            reply = self.conversation.resolve_reply(command)

            if reply == "yes":

                plan = self.conversation.confirm()

                if plan is None:
                    return "There is nothing to continue."

                results = self.execution_engine.execute(plan)

                return self.formatter.format(results)

            if reply == "no":
                return self.conversation.reject()

        # =============================================
        # Brain: Parse and Understand
        # =============================================

        task = self.brain.process(command)

        # =============================================
        # Unknown Command
        # =============================================

        if task["intent"] == "unknown":

            return (
                "I don't understand that request yet, "
                "or I don't currently have a capability "
                "to perform it."
            )

        # =============================================
        # Resolve Context
        # =============================================

        task = self.context_resolver.resolve(task)

        # =============================================
        # Create Execution Plan
        # =============================================

        plan = self.planner.create_plan(task)

        # =============================================
        # Evaluate Plan
        # =============================================

        decision = self.decision_engine.evaluate(
            plan,
            self.session,
        )

        # =============================================
        # Decision Requires Confirmation
        # =============================================

        if not decision.proceed:

            if decision.requires_confirmation:

                return self.conversation.ask_confirmation(
                    plan=plan,
                    question=decision.question,
                )

            return decision.question

        # =============================================
        # Execute
        # =============================================

        results = self.execution_engine.execute(plan)

        return self.formatter.format(results)

    # =================================================
    # Interactive Interface
    # =================================================

    def start(self):

        try:
            self.system_monitor.start()

            console.print("\n[bold magenta]Kara is ready![/bold magenta]")
            console.print("[dim]Type 'exit' or 'quit' to close Kara.[/dim]\n")

            while True:

                try:
                    command = input("kara > ").strip()

                    if not command:
                        continue

                    if command.lower() in ("exit", "quit"):
                        console.print("[yellow]Goodbye![/yellow]")
                        break

                    response = self.process(command)

                    if response:
                        console.print(
                            f"\n[cyan]Kara:[/cyan] {response}\n"
                        )

                except KeyboardInterrupt:
                    console.print("\n[yellow]Kara stopped.[/yellow]")
                    break

                except Exception as error:
                    console.print(
                        f"\n[bold red]An error occurred:[/bold red] "
                        f"{error}\n"
                    )

        finally:
            self.system_monitor.stop()
