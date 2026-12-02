# Generated from map_repository.proto with grpcio-tools 1.51.1; do not edit.
from google.protobuf.internal import containers as _containers
from google.protobuf import descriptor as _descriptor
from google.protobuf import message as _message
from typing import (
    ClassVar as _ClassVar,
    Iterable as _Iterable,
    Mapping as _Mapping,
    Optional as _Optional,
    Union as _Union,
)

DESCRIPTOR: _descriptor.FileDescriptor

class ConnectionNode(_message.Message):
    __slots__ = ["angle", "id"]
    ANGLE_FIELD_NUMBER: _ClassVar[int]
    ID_FIELD_NUMBER: _ClassVar[int]
    angle: float
    id: str
    def __init__(self, id: _Optional[str] = ..., angle: _Optional[float] = ...) -> None: ...

class LineSegment(_message.Message):
    __slots__ = ["end", "start"]
    END_FIELD_NUMBER: _ClassVar[int]
    START_FIELD_NUMBER: _ClassVar[int]
    end: Point
    start: Point
    def __init__(
        self,
        start: _Optional[_Union[Point, _Mapping]] = ...,
        end: _Optional[_Union[Point, _Mapping]] = ...,
    ) -> None: ...

class MapRepositoryFindMapByUuidRequest(_message.Message):
    __slots__ = ["uuid"]
    UUID_FIELD_NUMBER: _ClassVar[int]
    uuid: str
    def __init__(self, uuid: _Optional[str] = ...) -> None: ...

class MapRepositoryFindMapByUuidResponse(_message.Message):
    __slots__ = ["value"]
    VALUE_FIELD_NUMBER: _ClassVar[int]
    value: RobotMap
    def __init__(self, value: _Optional[_Union[RobotMap, _Mapping]] = ...) -> None: ...

class Marker(_message.Message):
    __slots__ = [
        "connected_nodes",
        "end_angle",
        "has_connection_data",
        "id",
        "is_clockwise",
        "is_entry_exit",
        "name",
        "position",
        "rotation",
        "start_angle",
        "type",
    ]
    CONNECTED_NODES_FIELD_NUMBER: _ClassVar[int]
    END_ANGLE_FIELD_NUMBER: _ClassVar[int]
    HAS_CONNECTION_DATA_FIELD_NUMBER: _ClassVar[int]
    ID_FIELD_NUMBER: _ClassVar[int]
    IS_CLOCKWISE_FIELD_NUMBER: _ClassVar[int]
    IS_ENTRY_EXIT_FIELD_NUMBER: _ClassVar[int]
    NAME_FIELD_NUMBER: _ClassVar[int]
    POSITION_FIELD_NUMBER: _ClassVar[int]
    ROTATION_FIELD_NUMBER: _ClassVar[int]
    START_ANGLE_FIELD_NUMBER: _ClassVar[int]
    TYPE_FIELD_NUMBER: _ClassVar[int]
    connected_nodes: _containers.RepeatedCompositeFieldContainer[ConnectionNode]
    end_angle: float
    has_connection_data: bool
    id: str
    is_clockwise: bool
    is_entry_exit: bool
    name: str
    position: Point
    rotation: float
    start_angle: float
    type: int
    def __init__(
        self,
        id: _Optional[str] = ...,
        type: _Optional[int] = ...,
        name: _Optional[str] = ...,
        position: _Optional[_Union[Point, _Mapping]] = ...,
        rotation: _Optional[float] = ...,
        start_angle: _Optional[float] = ...,
        end_angle: _Optional[float] = ...,
        is_clockwise: bool = ...,
        is_entry_exit: bool = ...,
        has_connection_data: bool = ...,
        connected_nodes: _Optional[_Iterable[_Union[ConnectionNode, _Mapping]]] = ...,
    ) -> None: ...

class Point(_message.Message):
    __slots__ = ["x", "y"]
    X_FIELD_NUMBER: _ClassVar[int]
    Y_FIELD_NUMBER: _ClassVar[int]
    x: float
    y: float
    def __init__(self, x: _Optional[float] = ..., y: _Optional[float] = ...) -> None: ...

class Polygon(_message.Message):
    __slots__ = ["points"]
    POINTS_FIELD_NUMBER: _ClassVar[int]
    points: _containers.RepeatedCompositeFieldContainer[Point]
    def __init__(self, points: _Optional[_Iterable[_Union[Point, _Mapping]]] = ...) -> None: ...

class RobotMap(_message.Message):
    __slots__ = [
        "base_map",
        "created_at",
        "h",
        "id",
        "markers",
        "name",
        "nogo_zones",
        "origin",
        "resolution",
        "thumbnail",
        "updated_at",
        "uuid",
        "virtual_walls",
        "w",
    ]
    BASE_MAP_FIELD_NUMBER: _ClassVar[int]
    CREATED_AT_FIELD_NUMBER: _ClassVar[int]
    H_FIELD_NUMBER: _ClassVar[int]
    ID_FIELD_NUMBER: _ClassVar[int]
    MARKERS_FIELD_NUMBER: _ClassVar[int]
    NAME_FIELD_NUMBER: _ClassVar[int]
    NOGO_ZONES_FIELD_NUMBER: _ClassVar[int]
    ORIGIN_FIELD_NUMBER: _ClassVar[int]
    RESOLUTION_FIELD_NUMBER: _ClassVar[int]
    THUMBNAIL_FIELD_NUMBER: _ClassVar[int]
    UPDATED_AT_FIELD_NUMBER: _ClassVar[int]
    UUID_FIELD_NUMBER: _ClassVar[int]
    VIRTUAL_WALLS_FIELD_NUMBER: _ClassVar[int]
    W_FIELD_NUMBER: _ClassVar[int]
    base_map: str
    created_at: int
    h: int
    id: str
    markers: _containers.RepeatedCompositeFieldContainer[Marker]
    name: str
    nogo_zones: _containers.RepeatedCompositeFieldContainer[Polygon]
    origin: Point
    resolution: float
    thumbnail: str
    updated_at: int
    uuid: str
    virtual_walls: _containers.RepeatedCompositeFieldContainer[LineSegment]
    w: int
    def __init__(
        self,
        id: _Optional[str] = ...,
        name: _Optional[str] = ...,
        uuid: _Optional[str] = ...,
        w: _Optional[int] = ...,
        h: _Optional[int] = ...,
        resolution: _Optional[float] = ...,
        origin: _Optional[_Union[Point, _Mapping]] = ...,
        base_map: _Optional[str] = ...,
        thumbnail: _Optional[str] = ...,
        markers: _Optional[_Iterable[_Union[Marker, _Mapping]]] = ...,
        virtual_walls: _Optional[_Iterable[_Union[LineSegment, _Mapping]]] = ...,
        nogo_zones: _Optional[_Iterable[_Union[Polygon, _Mapping]]] = ...,
        created_at: _Optional[int] = ...,
        updated_at: _Optional[int] = ...,
    ) -> None: ...
