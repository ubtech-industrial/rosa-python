"""Generic process runner for hosting Python ROSA Skills as a SkillHost."""

from __future__ import annotations

import argparse
import asyncio
import logging
import os
import signal
from collections.abc import Callable, Sequence
from dataclasses import replace

from rosa.behavior.runtime import SkillHosting
from rosa.behavior.runtime.behavior_bindings import add_behavior_bindings
from rosa.runtime import (
    BindingCatalog,
    BindingFailure,
    LoggingClientInterceptor,
    LoggingServerInterceptor,
    Result,
    RosaRuntime,
    RuntimeConfig,
)

_LOGGER = logging.getLogger("rosa.python_skill_host")
ExtraBindingsHook = Callable[[BindingCatalog], Result[None, BindingFailure]]


def _parser(
    *,
    default_package_id: str | None = None,
    default_skill_modules: Sequence[str] = (),
) -> argparse.ArgumentParser:
    env_package_id = os.environ.get("ROSA_SKILL_PACKAGE_ID", default_package_id)
    parser = argparse.ArgumentParser(
        description="Start a Python ROSA SkillHost and register configured Skills."
    )
    parser.add_argument(
        "--provider-id",
        default=os.environ.get("ROSA_PROVIDER_ID"),
        required=not bool(os.environ.get("ROSA_PROVIDER_ID")),
        help="ROSA service provider identity (or ROSA_PROVIDER_ID).",
    )
    parser.add_argument(
        "--behavior-instance",
        default=os.environ.get("ROSA_BEHAVIOR_INSTANCE"),
        required=not bool(os.environ.get("ROSA_BEHAVIOR_INSTANCE")),
        help="C++ Behavior provider instance (or ROSA_BEHAVIOR_INSTANCE).",
    )
    parser.add_argument(
        "--package-id",
        default=env_package_id,
        required=not bool(env_package_id),
        help=(
            "Single package ID published for all collected Skills. Start a "
            "separate Host process for another package ID."
        ),
    )
    default_hint = (
        f"Defaults to ROSA_SKILL_MODULES or {', '.join(default_skill_modules)}."
        if default_skill_modules
        else "Required unless ROSA_SKILL_MODULES is set."
    )
    parser.add_argument(
        "--skill-module",
        action="append",
        dest="skill_modules",
        help=f"Python module or package to collect. Repeat to add modules. {default_hint}",
    )
    parser.add_argument(
        "--registry-config",
        default=os.environ.get("ROSA_REGISTRY_CONFIG"),
        help="ROSA TOML config path; defaults to /etc/robot/rosa/registry.toml.",
    )
    parser.add_argument(
        "--advertised-host",
        default=os.environ.get("ROSA_ADVERTISED_HOST"),
        help="Reachable local IPv4 address published for this Host.",
    )
    parser.add_argument(
        "--listen-host",
        default=os.environ.get("ROSA_LISTEN_HOST", "0.0.0.0"),
        help="Local interface used for gRPC services (default: 0.0.0.0).",
    )
    parser.add_argument(
        "--listen-port",
        type=int,
        default=int(os.environ.get("ROSA_LISTEN_PORT", "0")),
        help="Local gRPC port; zero asks the OS to choose one.",
    )
    parser.add_argument(
        "--rpc-timeout",
        type=float,
        default=float(os.environ.get("ROSA_RPC_TIMEOUT_SECONDS", "5")),
        help="Unary RPC timeout in seconds.",
    )
    parser.add_argument(
        "--log-level",
        default=os.environ.get("LOG_LEVEL", "INFO"),
        choices=("DEBUG", "INFO", "WARNING", "ERROR"),
    )
    return parser


def _skill_modules(
    configured: Sequence[str] | None,
    default_skill_modules: Sequence[str] = (),
) -> tuple[str, ...]:
    if configured:
        return tuple(configured)
    from_environment = os.environ.get("ROSA_SKILL_MODULES")
    if from_environment:
        modules = tuple(item.strip() for item in from_environment.split(","))
        if any(not module for module in modules):
            raise ValueError("ROSA_SKILL_MODULES contains an empty module name")
        return modules
    if default_skill_modules:
        return tuple(default_skill_modules)
    raise ValueError("at least one --skill-module or ROSA_SKILL_MODULES entry is required")


def _runtime_config(args: argparse.Namespace) -> RuntimeConfig:
    result = RuntimeConfig.from_system_config(
        provider_id=args.provider_id,
        advertised_host=args.advertised_host,
        path=args.registry_config,
        listen_host=args.listen_host,
        listen_port=args.listen_port,
        rpc_timeout_seconds=args.rpc_timeout,
    )
    if result.error is not None:
        raise RuntimeError(f"invalid ROSA Runtime configuration: {result.error.message}")
    assert result.value is not None
    return replace(
        result.value,
        client_interceptors=(LoggingClientInterceptor(caller_id=args.provider_id),),
        server_interceptors=(LoggingServerInterceptor(),),
    )


