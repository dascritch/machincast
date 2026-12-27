from google.protobuf import descriptor as _descriptor
from google.protobuf import message as _message
from typing import ClassVar as _ClassVar, Optional as _Optional

DESCRIPTOR: _descriptor.FileDescriptor

class Order(_message.Message):
    __slots__ = ("plugin", "content")
    PLUGIN_FIELD_NUMBER: _ClassVar[int]
    CONTENT_FIELD_NUMBER: _ClassVar[int]
    plugin: str
    content: str
    def __init__(self, plugin: _Optional[str] = ..., content: _Optional[str] = ...) -> None: ...

class Answer(_message.Message):
    __slots__ = ("content", "error")
    CONTENT_FIELD_NUMBER: _ClassVar[int]
    ERROR_FIELD_NUMBER: _ClassVar[int]
    content: str
    error: str
    def __init__(self, content: _Optional[str] = ..., error: _Optional[str] = ...) -> None: ...
