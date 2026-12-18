
from collections.abc import Callable


class AgentOrchestrator:
    """
    Coordinates the lifecycle of a user objective.

    Current lifecycle:
        understand
        -> resolve context
        -> plan
        -> evaluate decisions
        -> persist objective
        -> request approval when necessary
        -> execute
        -> verify and track progress
        -> format result

    Brain, Planner, DecisionEngine, ExecutionEngine, and
    ObjectiveService remain independent components.

    Protected actions retain their dedicated safety workflows.
    """

    PROTECTED_INTENTS = {
        "send_whatsapp_message",
        "close_process",
    }

    def __init__(
        self,
        *,
        brain,
        context_resolver,
        planner,
        decision_engine,
        execution_engine,
        conversation,
        formatter,
        session,
        conversational_responder=None,
        protected_action_handlers: dict[str, Callable] | None = None,
        objective_service=None,
    ):
        self.brain = brain
        self.context_resolver = context_resolver
        self.planner = planner
        self.decision_engine = decision_engine
        self.execution_engine = execution_engine
        self.conversation = conversation
        self.formatter = formatter
        self.session = session
        self.conversational_responder = conversational_responder

        self.protected_action_handlers = (
            protected_action_handlers or {}
        )

        self.objective_service = objective_service

    def process(self, command: str, context=None) -> str:
        """Understand and process one user objective."""

        if not isinstance(command, str):
            return "Please enter a valid command."

        command = command.strip()

        if not command:
            return "Please enter a command."

        task = self.brain.process(
            command,
            context=context,
        )

        if not isinstance(task, dict):
            return "I couldn't safely interpret that request."

        intent = task.get("intent", "unknown")

        if intent == "conversational_response":
            return self._respond_conversationally(
                task,
                context,
            )

        if intent == "unknown":
            return (
                "I don't understand that request yet, or I don't currently "
                "have a capability to perform it."
            )

        # Protected actions retain their dedicated safety workflows.
        if intent in self.PROTECTED_INTENTS:
            handler = self.protected_action_handlers.get(intent)

            if handler is None:
                return (
                    "That action must be handled through its "
                    "dedicated safety workflow."
                )

            return handler(task)

        # Ordinary objectives require the complete planning pipeline.
        if not self._ordinary_dependencies_available():
            return (
                "The objective execution pipeline is not fully "
                "configured yet."
            )

        if intent == "multi_action":
            task = self._resolve_multi_action(task)

            if isinstance(task, str):
                return task
        else:
            task = self.context_resolver.resolve(task)

        return self._plan_decide_and_execute(
            task,
            original_request=command,
        )

    def _ordinary_dependencies_available(self) -> bool:
        """Check whether ordinary objective processing is configured."""

        return all(
            dependency is not None
            for dependency in (
                self.context_resolver,
                self.planner,
                self.decision_engine,
                self.execution_engine,
                self.formatter,
                self.session,
            )
        )

    def _respond_conversationally(
        self,
        task: dict,
        context=None,
    ) -> str:
        """Handle conversational requests separately from execution."""

        if self.conversational_responder is None:
            return (
                "My conversational response service "
                "is currently unavailable."
            )

        entities = task.get("entities", {})

        question = (
            entities.get("question")
            if isinstance(entities, dict)
            else None
        )

        if not isinstance(question, str) or not question.strip():
            return (
                "I couldn't identify the question "
                "you want me to answer."
            )

        return self.conversational_responder.respond(
            question,
            context=context,
        )

    def _resolve_multi_action(self, task: dict) -> dict | str:
        """Validate and resolve every task in a multi-action request."""

        tasks = task.get("tasks")

        if (
            not isinstance(tasks, list)
            or len(tasks) < 2
            or not all(
                isinstance(item, dict)
                and isinstance(item.get("intent"), str)
                and isinstance(item.get("entities"), dict)
                for item in tasks
            )
        ):
            return (
                "I couldn't safely interpret all "
                "the requested actions."
            )

        # Protected actions must never enter a compound objective.
        if any(
            item["intent"] in self.PROTECTED_INTENTS
            for item in tasks
        ):
            return (
                "I can't combine WhatsApp messaging or process-closing "
                "actions with other actions yet. Please issue that action "
                "separately."
            )

        resolved_tasks = [
            self.context_resolver.resolve(item)
            for item in tasks
        ]

        return {
            "intent": "multi_action",
            "tasks": resolved_tasks,
            "text": task.get("text", ""),
        }

    def _plan_decide_and_execute(
        self,
        task: dict,
        original_request: str | None = None,
    ) -> str:
        """
        Create a plan, evaluate it, and delegate its lifecycle.

        When ObjectiveService is configured, it owns persistence,
        approval handling, execution progress, and completion tracking.

        Without ObjectiveService, the legacy execution path remains
        available for backwards compatibility.
        """

        plan = self.planner.create_plan(task)

        decision = self.decision_engine.evaluate(
            plan,
            self.session,
        )

        # Durable objective lifecycle.
        if self.objective_service is not None:
            return self.objective_service.start(
                original_request=(
                    original_request
                    or task.get("text")
                    or task.get("intent", "User objective")
                ),
                task=task,
                plan=plan,
                decision=decision,
            )

        # Backwards-compatible execution path.
        if not decision.proceed:
            if decision.requires_confirmation:
                return self.conversation.ask_confirmation(
                    plan=plan,
                    question=decision.question,
                )

            return decision.question

        results = self.execution_engine.execute(plan)

        return self.formatter.format(results)
