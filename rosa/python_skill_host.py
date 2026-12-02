"""Run the Cruzr Y1 Python Skills as a ROSA SkillHost process."""

from __future__ import annotations

import argparse
import asyncio
import logging
import os
import signal
from collections.abc import Sequence

from rosa.behavior.builtin import PYTHON_CONVEYOR_TO_FLOW_RACK_PACKAGE_ID
from rosa.behavior.builtin._direct_navigation import add_map_repository_bindings
from rosa.behavior.runtime import SkillHosting
from rosa.behavior.runtime.behavior_bindings import (
    add_behavior_bindings,
    add_skill_host_service_binding,
)
from rosa.hardware.chassis import Chassis
from rosa.hardware.runtime import add_hardware_bindings
from rosa.runtime import BindingCatalog, RosaRuntime, RuntimeConfig

_DEFAULT_PACKAGE_ID = PYTHON_CONVEYOR_TO_FLOW_RACK_PACKAGE_ID
_DEFAULT_SKILL_MODULE = "rosa.behavior.builtin.python_conveyor_to_flow_rack_skill"
_LOGGER = logging.getLogger("cruzr_y1.python_skill_host")


def _parser() -> argparse.ArgumentParser:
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
        default=os.environ.get("ROSA_SKILL_PACKAGE_ID", _DEFAULT_PACKAGE_ID),
        help=(
            "Single package ID published for all collected Skills. Start a "
            "separate Host process for another package ID."
        ),
    )
    parser.add_argument(
        "--skill-module",
        action="append",
        dest="skill_modules",
        help=(
            "Python module or package to collect. Repeat to add modules. "
            "Defaults to ROSA_SKILL_MODULES or the conveyor-to-flow-rack Skill."
        ),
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


def _skill_modules(configured: Sequence[str] | None) -> tuple[str, ...]:
    if configured:
        return tuple(configured)
    from_environment = os.environ.get("ROSA_SKILL_MODULES")
    if from_environment:
        modules = tuple(item.strip() for item in from_environment.split(","))
        if any(not module for module in modules):
            raise ValueError("ROSA_SKILL_MODULES contains an empty module name")
        return modules
    return (_DEFAULT_SKILL_MODULE,)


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
    return result.value


def _binding_catalog(args: argparse.Namespace) -> BindingCatalog:
    catalog = BindingCatalog()
    results = (
        add_behavior_bindings(catalog, args.behavior_instance),
        add_skill_host_service_binding(catalog, args.provider_id),
        add_hardware_bindings(catalog, {Chassis: None}),
        add_map_repository_bindings(catalog),
    )
    for result in results:
        if result.error is not None:
            raise RuntimeError(f"could not configure ROSA bindings: {result.error.message}")
    return catalog


async def _run(args: argparse.Namespace) -> None:
    runtime = RosaRuntime(_runtime_config(args), _binding_catalog(args))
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
            _skill_modules(args.skill_modules),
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

        skill_ids = [item.metadata.skill_id for item in hosting.package.definitions]
        _LOGGER.info(
            "Python SkillHost started: package_id=%s skills=%s",
            args.package_id,
            ",".join(skill_ids),
        )
        await stopping.wait()
    finally:
        if hosting is not None:
            closed = await hosting.close(cancel_running=True)
            if closed.error is not None:
                _LOGGER.error("could not close Python SkillHost: %s", closed.error.message)
        if opened:
            closed_runtime = await runtime.close()
            if closed_runtime.error is not None:
                _LOGGER.error("could not close ROSA Runtime: %s", closed_runtime.error.message)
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


def main() -> int:
    """Run the Python skill host command."""
    args = _parser().parse_args()
    logging.basicConfig(
        level=getattr(logging, args.log_level),
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    )
    try:
        asyncio.run(_run(args))
    except KeyboardInterrupt:
        return 130
    except Exception:
        _LOGGER.exception("Python SkillHost process failed")
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
