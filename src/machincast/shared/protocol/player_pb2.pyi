import datetime

from google.protobuf import timestamp_pb2 as _timestamp_pb2
from google.protobuf.internal import containers as _containers
from google.protobuf.internal import enum_type_wrapper as _enum_type_wrapper
from google.protobuf import descriptor as _descriptor
from google.protobuf import message as _message
from collections.abc import Iterable as _Iterable, Mapping as _Mapping
from typing import ClassVar as _ClassVar, Optional as _Optional, Union as _Union

DESCRIPTOR: _descriptor.FileDescriptor

class Interruption(int, metaclass=_enum_type_wrapper.EnumTypeWrapper):
    __slots__ = ()
    INTERRUPTION_UNSPECIFIED: _ClassVar[Interruption]
    INTERRUPTION_SOUND: _ClassVar[Interruption]
    INTERRUPTION_SEQUENCE: _ClassVar[Interruption]
    INTERRUPTION_EVENT: _ClassVar[Interruption]
    INTERRUPTION_RESTART_SOUND: _ClassVar[Interruption]
    INTERRUPTION_RESTART_EVENT: _ClassVar[Interruption]
    INTERRUPTION_RESTART_SEQUENCE: _ClassVar[Interruption]

class InsertionBlank(int, metaclass=_enum_type_wrapper.EnumTypeWrapper):
    __slots__ = ()
    INSERTION_BLANK_UNSPECIFIED: _ClassVar[InsertionBlank]
    INSERTION_BLANK_BEFORE: _ClassVar[InsertionBlank]
    INSERTION_BLANK_AFTER: _ClassVar[InsertionBlank]
    INSERTION_BLANK_BOTH: _ClassVar[InsertionBlank]

class Recede(int, metaclass=_enum_type_wrapper.EnumTypeWrapper):
    __slots__ = ()
    RECEDE_UNSPECIFIED: _ClassVar[Recede]
    RECEDE_ALWAYS: _ClassVar[Recede]
    RECEDE_UNLESS_EDITED: _ClassVar[Recede]
    RECEDE_NEVER: _ClassVar[Recede]

class Status(int, metaclass=_enum_type_wrapper.EnumTypeWrapper):
    __slots__ = ()
    STATUS_UNSPECIFIED: _ClassVar[Status]
    STATUS_PLAYING: _ClassVar[Status]
    STATUS_DEAD_AIR: _ClassVar[Status]
    STATUS_STOPPED: _ClassVar[Status]

class SoundType(int, metaclass=_enum_type_wrapper.EnumTypeWrapper):
    __slots__ = ()
    SOUND_TYPE_UNSPECIFIED: _ClassVar[SoundType]
    SOUND_TYPE_FILE: _ClassVar[SoundType]
    SOUND_TYPE_STREAM: _ClassVar[SoundType]

class Priority(int, metaclass=_enum_type_wrapper.EnumTypeWrapper):
    __slots__ = ()
    PRIORITY_UNSPECIFIED: _ClassVar[Priority]
    PRIORITY_FALLBACK: _ClassVar[Priority]
    PRIORITY_BACKGROUND_PROGRAMMING: _ClassVar[Priority]
    PRIORITY_SHOW: _ClassVar[Priority]
    PRIORITY_SPECIAL: _ClassVar[Priority]
    PRIORITY_BREAKING: _ClassVar[Priority]
INTERRUPTION_UNSPECIFIED: Interruption
INTERRUPTION_SOUND: Interruption
INTERRUPTION_SEQUENCE: Interruption
INTERRUPTION_EVENT: Interruption
INTERRUPTION_RESTART_SOUND: Interruption
INTERRUPTION_RESTART_EVENT: Interruption
INTERRUPTION_RESTART_SEQUENCE: Interruption
INSERTION_BLANK_UNSPECIFIED: InsertionBlank
INSERTION_BLANK_BEFORE: InsertionBlank
INSERTION_BLANK_AFTER: InsertionBlank
INSERTION_BLANK_BOTH: InsertionBlank
RECEDE_UNSPECIFIED: Recede
RECEDE_ALWAYS: Recede
RECEDE_UNLESS_EDITED: Recede
RECEDE_NEVER: Recede
STATUS_UNSPECIFIED: Status
STATUS_PLAYING: Status
STATUS_DEAD_AIR: Status
STATUS_STOPPED: Status
SOUND_TYPE_UNSPECIFIED: SoundType
SOUND_TYPE_FILE: SoundType
SOUND_TYPE_STREAM: SoundType
PRIORITY_UNSPECIFIED: Priority
PRIORITY_FALLBACK: Priority
PRIORITY_BACKGROUND_PROGRAMMING: Priority
PRIORITY_SHOW: Priority
PRIORITY_SPECIAL: Priority
PRIORITY_BREAKING: Priority

