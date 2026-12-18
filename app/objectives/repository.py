import json
import sqlite3

from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4

from app.objectives.models import (
    Objective,
    ObjectiveEvent,
    ObjectiveStep,
)
from app.objectives.state_machine import ObjectiveStateMachine


class ObjectiveRepository:
    """
    Persists objectives, execution steps, approvals and events.

    Uses the existing Kara memory.db file without changing
    the existing Memory implementation.
    """

    OBJECTIVE_STEP_STATES = {
        "pending",
        "running",
        "awaiting_approval",
        "completed",
        "failed",
        "skipped",
        "interrupted",
        "cancelled",
    }

    STEP_TRANSITIONS = {
        "pending": {
            "running",
            "awaiting_approval",
            "skipped",
            "cancelled",
        },
        "running": {
            "awaiting_approval",
            "completed",
            "failed",
            "interrupted",
        },
        "awaiting_approval": {
            "running",
            "cancelled",
            "failed",
        },
        "interrupted": {
            "running",
            "failed",
        },
        "completed": set(),
        "failed": set(),
        "skipped": set(),
        "cancelled": set(),
    }

    VERIFICATION_STATES = {
        "verified",
        "unverified",
        "not_required",
        "failed",
        "not_attempted",
    }

    def __init__(self, db_path=None):
        if db_path is None:
            db_path = (
                Path(__file__).resolve().parents[1]
                / "memory"
                / "memory.db"
            )

        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(
            parents=True,
            exist_ok=True,
        )

        self.connection = sqlite3.connect(
            self.db_path,
            timeout=10,
        )

        self.connection.row_factory = sqlite3.Row

        self.connection.execute("PRAGMA foreign_keys = ON")
        self.connection.execute("PRAGMA busy_timeout = 10000")
        self.connection.execute("PRAGMA journal_mode = WAL")

        self._create_tables()

    @staticmethod
    def _now():
        return datetime.now(timezone.utc).isoformat()

    @staticmethod
    def _json(value):
        return json.dumps(value or {})

    @staticmethod
    def _decode(value):
        return json.loads(value) if value else {}

    def _create_tables(self):
        with self.connection:
            self.connection.executescript("""
                CREATE TABLE IF NOT EXISTS objectives (
                    id TEXT PRIMARY KEY,
                    original_request TEXT NOT NULL,
                    goal TEXT,
                    status TEXT NOT NULL,
                    current_step INTEGER NOT NULL DEFAULT 0,
                    metadata TEXT NOT NULL DEFAULT '{}',
                    error TEXT,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                );

                CREATE INDEX IF NOT EXISTS
                    idx_objectives_status
                ON objectives(status);

                CREATE INDEX IF NOT EXISTS
                    idx_objectives_updated
                ON objectives(updated_at);

                CREATE TABLE IF NOT EXISTS objective_steps (
                    id TEXT PRIMARY KEY,
                    objective_id TEXT NOT NULL,
                    position INTEGER NOT NULL,
                    intent TEXT NOT NULL,
                    entities TEXT NOT NULL DEFAULT '{}',
                    metadata TEXT NOT NULL DEFAULT '{}',
                    status TEXT NOT NULL DEFAULT 'pending',
                    verification_status TEXT NOT NULL
                        DEFAULT 'not_attempted',
                    result TEXT NOT NULL DEFAULT '{}',
                    error TEXT,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL,

                    FOREIGN KEY(objective_id)
                        REFERENCES objectives(id)
                        ON DELETE CASCADE,

                    UNIQUE(objective_id, position)
                );

                CREATE INDEX IF NOT EXISTS
                    idx_objective_steps_status
                ON objective_steps(objective_id, status);

                CREATE TABLE IF NOT EXISTS objective_events (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    objective_id TEXT NOT NULL,
                    step_id TEXT,
                    event_type TEXT NOT NULL,
                    from_status TEXT,
                    to_status TEXT,
                    details TEXT NOT NULL DEFAULT '{}',
                    created_at TEXT NOT NULL,

                    FOREIGN KEY(objective_id)
                        REFERENCES objectives(id)
                        ON DELETE CASCADE,

                    FOREIGN KEY(step_id)
                        REFERENCES objective_steps(id)
                        ON DELETE SET NULL
                );

                CREATE INDEX IF NOT EXISTS
                    idx_objective_events_objective
                ON objective_events(objective_id, id);

                CREATE TABLE IF NOT EXISTS objective_approvals (
                    id TEXT PRIMARY KEY,
                    objective_id TEXT NOT NULL,
                    step_id TEXT,
                    question TEXT NOT NULL,
                    plan_snapshot TEXT NOT NULL,
                    status TEXT NOT NULL DEFAULT 'pending',
                    created_at TEXT NOT NULL,
                    resolved_at TEXT,

                    FOREIGN KEY(objective_id)
                        REFERENCES objectives(id)
                        ON DELETE CASCADE,

                    FOREIGN KEY(step_id)
                        REFERENCES objective_steps(id)
                        ON DELETE SET NULL
                );
            """)

    # --------------------------------------------------
    # Objective creation and retrieval
    # --------------------------------------------------

    def create_objective(
        self,
        original_request: str,
        goal: str | None = None,
        metadata: dict | None = None,
    ) -> Objective:
        if not isinstance(original_request, str) or not original_request.strip():
            raise ValueError("Original request cannot be empty.")

        now = self._now()
        objective_id = str(uuid4())

        with self.connection:
            self.connection.execute(
                """
                INSERT INTO objectives (
                    id,
                    original_request,
                    goal,
                    status,
                    current_step,
                    metadata,
                    created_at,
                    updated_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    objective_id,
                    original_request.strip(),
                    goal,
                    "created",
                    0,
                    self._json(metadata),
                    now,
                    now,
                ),
            )

            self._insert_event(
                objective_id=objective_id,
                event_type="objective_created",
                to_status="created",
                details={
                    "original_request": original_request.strip()
                },
            )

        return self.get_objective(objective_id)

    def get_objective(self, objective_id: str):
        row = self.connection.execute(
            """
            SELECT *
            FROM objectives
            WHERE id = ?
            """,
            (objective_id,),
        ).fetchone()

        if row is None:
            return None

        return Objective(
            id=row["id"],
            original_request=row["original_request"],
            goal=row["goal"],
            status=row["status"],
            current_step=row["current_step"],
            metadata=self._decode(row["metadata"]),
            error=row["error"],
            created_at=row["created_at"],
            updated_at=row["updated_at"],
        )

    def list_objectives(
        self,
        status: str | None = None,
        limit: int = 50,
    ):
        if not isinstance(limit, int) or isinstance(limit, bool) or limit < 1:
            raise ValueError("Limit must be a positive integer.")

        if status is not None and status not in ObjectiveStateMachine.STATES:
            raise ValueError(f"Unknown objective status: {status}")

        if status:
            rows = self.connection.execute(
                """
                SELECT *
                FROM objectives
                WHERE status = ?
                ORDER BY updated_at DESC
                LIMIT ?
                """,
                (status, limit),
            ).fetchall()
        else:
            rows = self.connection.execute(
                """
                SELECT *
                FROM objectives
                ORDER BY updated_at DESC
                LIMIT ?
                """,
                (limit,),
            ).fetchall()

        return [
            self.get_objective(row["id"])
            for row in rows
        ]

    # --------------------------------------------------
    # Objective state transitions
    # --------------------------------------------------

    def transition_objective(
        self,
        objective_id: str,
        target_status: str,
        details: dict | None = None,
        error: str | None = None,
    ):
        now = self._now()

        with self.connection:
            row = self.connection.execute(
                """
                SELECT status
                FROM objectives
                WHERE id = ?
                """,
                (objective_id,),
            ).fetchone()

            if row is None:
                raise ValueError("Objective does not exist.")

            current_status = row["status"]

            ObjectiveStateMachine.validate(
                current_status,
                target_status,
            )

            self.connection.execute(
                """
                UPDATE objectives
                SET status = ?,
                    error = ?,
                    updated_at = ?
                WHERE id = ?
                """,
                (
                    target_status,
                    error,
                    now,
                    objective_id,
                ),
            )

            if current_status != target_status:
                self._insert_event(
                    objective_id=objective_id,
                    event_type="objective_status_changed",
                    from_status=current_status,
                    to_status=target_status,
                    details=details,
                )

        return self.get_objective(objective_id)

    # --------------------------------------------------
    # Plan steps
    # --------------------------------------------------

    def add_steps(self, objective_id: str, steps: list):
        if not isinstance(steps, list) or not steps:
            raise ValueError("At least one objective step is required.")

        objective = self.get_objective(objective_id)

        if objective is None:
            raise ValueError("Objective does not exist.")

        if objective.status not in {"created", "understood"}:
            raise ValueError(
                "Steps can only be added before planning is completed."
            )

        now = self._now()
        created_steps = []

        with self.connection:
            existing = self.connection.execute(
                """
                SELECT COUNT(*) AS total
                FROM objective_steps
                WHERE objective_id = ?
                """,
                (objective_id,),
            ).fetchone()["total"]

            if existing:
                raise ValueError(
                    "Objective already has stored steps."
                )

            for position, step in enumerate(steps):
                if not isinstance(step, dict):
                    raise ValueError("Each step must be a dictionary.")

                intent = step.get("intent")
                entities = step.get("entities", {})
                metadata = step.get("metadata", {})

                if not isinstance(intent, str) or not intent.strip():
                    raise ValueError("Each step needs a valid intent.")

                if not isinstance(entities, dict):
                    raise ValueError("Step entities must be a dictionary.")

                if not isinstance(metadata, dict):
                    raise ValueError("Step metadata must be a dictionary.")

                step_id = str(uuid4())

                self.connection.execute(
                    """
                    INSERT INTO objective_steps (
                        id,
                        objective_id,
                        position,
                        intent,
                        entities,
                        metadata,
                        status,
                        verification_status,
                        created_at,
                        updated_at
                    )
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        step_id,
                        objective_id,
                        position,
                        intent,
                        self._json(entities),
                        self._json(metadata),
                        "pending",
                        "not_attempted",
                        now,
                        now,
                    ),
                )

                created_steps.append(step_id)

            self._insert_event(
                objective_id=objective_id,
                event_type="objective_steps_created",
                details={
                    "step_ids": created_steps,
                    "step_count": len(created_steps),
                },
            )

        return self.get_steps(objective_id)

    def get_steps(self, objective_id: str):
        rows = self.connection.execute(
            """
            SELECT *
            FROM objective_steps
            WHERE objective_id = ?
            ORDER BY position
            """,
            (objective_id,),
        ).fetchall()

        return [
            ObjectiveStep(
                id=row["id"],
                objective_id=row["objective_id"],
                position=row["position"],
                intent=row["intent"],
                entities=self._decode(row["entities"]),
                metadata=self._decode(row["metadata"]),
                status=row["status"],
                verification_status=row["verification_status"],
                result=self._decode(row["result"]),
                error=row["error"],
                created_at=row["created_at"],
                updated_at=row["updated_at"],
            )
            for row in rows
        ]

    def update_step_status(
        self,
        step_id: str,
        target_status: str,
        verification_status: str | None = None,
        result: dict | None = None,
        error: str | None = None,
    ):
        if target_status not in self.OBJECTIVE_STEP_STATES:
            raise ValueError(f"Unknown step status: {target_status}")

        if (
            verification_status is not None
            and verification_status not in self.VERIFICATION_STATES
        ):
            raise ValueError(
                f"Unknown verification status: {verification_status}"
            )

        now = self._now()

        with self.connection:
            row = self.connection.execute(
                """
                SELECT *
                FROM objective_steps
                WHERE id = ?
                """,
                (step_id,),
            ).fetchone()

            if row is None:
                raise ValueError("Objective step does not exist.")

            current_status = row["status"]

            if (
                current_status != target_status
                and target_status not in self.STEP_TRANSITIONS[current_status]
            ):
                raise ValueError(
                    f"Cannot transition step from "
                    f"'{current_status}' to '{target_status}'."
                )

            new_verification = (
                verification_status
                if verification_status is not None
                else row["verification_status"]
            )

            new_result = (
                self._json(result)
                if result is not None
                else row["result"]
            )

            self.connection.execute(
                """
                UPDATE objective_steps
                SET status = ?,
                    verification_status = ?,
                    result = ?,
                    error = ?,
                    updated_at = ?
                WHERE id = ?
                """,
                (
                    target_status,
                    new_verification,
                    new_result,
                    error,
                    now,
                    step_id,
                ),
            )

            if current_status != target_status:
                self._insert_event(
                    objective_id=row["objective_id"],
                    step_id=step_id,
                    event_type="step_status_changed",
                    from_status=current_status,
                    to_status=target_status,
                    details={
                        "verification_status": new_verification,
                        "error": error,
                    },
                )

        return next(
            step
            for step in self.get_steps(row["objective_id"])
            if step.id == step_id
        )

    def update_current_step(self, objective_id: str, current_step: int):
        if not isinstance(current_step, int) or isinstance(current_step, bool) or current_step < 0:
            raise ValueError("Current step must be a non-negative integer.")

        with self.connection:
            cursor = self.connection.execute(
                """
                UPDATE objectives
                SET current_step = ?,
                    updated_at = ?
                WHERE id = ?
                """,
                (
                    current_step,
                    self._now(),
                    objective_id,
                ),
            )

            if cursor.rowcount == 0:
                raise ValueError("Objective does not exist.")

    # --------------------------------------------------
    # Event history
    # --------------------------------------------------

    def _insert_event(
        self,
        objective_id: str,
        event_type: str,
        step_id: str | None = None,
        from_status: str | None = None,
        to_status: str | None = None,
        details: dict | None = None,
    ):
        self.connection.execute(
            """
            INSERT INTO objective_events (
                objective_id,
                step_id,
                event_type,
                from_status,
                to_status,
                details,
                created_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (
                objective_id,
                step_id,
                event_type,
                from_status,
                to_status,
                self._json(details),
                self._now(),
            ),
        )

    def get_events(self, objective_id: str):
        rows = self.connection.execute(
            """
            SELECT *
            FROM objective_events
            WHERE objective_id = ?
            ORDER BY id
            """,
            (objective_id,),
        ).fetchall()

        return [
            ObjectiveEvent(
                id=row["id"],
                objective_id=row["objective_id"],
                step_id=row["step_id"],
                event_type=row["event_type"],
                from_status=row["from_status"],
                to_status=row["to_status"],
                details=self._decode(row["details"]),
                created_at=row["created_at"],
            )
            for row in rows
        ]

    
    # --------------------------------------------------
    # Approval lifecycle
    # --------------------------------------------------

    def create_approval(
        self,
        objective_id: str,
        question: str,
        plan_snapshot: dict,
        step_id: str | None = None,
    ):
        if not isinstance(question, str) or not question.strip():
            raise ValueError("Approval question cannot be empty.")

        if not isinstance(plan_snapshot, dict):
            raise ValueError("Plan snapshot must be a dictionary.")

        # Validate that the snapshot can be serialized before
        # starting the database transaction.
        try:
            serialized_plan = json.dumps(plan_snapshot)
        except (TypeError, ValueError) as exc:
            raise ValueError("Plan snapshot must be JSON serializable.") from exc

        approval_id = str(uuid4())
        now = self._now()

        with self.connection:
            objective = self.connection.execute(
                "SELECT id FROM objectives WHERE id = ?",
                (objective_id,),
            ).fetchone()

            if objective is None:
                raise ValueError("Objective does not exist.")

            if step_id is not None:
                step = self.connection.execute(
                    """
                    SELECT id
                    FROM objective_steps
                    WHERE id = ? AND objective_id = ?
                    """,
                    (step_id, objective_id),
                ).fetchone()

                if step is None:
                    raise ValueError(
                        "Approval step does not belong to this objective."
                    )

            self.connection.execute(
                """
                INSERT INTO objective_approvals (
                    id,
                    objective_id,
                    step_id,
                    question,
                    plan_snapshot,
                    status,
                    created_at,
                    resolved_at
                )
                VALUES (?, ?, ?, ?, ?, 'pending', ?, NULL)
                """,
                (
                    approval_id,
                    objective_id,
                    step_id,
                    question.strip(),
                    serialized_plan,
                    now,
                ),
            )

            self._insert_event(
                objective_id=objective_id,
                step_id=step_id,
                event_type="approval_created",
                details={
                    "approval_id": approval_id,
                    "question": question.strip(),
                },
            )

        return self.get_approval(approval_id)


    def create_approval_and_transition(
        self,
        objective_id: str,
        question: str,
        plan_snapshot: dict,
        step_id: str | None = None,
        expected_objective_status: str = "planned",
    ):
        """Atomically create an approval and move its objective to approval."""
        if not isinstance(question, str) or not question.strip():
            raise ValueError("Approval question cannot be empty.")
        if not isinstance(plan_snapshot, dict):
            raise ValueError("Plan snapshot must be a dictionary.")

        try:
            serialized_plan = json.dumps(plan_snapshot)
        except (TypeError, ValueError) as exc:
            raise ValueError("Plan snapshot must be JSON serializable.") from exc

        approval_id = str(uuid4())
        now = self._now()

        with self.connection:
            objective = self.connection.execute(
                "SELECT status FROM objectives WHERE id = ?",
                (objective_id,),
            ).fetchone()

            if objective is None:
                raise ValueError("Objective does not exist.")

            current_status = objective["status"]
            if current_status != expected_objective_status:
                raise ValueError(
                    f"Expected objective status '{expected_objective_status}', "
                    f"found '{current_status}'."
                )

            ObjectiveStateMachine.validate(
                current_status, "awaiting_approval"
            )

            if step_id is not None:
                step = self.connection.execute(
                    """
                    SELECT status FROM objective_steps
                    WHERE id = ? AND objective_id = ?
                    """,
                    (step_id, objective_id),
                ).fetchone()

                if step is None:
                    raise ValueError(
                        "Approval step does not belong to this objective."
                    )
                if step["status"] != "awaiting_approval":
                    raise ValueError(
                        "Approval step is not awaiting approval."
                    )

            self.connection.execute(
                """
                INSERT INTO objective_approvals (
                    id, objective_id, step_id, question, plan_snapshot,
                    status, created_at, resolved_at
                )
                VALUES (?, ?, ?, ?, ?, 'pending', ?, NULL)
                """,
                (
                    approval_id, objective_id, step_id,
                    question.strip(), serialized_plan, now,
                ),
            )

            self._insert_event(
                objective_id=objective_id,
                step_id=step_id,
                event_type="approval_created",
                details={
                    "approval_id": approval_id,
                    "question": question.strip(),
                },
            )

            self.connection.execute(
                """
                UPDATE objectives
                SET status = 'awaiting_approval', error = NULL, updated_at = ?
                WHERE id = ?
                """,
                (now, objective_id),
            )

            self._insert_event(
                objective_id=objective_id,
                event_type="objective_status_changed",
                from_status=current_status,
                to_status="awaiting_approval",
                details={"approval_id": approval_id},
            )

        return self.get_approval(approval_id)

    def resolve_approval_and_transition(
        self,
        approval_id: str,
        decision: str,
    ):
        """Atomically resolve approval and transition objective/step."""
        if decision not in {"approved", "rejected"}:
            raise ValueError(
                "Approval decision must be 'approved' or 'rejected'."
            )

        target_objective_status = (
            "running" if decision == "approved" else "cancelled"
        )
        now = self._now()

        with self.connection:
            approval = self.connection.execute(
                """
                SELECT * FROM objective_approvals WHERE id = ?
                """,
                (approval_id,),
            ).fetchone()

            if approval is None:
                raise ValueError("Approval does not exist.")
            if approval["status"] != "pending":
                raise ValueError(
                    f"Approval has already been resolved as "
                    f"'{approval['status']}'."
                )

            objective_id = approval["objective_id"]
            objective = self.connection.execute(
                "SELECT status FROM objectives WHERE id = ?",
                (objective_id,),
            ).fetchone()

            if objective is None:
                raise ValueError("Objective does not exist.")
            if objective["status"] != "awaiting_approval":
                raise ValueError("Objective is not awaiting approval.")

            ObjectiveStateMachine.validate(
                objective["status"], target_objective_status
            )

            step_id = approval["step_id"]
            if step_id is not None:
                step = self.connection.execute(
                    """
                    SELECT status FROM objective_steps
                    WHERE id = ? AND objective_id = ?
                    """,
                    (step_id, objective_id),
                ).fetchone()

                if step is None or step["status"] != "awaiting_approval":
                    raise ValueError(
                        "Approval step is no longer awaiting approval."
                    )

                if decision == "rejected":
                    self.connection.execute(
                        """
                        UPDATE objective_steps
                        SET status = 'cancelled', updated_at = ?
                        WHERE id = ?
                        """,
                        (now, step_id),
                    )
                    self._insert_event(
                        objective_id=objective_id,
                        step_id=step_id,
                        event_type="step_status_changed",
                        from_status="awaiting_approval",
                        to_status="cancelled",
                        details={
                            "verification_status": step["status"],
                            "reason": "approval_rejected",
                        },
                    )

            self.connection.execute(
                """
                UPDATE objective_approvals
                SET status = ?, resolved_at = ?
                WHERE id = ? AND status = 'pending'
                """,
                (decision, now, approval_id),
            )

            self._insert_event(
                objective_id=objective_id,
                step_id=step_id,
                event_type="approval_resolved",
                from_status="pending",
                to_status=decision,
                details={"approval_id": approval_id},
            )

            self.connection.execute(
                """
                UPDATE objectives
                SET status = ?, error = NULL, updated_at = ?
                WHERE id = ?
                """,
                (target_objective_status, now, objective_id),
            )

            self._insert_event(
                objective_id=objective_id,
                event_type="objective_status_changed",
                from_status="awaiting_approval",
                to_status=target_objective_status,
                details={"approval_id": approval_id},
            )

        return self.get_approval(approval_id)

    def get_approval(self, approval_id: str):
        row = self.connection.execute(
            """
            SELECT *
            FROM objective_approvals
            WHERE id = ?
            """,
            (approval_id,),
        ).fetchone()

        if row is None:
            return None

        return {
            "id": row["id"],
            "objective_id": row["objective_id"],
            "step_id": row["step_id"],
            "question": row["question"],
            "plan_snapshot": json.loads(row["plan_snapshot"]),
            "status": row["status"],
            "created_at": row["created_at"],
            "resolved_at": row["resolved_at"],
        }


    def list_pending_approvals(self, objective_id=None):
        """Return pending approvals, optionally for one objective."""

        if objective_id is not None:
            rows = self.connection.execute(
                """
                SELECT id
                FROM objective_approvals
                WHERE objective_id = ?
                  AND status = 'pending'
                ORDER BY created_at
                """,
                (objective_id,),
            ).fetchall()
        else:
            rows = self.connection.execute(
                """
                SELECT id
                FROM objective_approvals
                WHERE status = 'pending'
                ORDER BY created_at
                """
            ).fetchall()

        return [
            self.get_approval(row["id"])
            for row in rows
        ]

    
    def list_pending_approvals(self, objective_id=None):
        """Return pending approvals, optionally for one objective."""

        if objective_id is not None:
            rows = self.connection.execute(
                """
                SELECT id
                FROM objective_approvals
                WHERE objective_id = ?
                  AND status = 'pending'
                ORDER BY created_at
                """,
                (objective_id,),
            ).fetchall()
        else:
            rows = self.connection.execute(
                """
                SELECT id
                FROM objective_approvals
                WHERE status = 'pending'
                ORDER BY created_at
                """
            ).fetchall()

        return [
            self.get_approval(row["id"])
            for row in rows
        ]


    def resolve_approval(
        self,
        approval_id: str,
        decision: str,
    ):
        if decision not in {"approved", "rejected"}:
            raise ValueError(
                "Approval decision must be 'approved' or 'rejected'."
            )

        now = self._now()

        with self.connection:
            row = self.connection.execute(
                """
                SELECT *
                FROM objective_approvals
                WHERE id = ?
                """,
                (approval_id,),
            ).fetchone()

            if row is None:
                raise ValueError("Approval does not exist.")

            if row["status"] != "pending":
                raise ValueError(
                    f"Approval has already been resolved as "
                    f"'{row['status']}'."
                )

            cursor = self.connection.execute(
                """
                UPDATE objective_approvals
                SET status = ?,
                    resolved_at = ?
                WHERE id = ?
                  AND status = 'pending'
                """,
                (decision, now, approval_id),
            )

            if cursor.rowcount != 1:
                raise ValueError("Approval has already been resolved.")

            self._insert_event(
                objective_id=row["objective_id"],
                step_id=row["step_id"],
                event_type="approval_resolved",
                from_status="pending",
                to_status=decision,
                details={
                    "approval_id": approval_id,
                },
            )

        return self.get_approval(approval_id)


    def recover_interrupted_objectives(self):
        """
        Reconcile objectives left executing when Kara stopped.

        This method never executes or resumes an action.
        Completed steps and their results remain untouched.
        """

        recovered = []

        recoverable_statuses = {
            "running",
            "verifying",
        }

        for status in recoverable_statuses:
            objectives = self.list_objectives(status=status)

            for objective in objectives:
                steps = self.get_steps(objective.id)
                interrupted_steps = []

                for step in steps:
                    if step.status == "running":
                        self.update_step_status(
                            step.id,
                            "interrupted",
                            error="Execution interrupted by application restart.",
                        )
                        interrupted_steps.append(step.id)

                self.transition_objective(
                    objective.id,
                    "interrupted",
                    details={
                        "reason": "application_restart",
                        "interrupted_step_ids": interrupted_steps,
                    },
                    error="Execution was interrupted by application restart.",
                )

                recovered.append({
                    "objective_id": objective.id,
                    "previous_status": status,
                    "status": "interrupted",
                    "interrupted_step_ids": interrupted_steps,
                })

        return recovered


    def recover_interrupted_objectives(self):
        """
        Reconcile objectives left executing when Kara stopped.

        This method never executes or resumes an action.
        Completed steps and their results remain untouched.
        """

        recovered = []

        recoverable_statuses = {
            "running",
            "verifying",
        }

        for status in recoverable_statuses:
            objectives = self.list_objectives(status=status)

            for objective in objectives:
                steps = self.get_steps(objective.id)
                interrupted_steps = []

                for step in steps:
                    if step.status == "running":
                        self.update_step_status(
                            step.id,
                            "interrupted",
                            error="Execution interrupted by application restart.",
                        )
                        interrupted_steps.append(step.id)

                self.transition_objective(
                    objective.id,
                    "interrupted",
                    details={
                        "reason": "application_restart",
                        "interrupted_step_ids": interrupted_steps,
                    },
                    error="Execution was interrupted by application restart.",
                )

                recovered.append({
                    "objective_id": objective.id,
                    "previous_status": status,
                    "status": "interrupted",
                    "interrupted_step_ids": interrupted_steps,
                })

        return recovered


    def close(self):
        self.connection.close()
