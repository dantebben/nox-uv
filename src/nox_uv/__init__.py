from __future__ import annotations

from collections.abc import Callable, Sequence
from dataclasses import dataclass, replace
import functools
from typing import Any, TypeAlias, TypeVar

import nox

R = TypeVar("R")

Python: TypeAlias = Sequence[str] | str | bool


@dataclass(slots=True)
class _Options:
    uv_groups: Sequence[str] = ()
    uv_extras: Sequence[str] = ()
    uv_only_groups: Sequence[str] = ()
    uv_all_extras: bool = False
    uv_no_extras: Sequence[str] = ()
    uv_all_groups: bool = False
    uv_no_groups: Sequence[str] = ()
    uv_no_install_project: bool = False
    uv_sync_locked: bool = True
    uv_quiet: bool = False
    uv_packages: Sequence[str] = ()
    uv_all_packages: bool = False


options = _Options()
"""Defaults for the ``uv_*`` session parameters, configurable in the noxfile."""


def session(
    *args: Any,
    python: Python | None = None,
    reuse_venv: bool | None = None,
    name: str | None = None,
    venv_backend: str | None = None,
    venv_params: Sequence[str] = (),
    tags: Sequence[str] | None = None,
    default: bool = True,
    requires: Sequence[str] | None = None,
    uv_groups: Sequence[str] | None = None,
    uv_extras: Sequence[str] | None = None,
    uv_only_groups: Sequence[str] | None = None,
    uv_all_extras: bool | None = None,
    uv_no_extras: Sequence[str] | None = None,
    uv_all_groups: bool | None = None,
    uv_no_groups: Sequence[str] | None = None,
    uv_no_install_project: bool | None = None,
    uv_sync_locked: bool | None = None,
    uv_quiet: bool | None = None,
    uv_packages: Sequence[str] | None = None,
    uv_all_packages: bool | None = None,
    **kwargs: Any,
) -> Callable[..., Callable[..., R]]:
    """Drop-in replacement for the :func:`nox.session` decorator to add support for `uv`.

    Args:
        args: Positional arguments are forwarded to ``nox.session``.
        kwargs: Keyword arguments are forwarded to ``nox.session``. Used to catch any future
            arguments of nox.session that aren't explicitly captured in nox_uv.session.

    Returns:
        The decorated session function.
    """
    uv_kwargs: dict[str, Any] = {
        "uv_groups": uv_groups,
        "uv_extras": uv_extras,
        "uv_only_groups": uv_only_groups,
        "uv_all_extras": uv_all_extras,
        "uv_no_extras": uv_no_extras,
        "uv_all_groups": uv_all_groups,
        "uv_no_groups": uv_no_groups,
        "uv_no_install_project": uv_no_install_project,
        "uv_sync_locked": uv_sync_locked,
        "uv_quiet": uv_quiet,
        "uv_packages": uv_packages,
        "uv_all_packages": uv_all_packages,
    }
    if not args:
        return functools.partial(
            session,
            python=python,
            reuse_venv=reuse_venv,
            name=name,
            venv_backend=venv_backend,
            venv_params=venv_params,
            tags=tags,
            default=default,
            requires=requires,
            **uv_kwargs,
            **kwargs,
        )  # type: ignore

    [function] = args
    # Capture explicit values at registration and resolve noxfile defaults when the session runs.
    overrides: dict[str, Any] = {
        key: value if isinstance(value, bool) else tuple(value)
        for key, value in uv_kwargs.items()
        if value is not None
    }

    @functools.wraps(function)
    def wrapper(s: nox.Session, *_args: Any, **_kwargs: Any) -> None:
        config = replace(options, **overrides) if s.venv_backend == "uv" else _Options(**overrides)
        if config.uv_packages and config.uv_all_packages:
            raise s.error("uv_packages and uv_all_packages are mututally exclusive")

        sync_cmd, extended_cmd = _sync_command(config)
        if s.venv_backend == "uv":
            s.env["UV_PROJECT_ENVIRONMENT"] = s.virtualenv.location

            # UV called from Nox does not respect the Python version set in the Nox session.
            # We need to pass the Python version to UV explicitly.
            if s.python is not None:
                s.env["UV_PYTHON"] = s.virtualenv.location

            s.debug(
                f"UV_PYTHON={s.env['UV_PYTHON']} | "
                f"UV_PROJECT_ENVIRONMENT={s.env['UV_PROJECT_ENVIRONMENT']}"
            )
            s.run_install(*sync_cmd, *extended_cmd)
        elif s.venv_backend == "none":
            # Allow users to re-use an existing venv with `nox --no-venv`
            # (aka `--force-venv-backend none`).
            s.warn(
                "No venv_backend specified, reusing existing venv. "
                '"uv" specific parameters will be ignored.'
            )
        else:
            if len(extended_cmd) > 0:
                raise s.error(
                    'Using "uv" specific parameters is not allowed outside of a "uv" '
                    "venv_backend.\n"
                    f"Check the venv_backend, or the {extended_cmd} parameters."
                )

        function(nox.Session(s._runner), *_args, **_kwargs)

    return nox.session(  # type: ignore
        wrapper,
        python=python,
        reuse_venv=reuse_venv,
        name=name,
        venv_backend=venv_backend,
        venv_params=venv_params,
        tags=tags,
        default=default,
        requires=requires,
        **kwargs,
    )


def _sync_command(config: _Options) -> tuple[list[str], list[str]]:
    sync_cmd = ["uv", "sync", "--no-default-groups"]
    extended_cmd: list[str] = []

    if config.uv_sync_locked:
        sync_cmd.append("--locked")

    if config.uv_quiet:
        sync_cmd.append("--quiet")

    extended_cmd.extend(f"--group={group}" for group in config.uv_groups)
    extended_cmd.extend(f"--extra={extra}" for extra in config.uv_extras)
    extended_cmd.extend(f"--only-group={group}" for group in config.uv_only_groups)

    if config.uv_all_groups:
        extended_cmd.append("--all-groups")
        extended_cmd.extend(f"--no-group={group}" for group in config.uv_no_groups)

    if config.uv_all_extras:
        extended_cmd.append("--all-extras")
        extended_cmd.extend(f"--no-extra={extra}" for extra in config.uv_no_extras)

    if config.uv_no_install_project:
        extended_cmd.append("--no-install-project")

    extended_cmd.extend(f"--package={package}" for package in config.uv_packages)

    if config.uv_all_packages:
        extended_cmd.append("--all-packages")

    return sync_cmd, extended_cmd
