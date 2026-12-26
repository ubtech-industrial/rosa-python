"""Shared reflective protobuf/domain codec runtime for generated Python adapters."""

from __future__ import annotations

import importlib
import math
from collections.abc import Iterable, Mapping
from enum import Enum
from typing import Any, Final, Literal, NamedTuple, TypeAlias, TypeVar, cast

from google.protobuf.descriptor import Descriptor, FieldDescriptor
from google.protobuf.message import Message
from google.protobuf.message_factory import GetMessageClass
from rosa import (
    CallError,
    Current,
    Discontinuity,
    Duration,
    Empty,
    ErrorInfo,
    EventFault,
    EventFrame,
    Faulted,
    Stale,
    StateSnapshot,
    Timestamp,
    Uptime,
    Value,
)

from ._transport_error import TransportError

# Static schema for the reflective wire boundary; business wrappers remain concrete.

TypeSpec: TypeAlias = (
    tuple[
        Literal[
            "bool", "str", "bytes", "float", "empty", "uptime", "timestamp", "duration", "generic"
        ]
    ]
    | tuple[Literal["int"], int, int]
    | tuple[Literal["named"], str]
    | tuple[Literal["list", "set", "option"], "TypeSpec"]
    | tuple[Literal["map"], "TypeSpec", "TypeSpec"]
)
FieldSpec: TypeAlias = tuple[str, TypeSpec]
DeclSpec: TypeAlias = (
    tuple[Literal["enum"]]
    | tuple[Literal["alias"], TypeSpec]
    | tuple[Literal["data"], list[FieldSpec]]
)
DeclarationSpec: TypeAlias = tuple[str, str, DeclSpec]


class MethodSpec(NamedTuple):
    request: str
    response: str
    parameters: tuple[FieldSpec, ...]
    success: FieldSpec | None
    is_result: bool
    frame: tuple[Literal["event", "state"], TypeSpec] | None


V = TypeVar("V")

# Helpers embedded into generated codec modules. No protobuf value escapes to Domain.


class CodecInvariantError(ValueError):
    """Raised when a generated wire/domain invariant is violated."""


_TEMPORAL_TYPES: Final = {"uptime": Uptime, "timestamp": Timestamp, "duration": Duration}


