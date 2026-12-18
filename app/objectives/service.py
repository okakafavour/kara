
from app.planner.models.plan import ExecutionPlan
from app.planner.models.step import Step
from app.execution.models.action_result import ActionResult


class ObjectiveService:
    """Coordinates durable objective lifecycle around Kara's existing engines."""

    def __init__(
        self,
        *,
        repository,
        execution_engine,
        conversation,
        formatter,
    ):
        self.repository = repository
        self.execution_engine = execution_engine
        self.conversation = conversation
        self.formatter = formatter

    def recover(self):
        """
        Restore durable objective state after application restart.

        Recovery never executes an action. It only reconciles interrupted
        objectives and restores one unambiguous pending approval prompt.
        """

        interrupted = self.repository.recover_interrupted_objectives()
        pending_approvals = self.repository.list_pending_approvals()

        report = {
            "interrupted": interrupted,
            "restored_approval": None,
            "warnings": [],
        }

        if not pending_approvals:
            return report

        # ConversationManager can hold only one pending action.
        if len(pending_approvals) != 1:
            report["warnings"].append(
                "Multiple pending approvals exist. "
                "No approval prompt was restored."
            )
            return report

        approval = pending_approvals[0]

        objective = self.repository.get_objective(
            approval["objective_id"]
        )

        if objective is None:
            report["warnings"].append(
                "Pending approval references a missing objective."
            )
            return report

        if objective.status != "awaiting_approval":
            report["warnings"].append(
                "Pending approval belongs to an objective "
                "that is not awaiting approval."
            )
            return report

        persisted_steps = self.repository.get_steps(objective.id)

        try:
            plan = self._restore_plan(
                approval["plan_snapshot"],
                persisted_steps=persisted_steps,
            )
        except (TypeError, ValueError, KeyError) as error:
            report["warnings"].append(
                f"Stored approval plan is invalid: {error}"
            )
            return report

        approval_type = "plan"

        if approval.get("step_id") is not None:
            approval_type = "execution"

            awaiting_step = next(
                (
                    step
                    for step in persisted_steps
                    if step.id == approval["step_id"]
                ),
                None,
            )

            if (
                awaiting_step is None
                or awaiting_step.status != "awaiting_approval"
            ):
                report["warnings"].append(
                    "Execution approval does not match an "
                    "awaiting-approval step."
                )
                return report

        # Do not overwrite another conversation's pending action.
        waiting = getattr(self.conversation, "waiting", None)

        if callable(waiting) and waiting():
            report["warnings"].append(
                "Conversation already has a pending action."
            )
            return report

        self.conversation.ask_confirmation(
            plan=plan,
            question=approval["question"],
            metadata={
                "objective_id": objective.id,
                "approval_id": approval["id"],
                "approval_type": approval_type,
            },
        )

        report["restored_approval"] = {
            "objective_id": objective.id,
            "approval_id": approval["id"],
            "approval_type": approval_type,
        }

        return report

    def start(self, *, original_request, task, plan, decision):
        """Create, persist, decide and execute a new objective."""

        objective = self.repository.create_objective(
            original_request=original_request,
            goal=plan.goal,
            metadata={"intent": task.get("intent")},
        )

        objective_id = objective.id

        self.repository.transition_objective(
            objective_id,
            "understood",
        )

        snapshot = self._serialize_plan(plan)

        # Persist steps before transitioning the objective to planned.
        self.repository.add_steps(
            objective_id,
            snapshot["steps"],
        )

        self.repository.transition_objective(
            objective_id,
            "planned",
            details={"plan": snapshot},
        )

        if not decision.proceed:
            if not decision.requires_confirmation:
                self.repository.transition_objective(
                    objective_id,
                    "failed",
                    details={"reason": decision.question},
                    error=decision.question,
                )
                return decision.question

            approval = self.repository.create_approval_and_transition(
                objective_id=objective_id,
                question=decision.question,
                plan_snapshot=snapshot,
                expected_objective_status="planned",
            )

            return self.conversation.ask_confirmation(
                plan=plan,
                question=decision.question,
                metadata={
                    "objective_id": objective_id,
                    "approval_id": approval["id"],
                    "approval_type": "plan",
                },
            )

        return self._execute(
            objective_id=objective_id,
            plan=plan,
        )

    def resume_approved(self, *, objective_id, approval_id):
        """Resume either a plan-level or execution-level approval."""

        approval = self.repository.get_approval(approval_id)

        if approval is None:
            return "That approval request could not be found."

        if approval["objective_id"] != objective_id:
            return "That approval does not belong to this objective."

        if approval["status"] != "pending":
            return "That approval has already been resolved."

        objective = self.repository.get_objective(objective_id)

        if objective is None:
            return "That objective could not be found."

        if objective.status != "awaiting_approval":
            return "That objective is not awaiting approval."

        persisted_steps = self.repository.get_steps(objective_id)

        try:
            plan = self._restore_plan(
                approval["plan_snapshot"],
                persisted_steps=persisted_steps,
            )
        except (TypeError, ValueError, KeyError) as error:
            return f"That approval plan could not be restored: {error}"

        approved_step_index = None
        approval_context = None

        step_id = approval.get("step_id")

        if step_id is not None:
            matching_steps = [
                (index, step)
                for index, step in enumerate(persisted_steps)
                if step.id == step_id
            ]

            if len(matching_steps) != 1:
                return "The approved execution step could not be found."

            approved_step_index, persisted_step = matching_steps[0]

            if persisted_step.status != "awaiting_approval":
                return "That execution step is no longer awaiting approval."

            saved_result = persisted_step.result

            if not isinstance(saved_result, dict):
                return "The saved execution approval context is invalid."

            saved_message = saved_result.get("message")

            if not isinstance(saved_message, dict):
                return "The saved execution approval context is missing."

            approval_context = saved_message.get("payload")

            if not isinstance(approval_context, dict):
                return "The saved execution approval context is invalid."

        # Resolve the approval before resuming execution.
        self.repository.resolve_approval_and_transition(
            approval_id,
            "approved",
        )

        return self._execute(
            objective_id=objective_id,
            plan=plan,
            approved_step_index=approved_step_index,
            approval_context=approval_context,
        )

    def reject(self, *, objective_id, approval_id):
        """Reject a pending plan-level or execution-level approval."""

        approval = self.repository.get_approval(approval_id)

        if approval is None:
            return "That approval request could not be found."

        if approval["objective_id"] != objective_id:
            return "That approval does not belong to this objective."

        if approval["status"] != "pending":
            return "That approval has already been resolved."

        objective = self.repository.get_objective(objective_id)

        if objective is None:
            return "That objective could not be found."

        if objective.status != "awaiting_approval":
            return "That objective is not awaiting approval."

        self.repository.resolve_approval_and_transition(
            approval_id,
            "rejected",
        )

        return "Okay, I've cancelled that objective."

    def _execute(
        self,
        objective_id,
        plan,
        approved_step_index=None,
        approval_context=None,
    ):
        """Execute a plan while durably persisting its progress."""

        persisted_steps = self.repository.get_steps(objective_id)

        if len(persisted_steps) != len(plan.steps):
            raise ValueError(
                "Persisted objective steps do not match the execution plan."
            )

        # Validate the persisted step identities before changing objective state.
        for plan_step, persisted_step in zip(plan.steps, persisted_steps):
            if (
                plan_step.intent != persisted_step.intent
                or plan_step.entities != persisted_step.entities
                or plan_step.metadata != persisted_step.metadata
            ):
                raise ValueError(
                    "Execution plan does not match persisted objective steps."
                )

        self.repository.transition_objective(
            objective_id,
            "running",
        )

        def on_progress(event, step, result=None):
            # Find the exact plan step reported by the execution engine.
            # Do not rely on plan.current_step during resumed execution.
            index = next(
                (
                    i
                    for i, plan_step in enumerate(plan.steps)
                    if plan_step is step
                ),
                None,
            )

            if index is None:
                raise ValueError(
                    "Execution reported a step that does not belong "
                    "to the current plan."
                )

            if not 0 <= index < len(persisted_steps):
                raise IndexError(
                    f"Execution reported invalid step index: {index}"
                )

            persisted_step = persisted_steps[index]

            self.repository.update_current_step(
                objective_id,
                index,
            )

            if event == "step_started":
                self.repository.update_step_status(
                    persisted_step.id,
                    "running",
                )

            elif event == "step_completed":
                self.repository.update_step_status(
                    persisted_step.id,
                    "completed",
                    verification_status=result.verification_status,
                    result=self._serialize_result(result),
                )

            elif event == "step_failed":
                self.repository.update_step_status(
                    persisted_step.id,
                    "failed",
                    verification_status=result.verification_status,
                    result=self._serialize_result(result),
                    error=str(result.message),
                )

            elif event == "step_skipped":
                self.repository.update_step_status(
                    persisted_step.id,
                    "skipped",
                    result=self._serialize_result(result),
                )

            elif event == "step_awaiting_approval":
                self.repository.update_step_status(
                    persisted_step.id,
                    "awaiting_approval",
                    result=self._serialize_result(result),
                )

        try:
            execution_kwargs = {
                "progress_callback": on_progress,
            }

            if approved_step_index is not None:
                execution_kwargs.update(
                    {
                        "approved_step_index": approved_step_index,
                        "approval_context": approval_context,
                    }
                )

            results = self.execution_engine.execute(
                plan,
                **execution_kwargs,
            )

        except Exception as error:
            objective = self.repository.get_objective(objective_id)

            if objective is not None and objective.status == "running":
                self.repository.transition_objective(
                    objective_id,
                    "interrupted",
                    details={"error": str(error)},
                    error=str(error),
                )

            raise

        # Pause execution if a step requires additional user approval.
        if any(
            result.status == "awaiting_approval"
            for result in results
        ):
            return self._handle_execution_approval(
                objective_id,
                plan,
                results,
            )

        # Never mark an objective completed when an execution failed.
        if any(
            not result.success or result.status == "failed"
            for result in results
        ):
            self.repository.transition_objective(
                objective_id,
                "failed",
                details={
                    "reason": "One or more execution steps failed."
                },
            )

            return self.formatter.format(results)

        # The execution engine has returned without a failure or approval.
        self.repository.transition_objective(
            objective_id,
            "verifying",
        )

        self.repository.transition_objective(
            objective_id,
            "completed",
        )

        return self.formatter.format(results)

    def _handle_execution_approval(
        self,
        objective_id,
        plan,
        results,
    ):
        """Persist an execution-level approval without replaying the plan."""

        approval_result = next(
            (
                result
                for result in results
                if result.status == "awaiting_approval"
            ),
            None,
        )

        message = "This action requires approval."

        if approval_result is not None:
            approval_message = approval_result.message

            if isinstance(approval_message, ActionResult):
                payload = approval_message.payload

                if isinstance(payload, dict):
                    message = (
                        payload.get("question")
                        or payload.get("message")
                        or message
                    )
            else:
                message = str(approval_message)

        snapshot = self._serialize_plan(plan)
        persisted_steps = self.repository.get_steps(objective_id)

        awaiting_step = next(
            (
                step
                for step in persisted_steps
                if step.status == "awaiting_approval"
            ),
            None,
        )

        step_id = awaiting_step.id if awaiting_step else None

        approval = self.repository.create_approval_and_transition(
            objective_id=objective_id,
            question=message,
            plan_snapshot=snapshot,
            step_id=step_id,
            expected_objective_status="running",
        )

        return self.conversation.ask_confirmation(
            plan=plan,
            question=message,
            metadata={
                "objective_id": objective_id,
                "approval_id": approval["id"],
                "approval_type": "execution",
            },
        )

    @staticmethod
    def _serialize_plan(plan):
        """Convert an execution plan into JSON-compatible data."""

        return {
            "goal": plan.goal,
            "steps": [
                {
                    "intent": step.intent,
                    "entities": step.entities,
                    "metadata": step.metadata,
                    "status": "pending",
                }
                for step in plan.steps
            ],
        }

    @staticmethod
    def _restore_plan(snapshot, persisted_steps=None):
        """Restore a plan while preserving durable execution progress."""

        if not isinstance(snapshot, dict):
            raise ValueError("Invalid stored plan.")

        steps = snapshot.get("steps")

        if not isinstance(steps, list) or not steps:
            raise ValueError("Stored plan has no valid steps.")

        if (
            persisted_steps is not None
            and len(steps) != len(persisted_steps)
        ):
            raise ValueError(
                "Approval plan does not match persisted objective steps."
            )

        restored = []

        for index, item in enumerate(steps):
            if not isinstance(item, dict):
                raise ValueError("Invalid stored plan step.")

            intent = item.get("intent")
            entities = item.get("entities", {})
            metadata = item.get("metadata", {})

            if (
                not isinstance(intent, str)
                or not intent.strip()
                or not isinstance(entities, dict)
                or not isinstance(metadata, dict)
            ):
                raise ValueError("Invalid stored plan step data.")

            status = "pending"

            if persisted_steps is not None:
                persisted = persisted_steps[index]

                if (
                    intent != persisted.intent
                    or entities != persisted.entities
                    or metadata != persisted.metadata
                ):
                    raise ValueError(
                        "Approval plan does not match persisted step data."
                    )

                status = persisted.status

            restored.append(
                Step(
                    intent=intent,
                    entities=entities,
                    metadata=metadata,
                    status=status,
                )
            )

        return ExecutionPlan(
            goal=str(snapshot.get("goal", "")),
            steps=restored,
        )

    @staticmethod
    def _serialize_result(result):
        """Convert an execution result into JSON-compatible data."""

        message = result.message

        if isinstance(message, ActionResult):
            message = {
                "action": message.action,
                "success": message.success,
                "payload": message.payload,
                "error": message.error,
                "execution_status": message.execution_status,
                "verification_status": message.verification_status,
            }
        else:
            message = str(message)

        return {
            "success": result.success,
            "status": result.status,
            "verification_status": result.verification_status,
            "message": message,
        }