class Request(_message.Message):
    __slots__ = ("user", "id", "interrupt", "insert", "advance", "cut_by_fallback", "cut_by_feed", "reread_grid", "regenerate", "change_default_crossfades")
    USER_FIELD_NUMBER: _ClassVar[int]
    ID_FIELD_NUMBER: _ClassVar[int]
    INTERRUPT_FIELD_NUMBER: _ClassVar[int]
    INSERT_FIELD_NUMBER: _ClassVar[int]
    ADVANCE_FIELD_NUMBER: _ClassVar[int]
    CUT_BY_FALLBACK_FIELD_NUMBER: _ClassVar[int]
    CUT_BY_FEED_FIELD_NUMBER: _ClassVar[int]
    REREAD_GRID_FIELD_NUMBER: _ClassVar[int]
    REGENERATE_FIELD_NUMBER: _ClassVar[int]
    CHANGE_DEFAULT_CROSSFADES_FIELD_NUMBER: _ClassVar[int]
    user: str
    id: str
    interrupt: Interrupt
    insert: Insert
    advance: Advance
    cut_by_fallback: CutByFallback
    cut_by_feed: CutByFeed
    reread_grid: RereadGrid
    regenerate: Regenerate
    change_default_crossfades: ChangeDefaultCrossfades
    def __init__(self, user: _Optional[str] = ..., id: _Optional[str] = ..., interrupt: _Optional[_Union[Interrupt, _Mapping]] = ..., insert: _Optional[_Union[Insert, _Mapping]] = ..., advance: _Optional[_Union[Advance, _Mapping]] = ..., cut_by_fallback: _Optional[_Union[CutByFallback, _Mapping]] = ..., cut_by_feed: _Optional[_Union[CutByFeed, _Mapping]] = ..., reread_grid: _Optional[_Union[RereadGrid, _Mapping]] = ..., regenerate: _Optional[_Union[Regenerate, _Mapping]] = ..., change_default_crossfades: _Optional[_Union[ChangeDefaultCrossfades, _Mapping]] = ...) -> None: ...

class Interrupt(_message.Message):
    __slots__ = ("item",)
    ITEM_FIELD_NUMBER: _ClassVar[int]
    item: Interruption
    def __init__(self, item: _Optional[_Union[Interruption, str]] = ...) -> None: ...

class Insert(_message.Message):
    __slots__ = ("sequence_id", "bank_id", "sound_id", "blank")
    SEQUENCE_ID_FIELD_NUMBER: _ClassVar[int]
    BANK_ID_FIELD_NUMBER: _ClassVar[int]
    SOUND_ID_FIELD_NUMBER: _ClassVar[int]
    BLANK_FIELD_NUMBER: _ClassVar[int]
    sequence_id: int
    bank_id: int
    sound_id: int
    blank: InsertionBlank
    def __init__(self, sequence_id: _Optional[int] = ..., bank_id: _Optional[int] = ..., sound_id: _Optional[int] = ..., blank: _Optional[_Union[InsertionBlank, str]] = ...) -> None: ...

class Advance(_message.Message):
    __slots__ = ("event_id",)
    EVENT_ID_FIELD_NUMBER: _ClassVar[int]
    event_id: int
    def __init__(self, event_id: _Optional[int] = ...) -> None: ...

class CutByFallback(_message.Message):
    __slots__ = ("event_id",)
    EVENT_ID_FIELD_NUMBER: _ClassVar[int]
    event_id: int
    def __init__(self, event_id: _Optional[int] = ...) -> None: ...

class CutByFeed(_message.Message):
    __slots__ = ("feed_id",)
    FEED_ID_FIELD_NUMBER: _ClassVar[int]
    feed_id: int
    def __init__(self, feed_id: _Optional[int] = ...) -> None: ...

class RereadGrid(_message.Message):
    __slots__ = ()
    def __init__(self) -> None: ...

class Regenerate(_message.Message):
    __slots__ = ()
    def __init__(self) -> None: ...

class ChangeDefaultCrossfades(_message.Message):
    __slots__ = ("start_seconds", "end_seconds", "recede")
    START_SECONDS_FIELD_NUMBER: _ClassVar[int]
    END_SECONDS_FIELD_NUMBER: _ClassVar[int]
    RECEDE_FIELD_NUMBER: _ClassVar[int]
    start_seconds: float
    end_seconds: float
    recede: Recede
    def __init__(self, start_seconds: _Optional[float] = ..., end_seconds: _Optional[float] = ..., recede: _Optional[_Union[Recede, str]] = ...) -> None: ...

