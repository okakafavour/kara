
from rich.console import Console

from app.execution.models.action_result import ActionResult
from app.execution.models.result import ExecutionResult

console = Console()


class ExecutionEngine:
    """
    Executes approved plans while respecting dependencies
    and recording explicit execution outcomes.
    """

    VALID_VERIFICATION_STATUSES = {
        "verified",
        "unverified",
        "not_required",
        "failed",
        "not_attempted",
    }

    def __init__(self, skill_manager, context, session):
        self.skill_manager = skill_manager
        self.context = context
        self.session = session


    def execute(
        self,
        plan,
        progress_callback=None,
        approved_step_index=None,
        approval_context=None,
    ):
        """
        Execute a plan or safely resume an approved step.

        During resumption:
        - Completed steps are never executed again.
        - The approved step uses skill.execute_approved().
        - Later pending steps use skill.execute().
        - Interrupted and other non-pending steps are never retried.
        """
        self._validate_plan(plan)

        self._validate_resume(
            plan,
            approved_step_index,
            approval_context,
        )

        results = []

        for index, step in enumerate(plan.steps):
            plan.current_step = index

            # Never replay completed or previously attempted steps.
            if step.status != "pending" and index != approved_step_index:
                continue

            is_approved_resume = index == approved_step_index

            self._notify_progress(
                progress_callback,
                "step_started",
                step,
            )

            dependencies = step.metadata.get("depends_on", [])

            failed_dependencies = [
                dep
                for dep in dependencies
                if plan.steps[dep].status != "completed"
            ]

            if failed_dependencies:
                step.status = "skipped"

                execution_result = ExecutionResult(
                    step=step,
                    success=False,
                    status="skipped",
                    message=(
                        "Skipped because prerequisite step(s) "
                        f"{failed_dependencies} did not complete."
                    ),
                )

            else:
                console.log(
                    f"[cyan]Executing:[/cyan] {step.intent}"
                )

                skill = self.skill_manager.find_skill(step.intent)

                if skill is None:
                    execution_result = self._record_failure(
                        [],
                        step,
                        f"No skill found for '{step.intent}'.",
                        append=False,
                    )

                else:
                    task = {
                        "intent": step.intent,
                        "entities": step.entities,
                        "metadata": step.metadata,
                    }

                    try:
                        if is_approved_resume:
                            resume_method = getattr(
                                skill,
                                "execute_approved",
                                None,
                            )

                            if not callable(resume_method):
                                raise NotImplementedError(
                                    "Skill does not support approved "
                                    "execution resumption."
                                )

                            outcome = resume_method(
                                task,
                                approval_context,
                            )

                        else:
                            outcome = skill.execute(task)

                        execution_result = self._process_outcome(
                            plan=plan,
                            step=step,
                            outcome=outcome,
                        )

                    except Exception as error:
                        execution_result = self._record_failure(
                            [],
                            step,
                            str(error),
                            append=False,
                        )

            results.append(execution_result)

            event = {
                "succeeded": "step_completed",
                "failed": "step_failed",
                "skipped": "step_skipped",
                "awaiting_approval": "step_awaiting_approval",
            }.get(
                execution_result.status,
                "step_finished",
            )

            self._notify_progress(
                progress_callback,
                event,
                step,
                execution_result,
            )

            if execution_result.status == "awaiting_approval":
                break

        plan.current_step = len(plan.steps)

        plan.completed = (
            bool(plan.steps)
            and all(
                step.status == "completed"
                for step in plan.steps
            )
        )

        return results

    @staticmethod
    def _validate_resume(
        plan,
        approved_step_index,
        approval_context,
    ):
        """
        Validate restored execution state before running any skill.
        """
        if approved_step_index is None:
            if approval_context is not None:
                raise ValueError(
                    "Approval context requires an approved step index."
                )

            if any(
                step.status == "awaiting_approval"
                for step in plan.steps
            ):
                raise ValueError(
                    "Plan contains a pending approval. "
                    "Use approved execution resumption."
                )

        else:
            if (
                not isinstance(approved_step_index, int)
                or isinstance(approved_step_index, bool)
                or approved_step_index < 0
                or approved_step_index >= len(plan.steps)
            ):
                raise ValueError("Invalid approved step index.")

            if not isinstance(approval_context, dict):
                raise ValueError(
                    "Approval context must be a dictionary."
                )

            approved_step = plan.steps[approved_step_index]

            if approved_step.status != "awaiting_approval":
                raise ValueError(
                    "The selected step is not awaiting approval."
                )

        for index, step in enumerate(plan.steps):
            if step.status == "awaiting_approval":
                if index != approved_step_index:
                    raise ValueError(
                        "Plan contains another unresolved approval."
                    )

            elif step.status not in {
                "pending",
                "completed",
                "failed",
                "skipped",
                "interrupted",
                "cancelled",
            }:
                raise ValueError(
                    f"Invalid restored status for step {index}: "
                    f"{step.status}"
                )


    @staticmethod
    def _notify_progress(callback, event, step, result=None):
        if callback is not None:
            callback(event, step, result)

    def _process_outcome(self, plan, step, outcome):

        # Skills must return structured ActionResult objects.
        if not isinstance(outcome, ActionResult):
            return self._record_failure(
                [],
                step,
                (
                    "Skill returned an invalid result type: "
                    f"{type(outcome).__name__}. "
                    "Expected ActionResult."
                ),
                append=False,
            )

        verification = outcome.verification_status

        if verification not in self.VALID_VERIFICATION_STATUSES:
            return self._record_failure(
                [],
                step,
                f"Invalid verification status: {verification}",
                append=False,
            )

        execution_status = outcome.execution_status

        # Preserve existing approval workflows.
        if (
            execution_status == "awaiting_approval"
            or outcome.payload.get("status") == "awaiting_approval"
            or outcome.payload.get("requires_approval") is True
        ):
            step.status = "awaiting_approval"

            return ExecutionResult(
                step=step,
                success=False,
                status="awaiting_approval",
                verification_status="not_attempted",
                message=outcome,
            )

        if execution_status not in (None, "succeeded", "failed"):
            return self._record_failure(
                [],
                step,
                f"Invalid execution status: {execution_status}",
                append=False,
            )

        if not outcome.success or execution_status == "failed":
            return self._record_failure(
                [],
                step,
                outcome,
                append=False,
                verification_status=verification,
            )

        verification_required = (
            step.metadata.get("verification_required", False)
        )

        if verification == "failed":
            return self._record_failure(
                [],
                step,
                outcome,
                append=False,
                verification_status="failed",
            )

        if (
            verification_required
            and verification != "verified"
        ):
            return self._record_failure(
                [],
                step,
                "Required verification was not completed.",
                append=False,
                verification_status=verification,
            )

        self.update_session(step)
        step.status = "completed"

        return ExecutionResult(
            step=step,
            success=True,
            status="succeeded",
            verification_status=verification,
            message=outcome,
        )

    @staticmethod
    def _record_failure(
        results,
        step,
        message,
        append=True,
        verification_status="not_attempted",
    ):
        step.status = "failed"

        result = ExecutionResult(
            step=step,
            success=False,
            status="failed",
            verification_status=verification_status,
            message=message,
        )

        if append:
            results.append(result)

        return result

    @staticmethod
    def _validate_plan(plan):
        if not isinstance(plan.steps, list):
            raise ValueError("Plan steps must be a list.")

        for index, step in enumerate(plan.steps):

            if not isinstance(step.metadata, dict):
                raise ValueError(
                    f"Invalid metadata for step {index}."
                )

            if not isinstance(step.entities, dict):
                raise ValueError(
                    f"Invalid entities for step {index}."
                )

            dependencies = step.metadata.get("depends_on", [])

            if not isinstance(dependencies, list):
                raise ValueError(
                    f"Invalid dependencies for step {index}."
                )

            valid_dependencies = [
                dep
                for dep in dependencies
                if isinstance(dep, int)
                and not isinstance(dep, bool)
            ]

            if len(dependencies) != len(set(valid_dependencies)):
                raise ValueError(
                    f"Duplicate dependencies for step {index}."
                )

            for dep in dependencies:
                if (
                    not isinstance(dep, int)
                    or isinstance(dep, bool)
                    or dep < 0
                    or dep >= index
                ):
                    raise ValueError(
                        f"Invalid dependency reference for step {index}."
                    )

    def update_session(self, step):
        if step.intent == "open_application":
            self.session.application_started(
                step.entities["application"]
            )

        elif step.intent == "browser_open":
            url = step.entities["url"]

            self.session.browser_tab(
                browser="firefox",
                title=url,
                url=url,
            )

        elif step.intent == "start_workspace":
            self.session.workspace_started(
                step.entities["workspace"]
            )
