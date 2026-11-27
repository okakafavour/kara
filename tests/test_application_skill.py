
from unittest.mock import Mock, patch
import subprocess

from app.skills.applications.application_skill import ApplicationSkill
from app.skills.applications.resolver import ApplicationResolution
from app.skills.applications.discovery import InstalledApplication


def create_application():
    return InstalledApplication(
        app_id="firefox-esr",
        name="Firefox ESR",
        generic_name="Web Browser",
        desktop_file=Mock(),
        categories=["Network", "WebBrowser"],
        terminal=False,
    )


def create_skill(resolution):
    resolver = Mock()
    resolver.resolve.return_value = resolution

    skill = ApplicationSkill(resolver=resolver)

    return skill, resolver


def create_task(application="Firefox"):
    return {
        "intent": "open_application",
        "entities": {
            "application": application,
        },
    }


def test_successful_application_launch():

    application = create_application()

    resolution = ApplicationResolution(
        status="matched",
        application=application,
    )

    skill, resolver = create_skill(resolution)

    with patch(
        "app.skills.applications.application_skill.shutil.which",
        return_value="/usr/bin/gtk-launch",
    ), patch(
        "app.skills.applications.application_skill.subprocess.run",
    ) as mock_run:

        mock_run.return_value.returncode = 0

        result = skill.execute(create_task())

    assert result.success is True
    assert result.payload["application"] == "Firefox ESR"

    mock_run.assert_called_once_with(
        ["/usr/bin/gtk-launch", "firefox-esr"],
        capture_output=True,
        text=True,
        timeout=10,
        check=False,
    )

    resolver.resolve.assert_called_once_with("Firefox")


def test_ambiguous_application():

    resolution = ApplicationResolution(
        status="ambiguous",
        candidates=[
            create_application(),
            InstalledApplication(
                app_id="chromium",
                name="Chromium",
                generic_name="Web Browser",
                desktop_file=Mock(),
                categories=["Network", "WebBrowser"],
                terminal=False,
            ),
        ],
    )

    skill, resolver = create_skill(resolution)

    result = skill.execute(create_task("browser"))

    assert result.success is False
    assert result.error == "ambiguous_application"

    assert result.payload["candidates"] == [
        "Firefox ESR",
        "Chromium",
    ]


def test_unknown_application():

    resolution = ApplicationResolution(
        status="not_found",
    )

    skill, resolver = create_skill(resolution)

    result = skill.execute(create_task("unknown-app"))

    assert result.success is False
    assert result.error == "unknown_application"


def test_missing_launcher():

    resolution = ApplicationResolution(
        status="matched",
        application=create_application(),
    )

    skill, resolver = create_skill(resolution)

    with patch(
        "app.skills.applications.application_skill.shutil.which",
        return_value=None,
    ):

        result = skill.execute(create_task())

    assert result.success is False
    assert result.error == "launcher_not_found"


def test_launch_failure():

    resolution = ApplicationResolution(
        status="matched",
        application=create_application(),
    )

    skill, resolver = create_skill(resolution)

    with patch(
        "app.skills.applications.application_skill.shutil.which",
        return_value="/usr/bin/gtk-launch",
    ), patch(
        "app.skills.applications.application_skill.subprocess.run",
    ) as mock_run:

        mock_run.return_value.returncode = 1
        mock_run.return_value.stderr = "Application launch failed"

        result = skill.execute(create_task())

    assert result.success is False
    assert result.error == "Application launch failed"


def test_launch_timeout():

    resolution = ApplicationResolution(
        status="matched",
        application=create_application(),
    )

    skill, resolver = create_skill(resolution)

    with patch(
        "app.skills.applications.application_skill.shutil.which",
        return_value="/usr/bin/gtk-launch",
    ), patch(
        "app.skills.applications.application_skill.subprocess.run",
        side_effect=subprocess.TimeoutExpired(
            cmd="gtk-launch",
            timeout=10,
        ),
    ):

        result = skill.execute(create_task())

    assert result.success is False
    assert result.error == "launch_timeout"