class Publication(_message.Message):
    __slots__ = ("state", "reply")
    STATE_FIELD_NUMBER: _ClassVar[int]
    REPLY_FIELD_NUMBER: _ClassVar[int]
    state: State
    reply: Reply
    def __init__(self, state: _Optional[_Union[State, _Mapping]] = ..., reply: _Optional[_Union[Reply, _Mapping]] = ...) -> None: ...

class Reply(_message.Message):
    __slots__ = ("request_id", "done", "reason")
    REQUEST_ID_FIELD_NUMBER: _ClassVar[int]
    DONE_FIELD_NUMBER: _ClassVar[int]
    REASON_FIELD_NUMBER: _ClassVar[int]
    request_id: str
    done: bool
    reason: str
    def __init__(self, request_id: _Optional[str] = ..., done: _Optional[bool] = ..., reason: _Optional[str] = ...) -> None: ...

class State(_message.Message):
    __slots__ = ("published_at", "status", "current", "outgoing", "blank_until", "next", "upcoming", "next_event", "grid_reread_at")
    PUBLISHED_AT_FIELD_NUMBER: _ClassVar[int]
    STATUS_FIELD_NUMBER: _ClassVar[int]
    CURRENT_FIELD_NUMBER: _ClassVar[int]
    OUTGOING_FIELD_NUMBER: _ClassVar[int]
    BLANK_UNTIL_FIELD_NUMBER: _ClassVar[int]
    NEXT_FIELD_NUMBER: _ClassVar[int]
    UPCOMING_FIELD_NUMBER: _ClassVar[int]
    NEXT_EVENT_FIELD_NUMBER: _ClassVar[int]
    GRID_REREAD_AT_FIELD_NUMBER: _ClassVar[int]
    published_at: _timestamp_pb2.Timestamp
    status: Status
    current: PlayingSound
    outgoing: PlayingSound
    blank_until: _timestamp_pb2.Timestamp
    next: PlannedSound
    upcoming: _containers.RepeatedCompositeFieldContainer[PlannedSound]
    next_event: Occurrence
    grid_reread_at: _timestamp_pb2.Timestamp
    def __init__(self, published_at: _Optional[_Union[datetime.datetime, _timestamp_pb2.Timestamp, _Mapping]] = ..., status: _Optional[_Union[Status, str]] = ..., current: _Optional[_Union[PlayingSound, _Mapping]] = ..., outgoing: _Optional[_Union[PlayingSound, _Mapping]] = ..., blank_until: _Optional[_Union[datetime.datetime, _timestamp_pb2.Timestamp, _Mapping]] = ..., next: _Optional[_Union[PlannedSound, _Mapping]] = ..., upcoming: _Optional[_Iterable[_Union[PlannedSound, _Mapping]]] = ..., next_event: _Optional[_Union[Occurrence, _Mapping]] = ..., grid_reread_at: _Optional[_Union[datetime.datetime, _timestamp_pb2.Timestamp, _Mapping]] = ...) -> None: ...

class PlayingSound(_message.Message):
    __slots__ = ("sound", "start", "estimated_end", "position_seconds", "progress", "buffer", "cut_by")
    SOUND_FIELD_NUMBER: _ClassVar[int]
    START_FIELD_NUMBER: _ClassVar[int]
    ESTIMATED_END_FIELD_NUMBER: _ClassVar[int]
    POSITION_SECONDS_FIELD_NUMBER: _ClassVar[int]
    PROGRESS_FIELD_NUMBER: _ClassVar[int]
    BUFFER_FIELD_NUMBER: _ClassVar[int]
    CUT_BY_FIELD_NUMBER: _ClassVar[int]
    sound: Sound
    start: _timestamp_pb2.Timestamp
    estimated_end: _timestamp_pb2.Timestamp
    position_seconds: float
    progress: float
    buffer: Buffer
    cut_by: Reference
    def __init__(self, sound: _Optional[_Union[Sound, _Mapping]] = ..., start: _Optional[_Union[datetime.datetime, _timestamp_pb2.Timestamp, _Mapping]] = ..., estimated_end: _Optional[_Union[datetime.datetime, _timestamp_pb2.Timestamp, _Mapping]] = ..., position_seconds: _Optional[float] = ..., progress: _Optional[float] = ..., buffer: _Optional[_Union[Buffer, _Mapping]] = ..., cut_by: _Optional[_Union[Reference, _Mapping]] = ...) -> None: ...

