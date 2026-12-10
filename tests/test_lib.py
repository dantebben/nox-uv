import os
from pathlib import Path
import subprocess

TESTING_FOLDER = Path(__file__).parent / "subproject"


def test_1() -> None:
    assert 5 == 5


def test_run_uv_nox() -> None:
    a = subprocess.run(
        ["uv", "run", "python", "-m", "nox"],
        cwd=TESTING_FOLDER,
        env={**os.environ, "UV_PROJECT_ENVIRONMENT": str(TESTING_FOLDER / ".venv")},
    )
    assert a.returncode == 0


def test_uv_options() -> None:
    result = subprocess.run(
        ["uv", "run", "python", "-m", "nox", "-f", "options_noxfile.py"],
        cwd=TESTING_FOLDER,
        env={**os.environ, "UV_PROJECT_ENVIRONMENT": str(TESTING_FOLDER / ".venv")},
        capture_output=True,
        text=True,
    )

    assert result.returncode == 0, result.stderr


def test_venv_backend_uv_no_errors() -> None:
    """Using the 'uv' backend with uv-specific parameters succeeds without errors."""
    a = subprocess.run(
        ["uv", "run", "python", "-m", "nox", "-s", "test_group"],
        capture_output=True,
        cwd=TESTING_FOLDER,
        env={**os.environ, "UV_PROJECT_ENVIRONMENT": str(TESTING_FOLDER / ".venv")},
    )
    assert a.returncode == 0
    assert "error" not in a.stderr.decode().lower()


def test_venv_backend_none_warning() -> None:
    """Using 'none' backend with uv-specific parameters emits a warning but succeeds."""
    a = subprocess.run(
        ["uv", "run", "python", "-m", "nox", "-s", "failed_venv_none"],
        capture_output=True,
        cwd=TESTING_FOLDER,
        env={**os.environ, "UV_PROJECT_ENVIRONMENT": str(TESTING_FOLDER / ".venv")},
    )
    assert a.returncode == 0
    stderr = a.stderr.decode()
    assert "No venv_backend specified, reusing existing venv." in stderr
    assert '"uv" specific parameters will be ignored.' in stderr


def test_venv_backend_other_error() -> None:
    """Using a backend other than 'uv' or 'none' with uv-specific parameters raises an error."""
    a = subprocess.run(
        ["uv", "run", "python", "-m", "nox", "-s", "failed_virtualenv"],
        capture_output=True,
        cwd=TESTING_FOLDER,
    )
    assert a.returncode == 1  # This test is expected to fail with a `Session.error` raised.
    assert "is not allowed" in a.stderr.decode()


def test_venv_backend_other_error_no_ext_cmd() -> None:
    """Using a backend other than 'uv' or 'none' with no uv-specific parameters is fine."""
    a = subprocess.run(
        ["uv", "run", "python", "-m", "nox", "-s", "use_virtualenv_no_ext_cmd"],
        capture_output=True,
        cwd=TESTING_FOLDER,
    )
    assert a.returncode == 0  # This should actually pass since there are no uv-specifc parameters.
