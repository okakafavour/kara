
from unittest.mock import patch

import pytest

from app.system_care.models.process_identity import ProcessIdentity
from app.system_care.process_resolver import ProcessResolver


def create_process(
    pid,
    name,
    exe,
    cmdline,
    create_time=1000.0,
):
    return {
        "pid": pid,
        "name": name,
        "exe": exe,
        "cmdline": cmdline,
        "create_time": create_time,
    }


def test_resolves_firefox_main_process():
    processes = [
        create_process(
            9274,
            "firefox-esr",
            "/usr/lib/firefox-esr/firefox-esr",
            ["/usr/lib/firefox-esr/firefox-esr"],
        ),
        create_process(
            9797,
            "Isolated Web Co",
            "/usr/lib/firefox-esr/firefox-esr",
            [
                "/usr/lib/firefox-esr/firefox-esr",
                "-contentproc",
            ],
        ),
    ]

    with patch(
        "app.system_care.process_resolver.psutil.process_iter",
        return_value=[
            type("FakeProcess", (), {"info": item})()
            for item in processes
        ],
    ):
        resolver = ProcessResolver()
        result = resolver.resolve("Firefox")

    assert result == ProcessIdentity(
        pid=9274,
        name="firefox-esr",
        create_time=1000.0,
        exe="/usr/lib/firefox-esr/firefox-esr",
    )


def test_resolves_vscode_main_process():
    processes = [
        create_process(
            3881,
            "code",
            "/usr/share/code/code",
            ["/usr/share/code/code", "."],
        ),
        create_process(
            4023,
            "code",
            "/usr/share/code/code",
            ["/usr/share/code/code", "--type=utility"],
        ),
    ]

    with patch(
        "app.system_care.process_resolver.psutil.process_iter",
        return_value=[
            type("FakeProcess", (), {"info": item})()
            for item in processes
        ],
    ):
        result = ProcessResolver().resolve("VS Code")

    assert result.pid == 3881


def test_rejects_multiple_main_instances():
    processes = [
        create_process(
            100,
            "firefox-esr",
            "/usr/lib/firefox-esr/firefox-esr",
            ["/usr/lib/firefox-esr/firefox-esr"],
        ),
        create_process(
            200,
            "firefox-esr",
            "/usr/lib/firefox-esr/firefox-esr",
            ["/usr/lib/firefox-esr/firefox-esr"],
        ),
    ]

    with patch(
        "app.system_care.process_resolver.psutil.process_iter",
        return_value=[
            type("FakeProcess", (), {"info": item})()
            for item in processes
        ],
    ):
        with pytest.raises(ValueError, match="Multiple instances"):
            ProcessResolver().resolve("Firefox")


def test_rejects_missing_application():
    with patch(
        "app.system_care.process_resolver.psutil.process_iter",
        return_value=[],
    ):
        with pytest.raises(ValueError, match="No safe main process"):
            ProcessResolver().resolve("Firefox")


def test_rejects_empty_application_name():
    with pytest.raises(ValueError, match="Application name"):
        ProcessResolver().resolve("")


def test_rejects_protected_mongodb_process():
    processes = [
        create_process(
            1306,
            "mongod",
            "/usr/bin/mongod",
            ["/usr/bin/mongod", "--config", "/etc/mongod.conf"],
        ),
    ]

    with patch(
        "app.system_care.process_resolver.psutil.process_iter",
        return_value=[
            type("FakeProcess", (), {"info": item})()
            for item in processes
        ],
    ):
        with pytest.raises(ValueError, match="protected"):
            ProcessResolver().resolve("MongoDB")


def test_rejects_empty_command_line_candidates():
    processes = [
        create_process(
            100,
            "firefox-esr",
            "/usr/lib/firefox-esr/firefox-esr",
            [],
        ),
    ]

    with patch(
        "app.system_care.process_resolver.psutil.process_iter",
        return_value=[
            type("FakeProcess", (), {"info": item})()
            for item in processes
        ],
    ):
        with pytest.raises(ValueError, match="No safe main process"):
            ProcessResolver().resolve("Firefox")
