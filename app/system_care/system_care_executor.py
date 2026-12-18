from app.execution.models.action_result import ActionResult

from app.system_care.approval_manager import ActionApprovalManager
from app.system_care.process_validator import ProcessValidator
from app.system_care.window_resolver import WindowResolver
from app.system_care.window_close_executor import WindowCloseExecutor
from app.system_care.action_verifier import ActionVerifier


class SystemCareExecutor:
    """
    Coordinates approved system-care actions.

    This component:
    - Consumes explicit user approval.
    - Validates the original process identity.
    - Locates windows belonging to that process.
    - Revalidates the process before closing windows.
    - Sends normal desktop close requests.
    - Verifies whether the application's windows close.

    It never force-kills processes.
    """

    def __init__(
        self,
        approval_manager: ActionApprovalManager,
        process_validator: ProcessValidator,
        window_resolver: WindowResolver,
        window_close_executor: WindowCloseExecutor,
        action_verifier: ActionVerifier,
    ):
        self.approval_manager = approval_manager
        self.process_validator = process_validator
        self.window_resolver = window_resolver
        self.window_close_executor = window_close_executor
        self.action_verifier = action_verifier

    def execute(self, proposal_id: str) -> ActionResult:
        """
        Executes one previously approved system-care proposal.

        Approval is consumed before external operations begin.
        """

        if not isinstance(proposal_id, str) or not proposal_id.strip():
            return ActionResult(
                action="system_care",
                success=False,
                error="A valid approval proposal ID is required.",
            )

        proposal = self.approval_manager.consume(proposal_id)

        if proposal is None:
            return ActionResult(
                action="system_care",
                success=False,
                error=(
                    "This action has no valid approval. "
                    "It may have expired, been rejected, "
                    "or already been used."
                ),
            )

        if proposal.action != "close_process":
            return ActionResult(
                action="system_care",
                success=False,
                error="Unsupported system-care action.",
            )

        target = proposal.target

        # Validate the original process identity.
        if not self.process_validator.validate(target):
            return ActionResult(
                action="system_care",
                success=False,
                error=(
                    "The target process is no longer available "
                    "or its identity has changed. No close request "
                    "was sent."
                ),
            )

        # Find windows belonging to the exact process.
        try:
            windows = self.window_resolver.find_windows(target)

        except (RuntimeError, OSError, TimeoutError) as exc:
            return ActionResult(
                action="system_care",
                success=False,
                error=f"Unable to inspect application windows: {exc}",
            )

        if not windows:
            return ActionResult(
                action="system_care",
                success=False,
                error=(
                    "No desktop windows were found for the "
                    "approved process. No close request was sent."
                ),
            )

        requested_windows = []
        failed_windows = []

        for window in windows:

            # Revalidate before every close request.
            if not self.process_validator.validate(target):
                failed_windows.append({
                    "window_id": window.window_id,
                    "title": window.title,
                    "reason": (
                        "Process identity changed or disappeared."
                    ),
                })
                break

            # Confirm that the window still belongs to the target PID.
            try:
                current_windows = (
                    self.window_resolver.find_windows(target)
                )

            except (RuntimeError, OSError, TimeoutError) as exc:
                failed_windows.append({
                    "window_id": window.window_id,
                    "title": window.title,
                    "reason": f"Unable to recheck window: {exc}",
                })
                break

            still_exists = any(
                current.window_id == window.window_id
                and current.pid == target.pid
                for current in current_windows
            )

            if not still_exists:
                failed_windows.append({
                    "window_id": window.window_id,
                    "title": window.title,
                    "reason": (
                        "Window no longer belongs to the target process."
                    ),
                })
                continue

            # Send a normal desktop close request.
            try:
                close_requested = self.window_close_executor.close(
                    window.window_id
                )

            except (RuntimeError, OSError, TimeoutError) as exc:
                close_requested = False
                failure_reason = str(exc)

            else:
                failure_reason = "Desktop close request failed."

            if close_requested:
                requested_windows.append({
                    "window_id": window.window_id,
                    "title": window.title,
                })

            else:
                failed_windows.append({
                    "window_id": window.window_id,
                    "title": window.title,
                    "reason": failure_reason,
                })

        # Only verify when at least one close request was sent.
        verification = None

        if requested_windows:
            try:
                verification = self.action_verifier.verify(target)

            except (RuntimeError, OSError, TimeoutError) as exc:
                verification = {
                    "verified": False,
                    "status": "verification_unavailable",
                    "message": (
                        f"Unable to verify application closure: {exc}"
                    ),
                }

        requests_successful = (
            bool(requested_windows)
            and not failed_windows
        )

        verification_successful = (
            verification is not None
            and verification.get("verified", False)
        )

        success = (
            requests_successful
            and verification_successful
        )

        if verification is not None:
            message = verification["message"]

        elif requested_windows:
            message = (
                "Close requests were sent. Application closure "
                "has not yet been verified."
            )

        else:
            message = "No close requests were successfully sent."

        if failed_windows:
            error = (
                "Some application windows could not receive "
                "a close request."
            )

        elif verification is not None and not verification_successful:
            error = verification["message"]

        else:
            error = None

        return ActionResult(
            action="system_care",
            success=success,
            payload={
                "action": proposal.action,
                "process": target.name,
                "pid": target.pid,
                "close_requests_sent": len(requested_windows),
                "failed_requests": len(failed_windows),
                "requested_windows": requested_windows,
                "failed_windows": failed_windows,
                "verification": verification,
                "message": message,
            },
            error=error,

            execution_status=(
                "succeeded" if requests_successful else "failed"
            ),
            verification_status=(
                "verified"
                if verification_successful
                else "failed"
                if verification is not None
                else "unverified"
            ),
        )
