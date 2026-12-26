# Changelog

## [0.2.0-alpha.1]

### Added

- Add the `rosa.remote` transport runtime for managed gRPC `Session` and `Server` instances, call context propagation, client and server interceptors with revocation, target resolution, routed dispatch, observation recovery and actionable transport errors. Use `CallContext` and `TransportError` from `rosa.remote`, and close sessions and servers explicitly.
- Add Python skill authoring and hosting through the `@skill` decorator, validated `SkillPackage` collection from modules, `BehaviorContext` registration, `SkillHostGateway` session management and `SkillHostService` execution handling. Declare skills with `@skill` or explicit `SkillPackage` definitions, use `add_behavior_bindings` and `SkillHostGateway` instead of `add_skill_host_service_binding`, and handle session-loss shutdown.

### Changed

- Raise the dependency floors: `grpcio` changes from 1.59.0 to 1.86.0 and `protobuf` from 4.25.8 to 7.36.2. Upgrade both before installing 0.2.0a1; environments pinned to the old versions are no longer matched.
- Reorganize core Foundation types and error exports. `rosa` exports `Duration`, `Timestamp`, `Empty`, `NoError`, `ErrorInfo` and `CallError`; `Uptime` subtraction now returns `Duration` instead of `int`; `DateTime` and `Issue` are no longer top-level exports. `Failure` and `Result` move to `rosa.runtime.result`, and `TransportError` moves to `rosa.remote`. Replace `DateTime` with `Timestamp`/`Duration` conversions, update imports and adapt `Uptime` subtraction to `Duration`.
- Rewrite event and state observation around typed frames, source, sink and store producers, and async-context subscriptions. Subscriptions no longer iterate a returned handle directly, and completion no longer arrives as a frame. Replace `Event` and `Snapshot` kind checks with typed frame matching, create producers with `from_source`, `EventEmitter` or `StateStore`, use async context subscriptions, and remove `StreamScope` and `from_producer` usage.
- Extend runtime configuration and binding integration for remote sessions and servers, interceptors, keepalive and recovery policies, generated remote bindings and Registry target resolution. Use `ServiceBinding.from_remote` for generated bindings, update custom proxy factories to accept one `Session`/channel argument, and note that `heartbeat_interval` now accepts `Duration | int`.
- Rework service discovery and registration around lazy per-call resolution, typed state and event observation forwarding, broadcast aggregation and managed remote servers. `aggregate_broadcast` now receives `list[tuple[bool, Any]]` outcomes instead of `list[Any]`. Use typed observation handles and explicit selectors or bindings, and remove reliance on internal helper names and generated `.proxy` wrappers.
- Replace `rosa.geometry` with the expanded `rosa.spatial` package covering 2D and 3D geometry, image buffers, optics, frame and timestamp values and the `StaticTransforms` service. Replace `rosa.geometry` imports with `rosa.spatial` equivalents, map `Point`, `Pose` and `Twist` to the new 2D, 3D and framed types, and bind `StaticTransforms` when used.
- Regenerate `rosa.hardware` camera, chassis, IMU, joint and 2D LiDAR contracts with renamed types and methods, direct return values and observation handles, and update entity facades and bindings. Entity facades now expose `camera_id` and `joint_id` as typed properties accessed without parentheses, and `disable` returns `None`. Replace old type and method names and `Result` unwrapping with the new descriptors, observation handles and `CallError`; add explicit entity bindings for entity facades.
- Expand behavior skill contracts with versioned skill metadata, pause and stop boundaries, e-stop outcomes, restore and checkpoint handling, resume intervention gates, child executions and root-only `SkillScheduler` control. `SkillLifecycle.on_pause(boundary)` and `on_stop(mode)` now return `None` or `Awaitable[None]`; `SkillHostService.report_progress` and other report methods return `None` instead of `Result`; `report_paused` now takes `SkillResumeReadiness`; pause and stop calls take `SkillPauseBoundary` or `SkillStopMode`, and `stop_child` returns `SkillStopOutcome`. Migrate old `SkillStatus`, `SkillState`, `EStopAction` and error enums and `Result`-returning lifecycle or control methods, move `SkillScheduler` imports to `rosa.behavior.skill_scheduler`, and handle `CallError` instead of `Result`.
- Redesign workflow store and scheduler contracts around single-skill workflows bound to exact skill versions, replacement updates, persisted recovery status and unified workflow errors; orchestrated workflow specs are removed. Rebuild workflow payloads with `CreateWorkflowRequest` and `ReplaceWorkflowRequest`, replace update calls with `replace_workflow`, remove orchestrated workflow usage, and adapt scheduler result and error handling.
- Move generated protobuf namespaces and wire schemas from `rosa.*.grpc` to `rosa.*.proto`, with updated contracts, new services and error trailers and a relocated generated package and type-marker layout. Existing `rosa.*.grpc` imports and old wire peers no longer work; regenerate bindings and wire messages and coordinate server and client upgrades.
- Switch generated contract methods across behavior, hardware, service and data modules from `Result`-wrapped returns to direct values, `None` or observation handles, with `CallError` for declared failures. Update call sites to catch `rosa.CallError` instead of inspecting `Result`, and consume `StateView` and `EventStream` handles for observations.

### Removed

- Remove the top-level `rosa.init` and `rosa.shutdown` wrappers. Use `from rosa.initialize import init, shutdown` and await each function; `rosa.initialize` is a module.
- Remove the top-level `NoIssue` export; use `NoError` for the error-free sentinel.
- Remove the Python `capture_frame` method and the `CaptureFrame` RPC; `capture_frames` now takes `stream_ids` and an explicit `timeout`.
- Remove legacy hardware service declarations, including `ImuSensorService` and `Lidar2DSensorService`; regenerate clients against the new hardware contracts.
- Remove legacy behavior protobuf declarations, including the `SkillExecutionGateway` and `SkillRegistry` services, the `ReportResumeIntervention` RPC and the `GetInFlightSkillExecution` RPC; regenerate clients and servers against the new contracts.
- Remove built-in skill implementations, the `MapRepository` service and its `FindMapByUuid` RPC, and the `rosa.behavior.system` namespace. `python_skill_host` is now a generic configurable `SkillHost` runner with no hardcoded conveyor package or hardware and map bindings. Move custom skills out of `rosa.behavior.builtin` usage, provide `--skill-module` and `--package-id` or `ROSA_SKILL_MODULES` and `ROSA_SKILL_PACKAGE_ID`, and use `extra_bindings` for custom services.
- Remove `rosa.proxy_lifecycle`. Closure is now enforced by `Session` and observation scopes, and closed sessions map to `CANCELED` failures. Remove `rosa.proxy_lifecycle` imports and handle `CallError(TransportError.CANCELED)` and closed observation subscriptions.

### Fixed

- Fix locator validation when a validator returns no result: return `RuntimeFailure.INVALID_ENDPOINT` instead of `RuntimeFailure.INTERNAL`.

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
