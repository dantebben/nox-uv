import nox
from nox import Session, parametrize

import nox_uv
from nox_uv import session

nox.options.error_on_external_run = True
nox.options.default_venv_backend = "uv"
nox.options.reuse_venv = "yes"
nox.options.sessions = ["lint", "type_check", "test", "pyproject_fmt_check"]

nox_uv.options.uv_quiet = True


@session(
    python=["3.11", "3.12", "3.13", "3.14", "3.14t", "3.15", "3.15t"],
    uv_groups=["test"],
)
def test(s: Session) -> None:
    s.run(
        "python",
        "-m",
        "pytest",
        "--cov=nox_uv",
        "--cov-branch",
        "--cov-report=html",
        "--cov-report=term",
        "--cov-fail-under=100",
        "tests",
        *s.posargs,
    )


@session(uv_only_groups=["lint"])
@parametrize(
    "command",
    [
        # During formatting, additionally sort imports and remove unused imports.
        [
            "ruff",
            "check",
            ".",
            "--select",
            "I",
            "--select",
            "F401",
            "--extend-fixable",
            "F401",
            "--fix",
        ],
        ["ruff", "format", "."],
    ],
)
def fmt(s: Session, command: list[str]) -> None:
    s.run(*command)


@session(uv_only_groups=["lint"])
@parametrize(
    "command",
    [
        ["ruff", "check", "."],
        ["ruff", "format", "--check", "."],
    ],
)
def lint(s: Session, command: list[str]) -> None:
    s.run(*command)


@session(uv_only_groups=["lint"])
def lint_fix(s: Session) -> None:
    s.run("ruff", "check", ".", "--extend-fixable", "F401", "--fix")


@session(uv_only_groups=["lint"])
@parametrize(
    "command",
    [
        ["pyproject-fmt", "pyproject.toml"],
        ["pyproject-fmt", "tests/subproject/pyproject.toml"],
    ],
)
def pyproject_fmt_fix(s: Session, command: list[str]) -> None:
    s.run(*command)


@session(uv_only_groups=["lint"])
@parametrize(
    "command",
    [
        ["pyproject-fmt", "--check", "pyproject.toml"],
        ["pyproject-fmt", "--check", "tests/subproject/pyproject.toml"],
    ],
)
def pyproject_fmt_check(s: Session, command: list[str]) -> None:
    s.run(*command)


@session(uv_groups=["test", "type_check"])
def type_check(s: Session) -> None:
    s.run("mypy", "src", "tests", "noxfile.py")
