from rich.console import Console

from app.monitoring.alert_manager import AlertManager
from app.monitoring.alert_dispatcher import AlertDispatcher
from app.monitoring.health_evaluator import HealthEvaluator
from app.monitoring.system_monitor import SystemMonitor

from app.notifications.desktop_notifier import DesktopNotifier
from app.notifications.notification_service import NotificationService
from app.config.notification_preferences import NotificationPreferences

from app.speech.voice_alerter import VoiceAlerter
from app.skills.system.system_info import SystemInfo

from app.brain.brain import Brain
from app.context.context import ContextManager
from app.context.resolver import ContextResolver
from app.conversation.manager import ConversationManager
from app.decision.engine import DecisionEngine
from app.execution.engine import ExecutionEngine
from app.execution.models.result import ExecutionResult
from app.execution.models.action_result import ActionResult
from app.planner.planner import Planner
from app.projects.context import ProjectContext
from app.projects.manager import ProjectManager
from app.response.formatter import ResponseFormatter
from app.session.manager import SessionManager
from app.skills.manager import SkillManager

from app.system_care.approval_manager import ActionApprovalManager
from app.system_care.process_resolver import ProcessResolver
from app.system_care.process_validator import ProcessValidator
from app.system_care.window_resolver import WindowResolver
from app.system_care.window_close_executor import WindowCloseExecutor
from app.system_care.action_verifier import ActionVerifier
from app.system_care.system_care_executor import SystemCareExecutor
from app.speech.audio_recorder import AudioRecorder
from app.speech.speech_recognizer import SpeechRecognizer
from app.speech.naija_speech_recognizer import NaijaSpeechRecognizer
from app.speech.speech_recognition_service import SpeechRecognitionService


console = Console()


