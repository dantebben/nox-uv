from unittest.mock import patch

from nox import Session, options

import nox_uv

options.default_venv_backend = "uv"
lint_groups = ["lint"]

# Record the arguments passed to Nox and still run the real uv command.
run_install = patch.object(
    Session, "run_install", autospec=True, side_effect=Session.run_install
).start()


def assert_uv_sync(*, groups: list[str], quiet: bool, locked: bool) -> None:
    run_install.assert_called_once()
    _, executable, command, *flags = run_install.call_args.args
    assert (executable, command) == ("uv", "sync")
    assert [flag for flag in flags if flag.startswith("--group=")] == [
        f"--group={group}" for group in groups
    ]
    assert ("--quiet" in flags) == quiet
    assert ("--locked" in flags) == locked
    run_install.reset_mock()


@nox_uv.session
def inherit_options(s: Session) -> None:
    assert_uv_sync(groups=["test"], quiet=True, locked=False)


@nox_uv.session(uv_groups=lint_groups, uv_quiet=False)
def override_options(s: Session) -> None:
    assert_uv_sync(groups=["lint"], quiet=False, locked=False)


@nox_uv.session(uv_groups=[], uv_sync_locked=True)
def clear_groups(s: Session) -> None:
    assert_uv_sync(groups=[], quiet=True, locked=True)


@nox_uv.session(venv_backend="virtualenv")
def use_virtualenv(s: Session) -> None:
    run_install.assert_not_called()


# Exercise defaults assigned after session registration.
nox_uv.options.uv_groups = ["test"]
nox_uv.options.uv_quiet = True
nox_uv.options.uv_sync_locked = False
lint_groups.clear()  # The session keeps the groups it was registered with.
