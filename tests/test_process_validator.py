
from unittest.mock import Mock, patch

import psutil
import pytest

from app.system_care.models.process_identity import ProcessIdentity
from app.system_care.process_validator import ProcessValidator


def create_identity():
    return ProcessIdentity(
        pid=9274,
        name="firefox-esr",
        create_time=1000.0,
        exe="/usr/lib/firefox-esr/firefox-esr",
    )


def create_process_data():
    return {
        "pid": 9274,
        "name": "firefox-esr",
        "create_time": 1000.0,
        "exe": "/usr/lib/firefox-esr/firefox-esr",
    }


def create_mock_process(data):
    process = Mock()
    process.as_dict.return_value = data
    return process


def test_validates_matching_process_identity():
    process = create_mock_process(create_process_data())

    with patch(
        "app.system_care.process_validator.psutil.Process",
        return_value=process,
    ):
        assert ProcessValidator().validate(create_identity()) is True


def test_rejects_different_process_name():
    data = create_process_data()
    data["name"] = "mongod"

    process = create_mock_process(data)

    with patch(
        "app.system_care.process_validator.psutil.Process",
        return_value=process,
    ):
        assert ProcessValidator().validate(create_identity()) is False


def test_rejects_different_creation_time():
    data = create_process_data()
    data["create_time"] = 2000.0

    process = create_mock_process(data)

    with patch(
        "app.system_care.process_validator.psutil.Process",
        return_value=process,
    ):
        assert ProcessValidator().validate(create_identity()) is False


def test_rejects_different_executable():
    data = create_process_data()
    data["exe"] = "/usr/bin/mongod"

    process = create_mock_process(data)

    with patch(
        "app.system_care.process_validator.psutil.Process",
        return_value=process,
    ):
        assert ProcessValidator().validate(create_identity()) is False


def test_rejects_missing_creation_time():
    data = create_process_data()
    data["create_time"] = None

    process = create_mock_process(data)

    with patch(
        "app.system_care.process_validator.psutil.Process",
        return_value=process,
    ):
        assert ProcessValidator().validate(create_identity()) is False


@pytest.mark.parametrize(
    "error",
    [
        psutil.NoSuchProcess(9274),
        psutil.AccessDenied(9274),
        psutil.ZombieProcess(9274),
    ],
)
def test_rejects_unavailable_process(error):
    with patch(
        "app.system_care.process_validator.psutil.Process",
        side_effect=error,
    ):
        assert ProcessValidator().validate(create_identity()) is False


def test_rejects_invalid_identity():
    with pytest.raises(TypeError):
        ProcessValidator().validate(None)