class KaraAssistant:
    """
    Kara's main entry point.

    Coordinates reasoning, capabilities, planning,
    decisions, execution, conversation state, system care,
    and intelligent desktop notifications.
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
        # User-Approved System Care
        # -----------------------------

        self.action_approval_manager = ActionApprovalManager()

        self.process_resolver = ProcessResolver()

        # Share these instances between the executor
        # and verifier.
        self.process_validator = ProcessValidator()
        self.window_resolver = WindowResolver()

        self.action_verifier = ActionVerifier(
            process_validator=self.process_validator,
            window_resolver=self.window_resolver,
        )

        self.system_care_executor = SystemCareExecutor(
            approval_manager=self.action_approval_manager,
            process_validator=self.process_validator,
            window_resolver=self.window_resolver,
            window_close_executor=WindowCloseExecutor(),
            action_verifier=self.action_verifier,
        )

        # -----------------------------
        # Notification Preferences
        # -----------------------------

        # One shared preferences instance controls
        # both system alerts and desktop notifications.
        self.notification_preferences = NotificationPreferences()

        # -----------------------------
        # Voice Alert System
        # -----------------------------

        self.voice_alerter = VoiceAlerter()
        self.audio_recorder = AudioRecorder()

        self.speech_recognizer = SpeechRecognitionService(
            naija_recognizer=NaijaSpeechRecognizer(
                sample_rate=self.audio_recorder.sample_rate
            ),
            fallback_recognizer=SpeechRecognizer(),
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
                voice_alerter=self.voice_alerter,
                preferences=self.notification_preferences,
            ),
        )

        # -----------------------------
        # Desktop Notification Intelligence
        # -----------------------------

        self.notification_service = NotificationService(
            on_announcement=self.voice_alerter.announce_text,
            on_priority_announcement=self._handle_notification_announcement,
            preferences=self.notification_preferences,
        )

    # =================================================
    # Priority-Aware Notification Delivery
    # =================================================

    def _handle_notification_announcement(
        self,
        message: str,
        priority: str,
    ) -> None:
        """Deliver notifications according to user preferences."""

        if not self.notification_preferences.should_announce_notification(
            priority
        ):
            return

        self.voice_alerter.announce_text(message)

    # =================================================
    # Process Command
    # =================================================

    def process(self, command: str):
        """
        Record the conversation and delegate command processing.
        """

        command = command.strip()

        if not command:
            return "Please enter a command."

        context = getattr(self, "context", None)

        if context is not None:
            context.add_message(command, role="user")

        response = self._process_command(command)

        if context is not None and isinstance(response, str) and response.strip():
            context.add_message(response, role="assistant")

        return response

    def _process_command(self, command: str):
        """
        Handle the existing command-processing pipeline.
        """

        command = command.strip()

        if not command:
            return "Please enter a command."

        # =============================================
        # WhatsApp: Collect Missing Details
        # =============================================

        pending = self.conversation.pending()

        if (
            pending is not None
            and pending.action
            == ConversationManager.WHATSAPP_MESSAGE_DETAILS
        ):

            if self.conversation.resolve_reply(command) == "no":
                return self.conversation.reject()

            return self._handle_whatsapp_details(command)

        # =============================================
        # Conversation Reply
        # =============================================

        if self.conversation.is_reply(command):

            reply = self.conversation.resolve_reply(command)

            if reply == "yes":

                pending = self.conversation.pending()

                if pending is None:
                    return "There is nothing to continue."

                # -------------------------------------
                # System-care approval
                # -------------------------------------

                if (
                    pending.action
                    == ConversationManager.SYSTEM_CARE_APPROVAL
                ):
                    return self._handle_system_care_approval()

                # -------------------------------------
                # WhatsApp message approval
                # -------------------------------------

                if (
                    pending.action
                    == ConversationManager.WHATSAPP_MESSAGE_APPROVAL
                ):
                    return self._handle_whatsapp_approval()

                # -------------------------------------
                # Ordinary execution-plan confirmation
                # -------------------------------------

                plan = self.conversation.confirm()

                if plan is None:
                    return "There is nothing to continue."

                results = self.execution_engine.execute(plan)

                return self.formatter.format(results)

            if reply == "no":

                pending = self.conversation.pending()

                if (
                    pending is not None
                    and pending.action
                    == ConversationManager.SYSTEM_CARE_APPROVAL
                ):
                    return self._reject_system_care_proposal()

                return self.conversation.reject()

        # =============================================
        # Brain: Parse and Understand
        # =============================================

        
        task = self.brain.process(
            command,
            context=getattr(self, "context", None),
        )

        if task["intent"] == "unknown":
            return (
                "I don't understand that request yet, or I don't currently "
                "have a capability to perform it."
            )

        if task["intent"] == "send_whatsapp_message":
            return self._handle_whatsapp_message(task)

        if task["intent"] == "close_process":
            return self._handle_close_process(task)

        if task["intent"] == "multi_action":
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
                return "I couldn't safely interpret all the requested actions."

            protected_intents = {
                "send_whatsapp_message",
                "close_process",
            }

            if any(
                item["intent"] in protected_intents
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

            task = {
                "intent": "multi_action",
                "tasks": resolved_tasks,
                "text": command,
            }

        else:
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
    # Collect Missing WhatsApp Details
    # =================================================

    def _handle_whatsapp_details(self, answer: str) -> str:

        pending = self.conversation.confirm_pending()

        if (
            pending is None
            or pending.action
            != ConversationManager.WHATSAPP_MESSAGE_DETAILS
        ):
            return "There is no pending WhatsApp request."

        metadata = pending.metadata or {}

        entities = dict(metadata.get("entities", {}))
        original_command = metadata.get("original_command", "")

        recipient = entities.get("recipient")
        instruction = entities.get("message_instruction")

        if not recipient:
            recipient = answer.strip()
            entities["recipient"] = recipient

        elif not instruction:
            instruction = answer.strip()
            entities["message_instruction"] = instruction
            entities["message_mode"] = "explicit"

        else:
            return "The WhatsApp request is already complete."

        entities["missing_fields"] = [
            field
            for field, value in (
                ("recipient", recipient),
                ("message_instruction", instruction),
            )
            if not value
        ]

        task = {
            "intent": "send_whatsapp_message",
            "text": original_command,
            "entities": entities,
        }

        return self._handle_whatsapp_message(task)

    # =================================================
    # Prepare WhatsApp Message
    # =================================================

    def _handle_whatsapp_message(self, task: dict) -> str:

        result = self.skill_manager.execute(task)

        if not isinstance(result, ActionResult):
            return "I couldn't process that WhatsApp request."

        if not result.success:

            error = result.error
            requested_recipient = (
                task.get("entities", {}).get("recipient")
            )

            if error == "missing_recipient":
                return self.conversation.ask_whatsapp_details(
                    entities=task.get("entities", {}),
                    original_command=task.get("text", ""),
                    question="Who should I send the WhatsApp message to?",
                )

            if error == "missing_message_instruction":
                return self.conversation.ask_whatsapp_details(
                    entities=task.get("entities", {}),
                    original_command=task.get("text", ""),
                    question="What would you like the message to say?",
                )

            if error == "recipient_not_found":
                return (
                    f"I couldn't find {requested_recipient} "
                    "in your WhatsApp contacts."
                )

            if error == "ambiguous_recipient":
                candidates = result.payload.get("candidates", [])
                names = ", ".join(candidates)

                return (
                    f"I found multiple matching contacts: {names}. "
                    "Which one do you mean?"
                )

            if error == "message_generation_failed":
                return "I couldn't prepare the message. Please try again."

            if error == "contact_resolution_failed":
                return (
                    "I couldn't access or resolve that WhatsApp contact. "
                    "Please check your WhatsApp connection."
                )

            return (
                "I couldn't prepare the WhatsApp message. "
                "No message was sent."
            )

        recipient = result.payload.get("recipient")
        message = result.payload.get("message")

        if (
            not isinstance(recipient, str)
            or not recipient.strip()
            or not isinstance(message, str)
            or not message.strip()
        ):
            return (
                "The WhatsApp message details are incomplete. "
                "No message was sent."
            )

        question = (
            f"I found {recipient}.\n\n"
            f"Message:\n{message}\n\n"
            "Would you like me to send this WhatsApp message?"
        )

        return self.conversation.ask_whatsapp_confirmation(
            recipient=recipient,
            message=message,
            question=question,
        )

    # =================================================
    # Approve WhatsApp Message
    # =================================================

    def _handle_whatsapp_approval(self) -> str:

        # Consume approval first. This makes it one-use.
        pending = self.conversation.confirm_pending()

        if pending is None:
            return "There is no pending WhatsApp message."

        if (
            pending.action
            != ConversationManager.WHATSAPP_MESSAGE_APPROVAL
        ):
            return "The WhatsApp approval is invalid. No message was sent."

        metadata = pending.metadata or {}

        recipient = metadata.get("recipient")
        message = metadata.get("message")

        if (
            not isinstance(recipient, str)
            or not recipient.strip()
            or not isinstance(message, str)
            or not message.strip()
        ):
            return (
                "The WhatsApp approval information is incomplete. "
                "No message was sent."
            )

        # Retrieve the existing WhatsApp skill.
        skill = self.skill_manager.find_skill(
            "send_whatsapp_message"
        )

        if skill is None:
            return (
                "I couldn't access the WhatsApp sender. "
                "No message was sent."
            )

        result = skill.send_approved_message(
            recipient=recipient,
            message=message,
        )

        if not isinstance(result, ActionResult):
            return (
                "I couldn't verify the WhatsApp sending result. "
                "Please check your WhatsApp conversation."
            )

        if not result.success:
            error = result.error

            messages = {
                "sender_unavailable": (
                    "The WhatsApp sender is unavailable. "
                    "No message was sent."
                ),
                "recipient_not_found": (
                    f"I couldn't find {recipient} when opening the chat. "
                    "No message was sent."
                ),
                "recipient_verification_failed": (
                    "The active WhatsApp conversation didn't match "
                    f"{recipient}. No message was sent."
                ),
                "message_verification_failed": (
                    "I couldn't verify the message in the composer. "
                    "No message was sent."
                ),
                "send_button_unavailable": (
                    "The WhatsApp Send button wasn't available. "
                    "No message was sent."
                ),
                "send_verification_failed": (
                    "I attempted to send the message, but couldn't "
                    "verify that it appeared in the conversation. "
                    "Please check WhatsApp before trying again."
                ),
            }

            return messages.get(
                error,
                "WhatsApp sending failed. Please check the conversation.",
            )

        return (
            f"The message was sent to {recipient} and appears "
            "in the WhatsApp conversation. I cannot confirm "
            "whether it has been delivered or read."
        )

    # =================================================
    # Create System-Care Proposal
    # =================================================

    def _handle_close_process(self, task: dict) -> str:

        application = task.get("entities", {}).get("application")

        if not application:
            return "Which application would you like me to close?"

        try:
            target = self.process_resolver.resolve(application)

            proposal = self.action_approval_manager.create_proposal(
                action="close_process",
                target=target,
                reason="Requested by the user.",
                risk="medium",
            )

        except ValueError as error:
            return f"I couldn't prepare that action: {error}"

        question = (
            f"I found {target.name} (PID {target.pid}). "
            "Would you like me to send a normal close request? "
            "Please save any unsaved work first."
        )

        return self.conversation.ask_system_care_confirmation(
            proposal_id=proposal.proposal_id,
            question=question,
        )

    # =================================================
    # Approve and Execute System Care
    # =================================================

    def _handle_system_care_approval(self) -> str:

        pending = self.conversation.confirm_pending()

        if pending is None:
            return "There is no pending system-care action."

        proposal_id = (pending.metadata or {}).get("proposal_id")

        if not proposal_id:
            return (
                "The approval information is invalid. "
                "No action was taken."
            )

        approved = self.action_approval_manager.approve(
            proposal_id
        )

        if not approved:
            return (
                "This approval is no longer valid. "
                "It may have expired or already been used. "
                "No action was taken."
            )

        result = self.system_care_executor.execute(
            proposal_id
        )

        execution_result = ExecutionResult(
            step=None,
            success=result.success,
            message=result,
        )

        return self.formatter.format([execution_result])

    # =================================================
    # Reject System Care
    # =================================================

    def _reject_system_care_proposal(self) -> str:

        pending = self.conversation.pending()

        if pending is not None:
            proposal_id = (pending.metadata or {}).get(
                "proposal_id"
            )

            if proposal_id:
                self.action_approval_manager.reject(proposal_id)

        return self.conversation.reject()

    # =================================================
    # Interactive Interface
    # =================================================

    
    def start(self):
        voice_alerter = getattr(self, "voice_alerter", None)
        system_monitor = getattr(self, "system_monitor", None)
        notification_service = getattr(
            self, "notification_service", None
        )
        skill_manager = getattr(self, "skill_manager", None)

        try:
            if voice_alerter is not None:
                voice_alerter.start()

            if system_monitor is not None:
                system_monitor.start()

            if notification_service is not None:
                notification_service.start()

            console.print("\n[bold magenta]Kara is ready![/bold magenta]")
            console.print("[cyan]T[/cyan] - Type a command")
            console.print("[cyan]V[/cyan] - Voice command")
            console.print("[cyan]Q[/cyan] - Quit\n")

            while True:

                try:
                    mode = input("kara [T/V/Q] > ").strip().lower()

                    if mode == "q":
                        console.print("[yellow]Goodbye![/yellow]")
                        break

                    if mode == "t":
                        command = input("Command > ").strip()
                        speak_response = False

                    elif mode == "v":
                        console.print(
                            "\n[bold green]Listening...[/bold green] "
                            "Speak now.\n"
                        )

                        audio = self.audio_recorder.record_until_silence()

                        command = self.speech_recognizer.transcribe(
                            audio
                        )

                        if not command:
                            console.print(
                                "[yellow]I couldn't understand that. "
                                "Please try again.[/yellow]\n"
                            )
                            continue

                        console.print(
                            f"[dim]You said: {command}[/dim]\n"
                        )

                        speak_response = True

                    else:
                        console.print(
                            "[yellow]Choose T, V, or Q.[/yellow]\n"
                        )
                        continue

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

                        if speak_response:
                            if voice_alerter is not None:
                                voice_alerter.announce_text(response)

                except KeyboardInterrupt:
                    console.print("\n[yellow]Kara stopped.[/yellow]")
                    break

                except Exception as error:
                    console.print(
                        f"\n[bold red]An error occurred:[/bold red] "
                        f"{error}\n"
                    )

        finally:
            if system_monitor is not None:
                system_monitor.stop()

            if notification_service is not None:
                notification_service.stop()

            if skill_manager is not None:
                skill_manager.close()

            if voice_alerter is not None:
                voice_alerter.close()