class PlannedSound(_message.Message):
    __slots__ = ("sound", "estimated_start", "estimated_end", "healthy", "blank_before_seconds")
    SOUND_FIELD_NUMBER: _ClassVar[int]
    ESTIMATED_START_FIELD_NUMBER: _ClassVar[int]
    ESTIMATED_END_FIELD_NUMBER: _ClassVar[int]
    HEALTHY_FIELD_NUMBER: _ClassVar[int]
    BLANK_BEFORE_SECONDS_FIELD_NUMBER: _ClassVar[int]
    sound: Sound
    estimated_start: _timestamp_pb2.Timestamp
    estimated_end: _timestamp_pb2.Timestamp
    healthy: bool
    blank_before_seconds: float
    def __init__(self, sound: _Optional[_Union[Sound, _Mapping]] = ..., estimated_start: _Optional[_Union[datetime.datetime, _timestamp_pb2.Timestamp, _Mapping]] = ..., estimated_end: _Optional[_Union[datetime.datetime, _timestamp_pb2.Timestamp, _Mapping]] = ..., healthy: _Optional[bool] = ..., blank_before_seconds: _Optional[float] = ...) -> None: ...

class Sound(_message.Message):
    __slots__ = ("id", "type", "artist", "title", "public_text", "location", "duration_seconds", "event", "lender", "sequence", "bank")
    ID_FIELD_NUMBER: _ClassVar[int]
    TYPE_FIELD_NUMBER: _ClassVar[int]
    ARTIST_FIELD_NUMBER: _ClassVar[int]
    TITLE_FIELD_NUMBER: _ClassVar[int]
    PUBLIC_TEXT_FIELD_NUMBER: _ClassVar[int]
    LOCATION_FIELD_NUMBER: _ClassVar[int]
    DURATION_SECONDS_FIELD_NUMBER: _ClassVar[int]
    EVENT_FIELD_NUMBER: _ClassVar[int]
    LENDER_FIELD_NUMBER: _ClassVar[int]
    SEQUENCE_FIELD_NUMBER: _ClassVar[int]
    BANK_FIELD_NUMBER: _ClassVar[int]
    id: int
    type: SoundType
    artist: str
    title: str
    public_text: str
    location: str
    duration_seconds: float
    event: Occurrence
    lender: Reference
    sequence: Reference
    bank: Reference
    def __init__(self, id: _Optional[int] = ..., type: _Optional[_Union[SoundType, str]] = ..., artist: _Optional[str] = ..., title: _Optional[str] = ..., public_text: _Optional[str] = ..., location: _Optional[str] = ..., duration_seconds: _Optional[float] = ..., event: _Optional[_Union[Occurrence, _Mapping]] = ..., lender: _Optional[_Union[Reference, _Mapping]] = ..., sequence: _Optional[_Union[Reference, _Mapping]] = ..., bank: _Optional[_Union[Reference, _Mapping]] = ...) -> None: ...

class Buffer(_message.Message):
    __slots__ = ("level_seconds", "target_seconds")
    LEVEL_SECONDS_FIELD_NUMBER: _ClassVar[int]
    TARGET_SECONDS_FIELD_NUMBER: _ClassVar[int]
    level_seconds: float
    target_seconds: float
    def __init__(self, level_seconds: _Optional[float] = ..., target_seconds: _Optional[float] = ...) -> None: ...

class Reference(_message.Message):
    __slots__ = ("id", "name")
    ID_FIELD_NUMBER: _ClassVar[int]
    NAME_FIELD_NUMBER: _ClassVar[int]
    id: int
    name: str
    def __init__(self, id: _Optional[int] = ..., name: _Optional[str] = ...) -> None: ...

class Occurrence(_message.Message):
    __slots__ = ("id", "name", "priority", "wall_start", "wall_end")
    ID_FIELD_NUMBER: _ClassVar[int]
    NAME_FIELD_NUMBER: _ClassVar[int]
    PRIORITY_FIELD_NUMBER: _ClassVar[int]
    WALL_START_FIELD_NUMBER: _ClassVar[int]
    WALL_END_FIELD_NUMBER: _ClassVar[int]
    id: int
    name: str
    priority: Priority
    wall_start: str
    wall_end: str
    def __init__(self, id: _Optional[int] = ..., name: _Optional[str] = ..., priority: _Optional[_Union[Priority, str]] = ..., wall_start: _Optional[str] = ..., wall_end: _Optional[str] = ...) -> None: ...