def _binding_catalog(
    args: argparse.Namespace,
    extra_bindings: ExtraBindingsHook | None = None,
) -> BindingCatalog:
    catalog = BindingCatalog()
    results = [
        add_behavior_bindings(catalog, args.behavior_instance),
    ]
    if extra_bindings is not None:
        results.append(extra_bindings(catalog))
    for result in results:
        if result.error is not None:
            raise RuntimeError(f"could not configure ROSA bindings: {result.error.message}")
    return catalog


async def run_skill_host(
    args: argparse.Namespace,
    *,
    default_skill_modules: Sequence[str] = (),
    extra_bindings: ExtraBindingsHook | None = None,
    logger: logging.Logger | None = None,
) -> None:
    """Open the Runtime, host collected Skills, and wait until termination."""
    log = logger or _LOGGER
    runtime = RosaRuntime(_runtime_config(args), _binding_catalog(args, extra_bindings))
    loop = asyncio.get_running_loop()
    stopping = _install_shutdown_handlers(loop)
    hosting: SkillHosting | None = None
    opened = False
    try:
        runtime_result = await runtime.open()
        if runtime_result.error is not None:
            raise RuntimeError(f"could not open ROSA Runtime: {runtime_result.error.message}")
        opened = True

        if stopping.is_set():
            return

        hosting_result = SkillHosting.from_modules(
            runtime,
            args.package_id,
            _skill_modules(args.skill_modules, default_skill_modules),
        )
        if hosting_result.error is not None:
            raise RuntimeError(f"could not collect Python Skills: {hosting_result.error.message}")
        hosting = hosting_result.value
        if hosting is None:
            raise RuntimeError("could not collect Python Skills: no SkillHost was returned")

        if stopping.is_set():
            return

        started = await hosting.start()
        if started.error is not None:
            raise RuntimeError(f"could not start Python SkillHost: {started.error.message}")

        skill_ids = [item.metadata.skill_ref.skill_id for item in hosting.package.definitions]
        log.info(
            "Python SkillHost started: package_id=%s skills=%s",
            args.package_id,
            ",".join(skill_ids),
        )
        stopping_task = asyncio.create_task(stopping.wait())
        session_lost_task = asyncio.create_task(hosting.wait_session_lost())
        try:
            done, pending = await asyncio.wait(
                (stopping_task, session_lost_task),
                return_when=asyncio.FIRST_COMPLETED,
            )
            for task in pending:
                task.cancel()
            await asyncio.gather(*pending, return_exceptions=True)
            if session_lost_task in done and not stopping.is_set():
                log.warning(
                    "Python SkillHost session lost (%s); exiting",
                    hosting.session_loss_reason or "session ended",
                )
        finally:
            for task in (stopping_task, session_lost_task):
                if not task.done():
                    task.cancel()
            await asyncio.gather(stopping_task, session_lost_task, return_exceptions=True)
    finally:
        if hosting is not None:
            closed = await hosting.close(cancel_running=True)
            if closed.error is not None:
                log.error("could not close Python SkillHost: %s", closed.error.message)
        if opened:
            closed_runtime = await runtime.close()
            if closed_runtime.error is not None:
                log.error("could not close ROSA Runtime: %s", closed_runtime.error.message)
        _remove_shutdown_handlers(loop)


_SHUTDOWN_SIGNALS = (signal.SIGINT, signal.SIGTERM)


def _install_shutdown_handlers(loop: asyncio.AbstractEventLoop) -> asyncio.Event:
    """Start observing termination before opening the Runtime or Host."""
    stopping = asyncio.Event()
    for signum in _SHUTDOWN_SIGNALS:
        try:
            loop.add_signal_handler(signum, stopping.set)
        except (NotImplementedError, RuntimeError):
            continue
    return stopping


def _remove_shutdown_handlers(loop: asyncio.AbstractEventLoop) -> None:
    """Restore the loop's default signal handling after orderly cleanup."""
    for signum in _SHUTDOWN_SIGNALS:
        try:
            loop.remove_signal_handler(signum)
        except (NotImplementedError, RuntimeError):
            continue


def main(
    *,
    argv: Sequence[str] | None = None,
    default_package_id: str | None = None,
    default_skill_modules: Sequence[str] = (),
    extra_bindings: ExtraBindingsHook | None = None,
    logger_name: str = "rosa.python_skill_host",
) -> int:
    """Run the Python SkillHost CLI."""
    args = _parser(
        default_package_id=default_package_id,
        default_skill_modules=default_skill_modules,
    ).parse_args(argv)
    logging.basicConfig(
        level=getattr(logging, args.log_level),
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    )
    logger = logging.getLogger(logger_name)
    try:
        asyncio.run(
            run_skill_host(
                args,
                default_skill_modules=default_skill_modules,
                extra_bindings=extra_bindings,
                logger=logger,
            )
        )
    except KeyboardInterrupt:
        return 130
    except Exception:
        logger.exception("Python SkillHost process failed")
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
