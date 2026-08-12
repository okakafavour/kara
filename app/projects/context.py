from app.projects.manager import ProjectManager
from app.projects.models import Project


class ProjectContext:
    """
    Tracks Kara's currently active project.

    The ProjectManager remains the source of truth for
    stored projects, while this class tracks which
    project Kara is currently working on.
    """

    def __init__(self, manager: ProjectManager | None = None):

        self.manager = manager or ProjectManager()

        self.current_project: Project | None = None

    # -------------------------------------------------
    # Set Current Project
    # -------------------------------------------------

    def set_current(self, name: str) -> Project | None:
        """
        Set the active project by name.
        """

        project = self.manager.get(name)

        if project is None:
            return None

        self.current_project = project

        return project

    # -------------------------------------------------
    # Get Current Project
    # -------------------------------------------------

    def get_current(self) -> Project | None:
        """
        Return the currently active project.
        """

        return self.current_project

    # -------------------------------------------------
    # Clear Current Project
    # -------------------------------------------------

    def clear(self):
        """
        Remove the active project.
        """

        self.current_project = None

    # -------------------------------------------------
    # Has Current Project
    # -------------------------------------------------

    def has_current(self) -> bool:
        """
        Check whether Kara currently has an active project.
        """

        return self.current_project is not None

    # -------------------------------------------------
    # Project Name
    # -------------------------------------------------

    def current_name(self) -> str | None:
        """
        Return the name of the active project.
        """

        if self.current_project is None:
            return None

        return self.current_project.name