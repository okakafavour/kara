from app.brain.rule_parser import RuleParser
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


class KaraAssistant:
    """
    Kara's main entry point.

    Coordinates:

    - Rule Parser
    - Context Resolver
    - Planner
    - Decision Engine
    - Conversation Manager
    - Execution Engine
    - Session Manager
    - Project Manager
    - Project Context
    - Skill Manager
    - Response Formatter
    """

    def __init__(self):

        # -----------------------------
        # Core Components
        # -----------------------------

        self.parser = RuleParser()
        self.planner = Planner()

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
        # Context Resolver
        # -----------------------------

        self.context_resolver = ContextResolver(
            session=self.session
        )

        # -----------------------------
        # Skills
        # -----------------------------

        self.skill_manager = SkillManager(
            project_context=self.project_context
        )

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

            reply = self.conversation.resolve_reply(
                command
            )

            if reply == "yes":

                plan = self.conversation.confirm()

                if plan is None:
                    return "There is nothing to continue."

                results = self.execution_engine.execute(
                    plan
                )

                return self.formatter.format(results)

            if reply == "no":

                return self.conversation.reject()

        # =============================================
        # Parse Command
        # =============================================

        task = self.parser.parse(command)

        # =============================================
        # Unknown Command
        # =============================================

        if task["intent"] == "unknown":

            return (
                "Sorry, I don't understand "
                "that yet."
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

        results = self.execution_engine.execute(
            plan
        )

        return self.formatter.format(results)