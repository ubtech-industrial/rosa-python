# Changelog

## [0.1.0-alpha.1]

### Added

- Add `hatchling`-based PEP 517 packaging for the `rosa` distribution (initial pre-release `0.1.0a1`), requiring Python 3.12, pinning `grpcio==1.59.0` and `protobuf==4.25.8`, and including a conda `environment.yml`.
- Add the `rosa` foundation module with shared value types, `Result`/`Failure` wrappers, reactive `EventStream`/`StateView` types, and process-level `init()`/`shutdown()`.
- Add the ROSA Runtime with `BindingCatalog` and broadcast policies, the `RosaRuntime` facade, `RuntimeConfig`/`RuntimeFailure`, service hosting contracts, and proxy lifecycle guards.
- Add the context and service resolution/registration layer, including `LazyServiceProxy`, `ServiceResolver`/`ServiceRegistrar` protocols, and service descriptor and locator types.
- Add generated service gRPC plumbing (`service.proto`, codec, and `RegistrationService`/`ServiceResolver` proxies and servicers) for Registry communication.
- Add geometry value types following ROS REP 103 with generated `geometry.proto` gRPC bindings and codec.
- Add the data subsystem with `Inbox`/`InboxService`, transfer types, and generated `data.proto` gRPC bindings.
- Add hardware APIs for camera, chassis, IMU, joint control, 2D lidar, and light identifiers, with generated `hardware.proto` gRPC bindings and entity facades.
- Add the Behavior model with skill lifecycle, context, and catalog types, `@skill` registration, workflow store and scheduler protocols, and the system `SkillScheduler`.
- Add generated Behavior gRPC plumbing (`behavior.proto`, `system.proto`, codecs, and proxies and servicers for skill registry, execution gateway, catalog, host, workflow, and scheduler services).
- Add the Python skill hosting runtime with behavior bindings, `BehaviorContext`, `SkillHostService`, `SkillHosting`, and `SkillPackage`/`SkillDefinition`.
- Add built-in Python skills (`LiftChildSkill`, `PythonConveyorToFlowRackSkill`), an async skill lifecycle bridge, direct navigation helpers, and the `MapRepository` client with generated map repository gRPC bindings.
- Add the `rosa.python_skill_host` CLI entry point for launching a Python SkillHost with argparse and environment configuration and signal-driven shutdown.