class ModuleCodec:
    """Binds one generated module's static schema tables to the shared codec engine."""

    def __init__(
        self,
        pb2: Any,
        decls: dict[str, DeclarationSpec],
        fields: dict[str, dict[str, FieldSpec]],
        reasons: dict[str, dict[str, str]],
        methods: dict[str, MethodSpec],
    ) -> None:
        self._pb2 = pb2
        self._decls = decls
        self._field_specs = fields
        self._reasons = reasons
        self._methods = methods

    def _canonical_set_key(self, value: Any, ty: TypeSpec) -> tuple[Any, ...]:
        """Return a deterministic key without requiring Domain values to be ordered."""
        ty = self._resolve(ty)
        if ty[0] == "named":
            spec = self._declaration(ty[1])[2]
            if spec[0] == "enum":
                return ("enum", int(value))
            if spec[0] == "data":
                return (
                    "data",
                    ty[1],
                    tuple(
                        self._canonical_set_key(getattr(value, name), field_ty)
                        for name, field_ty in spec[1]
                    ),
                )
        if ty[0] == "option":
            return (
                ("option", 0)
                if value is None
                else ("option", 1, self._canonical_set_key(value, ty[1]))
            )
        if ty[0] == "list" or ty[0] == "set":
            element = ty[1]
            values = [self._canonical_set_key(item, element) for item in value]
            return (ty[0], tuple(sorted(values) if ty[0] == "set" else values))
        if ty[0] == "map":
            return (
                "map",
                tuple(
                    sorted(
                        (self._canonical_set_key(key, ty[1]), self._canonical_set_key(item, ty[2]))
                        for key, item in value.items()
                    )
                ),
            )
        if ty[0] in ("uptime", "timestamp", "duration"):
            return (ty[0], value.ticks)
        if ty[0] == "empty":
            return ("empty",)
        if ty[0] == "float":
            number = float(self._checked(value, ty))
            if math.isnan(number):
                return ("float", 1, 0.0)
            return ("float", 0, 0.0 if number == 0.0 else number)
        if ty[0] in ("bool", "str", "bytes", "int"):
            return (ty[0], self._checked(value, ty))
        raise ValueError(f"no canonical set key for {ty!r}")

    def _class(self, identity: str) -> type[Any]:
        module, name, _ = self._declaration(identity)
        return getattr(importlib.import_module(module), name)

    def _resolve(self, ty: TypeSpec) -> TypeSpec:
        visited: set[str] = set()
        while ty[0] == "named":
            if ty[1] in visited:
                raise CodecInvariantError(f"alias cycle: {ty[1]}")
            visited.add(ty[1])
            spec = self._declaration(ty[1])[2]
            if spec[0] != "alias":
                break
            ty = spec[1]
        return ty

    def _message(self, descriptor: Descriptor | None) -> Message:
        if descriptor is None:
            raise CodecInvariantError("expected message descriptor")
        return GetMessageClass(descriptor)()

    def _checked(self, value: V, ty: TypeSpec) -> V:
        if ty[0] == "int":
            if type(value) is not int or not ty[1] <= value <= ty[2]:
                raise ValueError(f"integer outside [{ty[1]}, {ty[2]}]: {value!r}")
        elif ty[0] == "bool" and type(value) is not bool:
            raise TypeError("expected bool")
        elif ty[0] == "str" and not isinstance(value, str):
            raise TypeError("expected str")
        elif ty[0] == "bytes" and not isinstance(value, bytes):
            raise TypeError("expected bytes")
        elif ty[0] == "float" and (isinstance(value, bool) or not isinstance(value, (float, int))):
            raise TypeError("expected float")
        return value

    def _encode_atom(self, value: Any, ty: TypeSpec, descriptor: FieldDescriptor) -> Any:
        ty = self._resolve(ty)
        if ty[0] == "option":
            return self._encode_atom(value, ty[1], descriptor)
        if ty[0] in ("list", "set", "map"):
            wrapper = self._message(descriptor.message_type)
            self._write(wrapper, "value", value, ty)
            return wrapper
        if ty[0] == "named":
            spec = self._declaration(ty[1])[2]
            if spec[0] == "enum":
                if type(value) is not self._class(ty[1]):
                    raise TypeError(f"expected {ty[1]}")
                return int(value)
            if not isinstance(value, self._class(ty[1])):
                raise TypeError(f"expected {ty[1]}")
            message = self._message(descriptor.message_type)
            for field in self._descriptor(message).fields:
                domain_name, field_type = self._fields(message)[field.name]
                self._write(message, field.name, getattr(value, domain_name), field_type)
            return message
        if ty[0] == "error_info":
            if not isinstance(value, ErrorInfo):
                raise TypeError("expected ErrorInfo")
            return self._encode_failure(value, descriptor.message_type)
        if ty[0] == "empty":
            if not isinstance(value, Empty):
                raise TypeError("expected Empty")
            return self._message(descriptor.message_type)
        if ty[0] in ("uptime", "timestamp", "duration"):
            temporal_type = _TEMPORAL_TYPES[ty[0]]
            if not isinstance(value, temporal_type):
                raise TypeError(f"expected {temporal_type.__name__}")
            return value.ticks
        encoded = self._checked(value, ty)
        if (
            ty[0] == "float"
            and descriptor.type == FieldDescriptor.TYPE_FLOAT
            and math.isfinite(encoded)
            and abs(encoded) > 3.4028234663852886e38
        ):
            raise ValueError(f"float32 outside finite range: {value!r}")
        return encoded

    def _write(self, message: Message, name: str, value: object, ty: TypeSpec) -> None:
        ty = self._resolve(ty)
        if ty[0] == "option":
            if value is None:
                return
            ty = self._resolve(ty[1])
        descriptor = self._field(message, name)
        if descriptor.is_repeated:
            container = getattr(message, name)
            if ty[0] == "map":
                if not isinstance(value, Mapping):
                    raise TypeError("expected mapping")
                for key, item in value.items():
                    entry = container.add()
                    self._write(entry, "key", key, ty[1])
                    self._write(entry, "value", item, ty[2])
            elif ty[0] == "list" or ty[0] == "set":
                if ty[0] == "list" and not isinstance(value, list):
                    raise TypeError("expected list")
                if ty[0] == "set" and not isinstance(value, (set, frozenset)):
                    raise TypeError("expected set")
                items = cast(Iterable[object], value)
                element = ty[1]
                values = (
                    sorted(items, key=lambda item: self._canonical_set_key(item, element))
                    if ty[0] == "set"
                    else items
                )
                for item in values:
                    encoded = self._encode_atom(item, ty[1], descriptor)
                    if descriptor.message_type is not None:
                        container.add().CopyFrom(encoded)
                    else:
                        container.append(encoded)
            else:
                raise TypeError(f"expected collection for {name}")
            return
        encoded = self._encode_atom(value, ty, descriptor)
        if descriptor.message_type is not None:
            getattr(message, name).CopyFrom(encoded)
        else:
            setattr(message, name, encoded)

    def _decode_atom(self, value: Any, ty: TypeSpec, descriptor: FieldDescriptor) -> Any:
        ty = self._resolve(ty)
        if ty[0] == "option":
            return self._decode_atom(value, ty[1], descriptor)
        if ty[0] in ("list", "set", "map"):
            return self._read(value, "value", ty)
        if ty[0] == "named":
            spec = self._declaration(ty[1])[2]
            if spec[0] == "enum":
                cls = self._class(ty[1])
                try:
                    return cls(value)
                except (TypeError, ValueError) as error:
                    raise CodecInvariantError(
                        f"unknown enum value for {ty[1]}: {value!r}"
                    ) from error
            cls = self._class(ty[1])
            fields = self._fields(value)
            return cls(
                **{
                    domain_name: self._read(value, wire_name, field_type)
                    for wire_name, (domain_name, field_type) in fields.items()
                }
            )
        if ty[0] == "error_info":
            return self._decode_failure(value)
        if ty[0] == "empty":
            return Empty()
        if ty[0] in ("uptime", "timestamp", "duration"):
            temporal_type = _TEMPORAL_TYPES[ty[0]]
            try:
                return temporal_type(value)
            except (TypeError, ValueError, OverflowError) as error:
                raise CodecInvariantError(f"invalid {temporal_type.__name__}") from error
        return self._checked(value, ty)

    def _read(self, message: Message, name: str, ty: TypeSpec) -> Any:
        try:
            return self._read_field(message, name, ty)
        except (TypeError, ValueError) as error:
            raise CodecInvariantError(
                f"{self._descriptor(message).full_name}.{name}: {error}"
            ) from error

    def _read_field(self, message: Message, name: str, ty: TypeSpec) -> Any:
        ty = self._resolve(ty)
        descriptor = self._field(message, name)
        if ty[0] == "option":
            if not message.HasField(name):
                return None
            ty = self._resolve(ty[1])
        value = getattr(message, name)
        if descriptor.is_repeated:
            if ty[0] == "map":
                result = {}
                for index, entry in enumerate(value):
                    try:
                        key = self._read(entry, "key", ty[1])
                        if key in result:
                            raise CodecInvariantError("duplicate map key")
                        result[key] = self._read(entry, "value", ty[2])
                    except (TypeError, ValueError) as error:
                        raise CodecInvariantError(f"[{index}]: {error}") from error
                return result
            if ty[0] != "list" and ty[0] != "set":
                raise CodecInvariantError(f"noncollection metadata for repeated field {name}")
            element = ty[1]
            values = []
            for index, item in enumerate(value):
                try:
                    values.append(self._decode_atom(item, element, descriptor))
                except (TypeError, ValueError) as error:
                    raise CodecInvariantError(f"[{index}]: {error}") from error
            if ty[0] == "set":
                keys = [self._canonical_set_key(item, ty[1]) for item in values]
                if len(set(keys)) != len(values):
                    raise CodecInvariantError("duplicate set value")
                try:
                    return set(values)
                except TypeError as error:
                    raise CodecInvariantError(
                        "set element is not hashable in the Python Domain projection"
                    ) from error
            return values
        if descriptor.message_type is not None and not message.HasField(name):
            raise CodecInvariantError(f"missing message field {name}")
        return self._decode_atom(value, ty, descriptor)

    def _reason_class(self, domain: str) -> type[Enum]:
        return TransportError if domain == "TransportError" else self._class(domain)

    def _encode_failure(self, failure: ErrorInfo[Any], descriptor: Descriptor | None) -> Message:
        message = self._message(descriptor)
        wire: Any = message
        for field, domain in self._reason_fields(descriptor).items():
            if type(failure.reason) is self._reason_class(domain):
                setattr(message, field, failure.reason.value)
                wire.code = self._checked(failure.code, ("int", -2147483648, 2147483647))
                wire.message = self._checked(failure.message, ("str",))
                if failure.retry_after is not None:
                    wire.retry_after = failure.retry_after.ticks
                details = wire.details
                for key, value in sorted(failure.details.items()):
                    details.add(
                        key=self._checked(key, ("str",)), value=self._checked(value, ("str",))
                    )
                return message
        raise TypeError("undeclared failure reason")

    def _decode_failure(self, message: Message) -> ErrorInfo[Enum]:
        selected = message.WhichOneof("reason")
        if selected is None:
            raise CodecInvariantError("missing failure reason")
        domain = self._reason_fields(self._descriptor(message)).get(selected)
        if domain is None:
            raise CodecInvariantError(f"unknown failure reason: {selected}")
        try:
            reason = self._reason_class(domain)(getattr(message, selected))
        except ValueError as error:
            raise CodecInvariantError(f"invalid failure reason value for {selected}") from error
        wire: Any = message
        retry_after = Duration(wire.retry_after) if message.HasField("retry_after") else None
        if retry_after is not None and retry_after < Duration.ZERO:
            raise CodecInvariantError("negative retry_after")
        details: dict[str, str] = {}
        for entry in wire.details:
            if entry.key in details:
                raise CodecInvariantError("duplicate diagnostic detail")
            details[entry.key] = entry.value
        return ErrorInfo(
            reason,
            wire.code,
            wire.message,
            retry_after,
            details,
        )

    def _encode_request(self, name: str, values: tuple[object, ...]) -> Message:
        request, _, params, _, _, _ = self._method(name)
        if len(values) != len(params):
            raise TypeError(f"{name} expects {len(params)} arguments")
        message = self._new_message(request)
        for (field, ty), value in zip(params, values, strict=True):
            self._write(message, field, value, ty)
        return message

    def _decode_request(self, name: str, message: Message) -> tuple[object, ...]:
        method = self._method(name)
        self._expect_message(message, method.request, name)
        return tuple(self._read(message, field, ty) for field, ty in method.parameters)

    def _encode_response(self, name: str, value: object) -> Message:
        _, response, _, success, _, _ = self._method(name)
        message = self._new_message(response)
        if success is not None:
            field, ty = success
            self._write(message, field, value, ty)
        return message

    def _encode_failed_response(self, name: str, failure: ErrorInfo[Any]) -> Message:
        method = self._method(name)
        message = self._new_message(method.response)
        descriptor = self._field(message, "error").message_type
        wire: Any = message
        wire.error.CopyFrom(self._encode_failure(failure, descriptor))
        return message

    def _decode_response(self, name: str, message: Message) -> object:
        method = self._method(name)
        self._expect_message(message, method.response, name)
        _, _, _, success, is_result, _ = method
        if is_result and message.WhichOneof("result") == "error":
            wire: Any = message
            raise CallError(self._decode_failure(wire.error))
        if success is None:
            value = None
        else:
            field, ty = success
            if (
                is_result
                and message.WhichOneof("result") is None
                and self._resolve(ty)[0] != "option"
            ):
                raise CodecInvariantError("missing response result")
            value = self._read(message, field, ty)
        return value

    def _encode_completed(self, name: str) -> Message:
        message = self._new_message(self._method(name).response)
        wire: Any = message
        wire.completed.SetInParent()
        return message

    def _encode_notification(
        self, name: str, frame: EventFrame[Any, Any] | StateSnapshot[Any, Any]
    ) -> Message:
        method = self._method(name)
        if method.frame is None:
            raise CodecInvariantError(f"{name} is not a streaming method")
        kind, ty = method.frame
        message = self._new_message(method.response)
        wire: Any = message
        if kind == "event":
            if isinstance(frame, Value):
                self._write(message, "event", frame.value, ty)
            elif isinstance(frame, Discontinuity):
                wire.discontinuity.SetInParent()
            elif isinstance(frame, EventFault):
                descriptor = self._field(message, "fault").message_type
                wire.fault.CopyFrom(self._encode_failure(frame.fault, descriptor))
            else:
                raise TypeError("invalid event frame")
        elif isinstance(frame, Current):
            if self._resolve(ty)[0] == "option" and frame.value is None:
                self._field(message, "current_none")
                wire.current_none.SetInParent()
            else:
                self._write(message, "current", frame.value, ty)
        elif isinstance(frame, Faulted):
            descriptor = self._field(message, "faulted").message_type
            wire.faulted.CopyFrom(self._encode_failure(frame.fault, descriptor))
        elif isinstance(frame, Stale):
            stale = wire.stale
            stale.SetInParent()
            if self._resolve(ty)[0] == "option" and frame.last_value is None:
                self._field(stale, "last_none")
                stale.last_none.SetInParent()
            elif frame.last_value is not None:
                self._write(stale, "last", frame.last_value, ty)
            else:
                raise ValueError("non-Option stale state requires a last value")
            descriptor = self._field(stale, "fault").message_type
            stale.fault.CopyFrom(self._encode_failure(frame.fault, descriptor))
        else:
            raise TypeError("invalid state snapshot")
        return message

    def _none_marker(self, message: Message, name: str, option_value: bool) -> bool:
        field = self._descriptor(message).fields_by_name.get(name)
        if field is None:
            if option_value:
                raise CodecInvariantError(f"missing Option-state marker: {name}")
            return False
        if field.message_type is None or field.message_type.fields or not field.has_presence:
            raise CodecInvariantError(f"invalid Option-state marker: {name}")
        present = message.HasField(name)
        if present and not option_value:
            raise CodecInvariantError("None marker on non-Option state")
        return present

    def _decode_notification(
        self, name: str, message: Message
    ) -> EventFrame[Any, Any] | StateSnapshot[Any, Any] | None:
        frame = self._method(name).frame
        if frame is None:
            raise CodecInvariantError(f"{name} is not a streaming method")
        self._expect_message(message, self._method(name).response, name)
        kind, ty = frame
        selected = message.WhichOneof("notification" if kind == "event" else "snapshot")
        if selected is None:
            raise CodecInvariantError("missing notification")
        if selected == "completed":
            return None
        wire: Any = message
        if kind == "event":
            if selected == "discontinuity":
                return Discontinuity()
            if selected == "fault":
                return EventFault(self._decode_failure(wire.fault))
            return Value(self._read(message, selected, ty))
        option_value = self._resolve(ty)[0] == "option"
        self._none_marker(message, "current_none", option_value)
        if selected == "current":
            return Current(self._read(message, selected, ty))
        if selected == "current_none":
            return Current(None)
        if selected == "faulted":
            return Faulted(self._decode_failure(wire.faulted))
        if selected != "stale":
            raise CodecInvariantError(f"unknown state arm: {selected}")
        stale = wire.stale
        has_none = self._none_marker(stale, "last_none", option_value)
        has_last = stale.HasField("last")
        if has_last and has_none:
            raise CodecInvariantError("state carries both last and last_none")
        if not (has_last or has_none):
            raise CodecInvariantError("stale snapshot has no last value")
        last = self._read(stale, "last", ty) if has_last else None
        fault = (
            self._decode_failure(stale.fault)
            if "fault" in stale.DESCRIPTOR.fields_by_name and stale.HasField("fault")
            else None
        )
        if fault is None:
            raise CodecInvariantError("missing state fault")
        return Stale(last, fault)

    def _declaration(self, identity: str) -> DeclarationSpec:
        declaration = self._decls.get(identity)
        if declaration is None:
            raise CodecInvariantError(f"missing declaration metadata: {identity}")
        return declaration

    def _method(self, name: str) -> MethodSpec:
        method = self._methods.get(name)
        if method is None:
            raise CodecInvariantError(f"missing method metadata: {name}")
        return method

    def _field(self, message: Message, name: str) -> FieldDescriptor:
        field = self._descriptor(message).fields_by_name.get(name)
        if field is None:
            raise CodecInvariantError(f"missing field {self._descriptor(message).full_name}.{name}")
        return field

    def _fields(self, message: Message) -> dict[str, FieldSpec]:
        fields = self._field_specs.get(self._descriptor(message).name)
        if fields is None or set(fields) != set(self._descriptor(message).fields_by_name):
            raise CodecInvariantError(
                f"field metadata mismatch: {self._descriptor(message).full_name}"
            )
        return fields

    def _reason_fields(self, descriptor: Descriptor | None) -> dict[str, str]:
        if descriptor is None or descriptor.name not in self._reasons:
            raise CodecInvariantError(f"missing failure metadata: {descriptor}")
        return self._reasons[descriptor.name]

    def _new_message(self, name: str) -> Message:
        factory = getattr(self._pb2, name, None)
        if factory is None:
            raise CodecInvariantError(f"missing protobuf message: {name}")
        return cast(Message, factory())

    def _descriptor(self, message: Message) -> Descriptor:
        descriptor = message.DESCRIPTOR
        if descriptor is None:
            raise CodecInvariantError("protobuf message has no descriptor")
        return cast(Descriptor, descriptor)

    def _expect_message(self, message: Message, expected: str, method: str) -> None:
        reference = self._new_message(expected)
        if self._descriptor(message).full_name != self._descriptor(reference).full_name:
            raise CodecInvariantError(
                f"{method}: expected {self._descriptor(reference).full_name}, got {self._descriptor(message).full_name}"
            )
