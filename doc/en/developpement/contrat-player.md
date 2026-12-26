# Contract of the exchanges with Machin player

The messages exchanged with `Machin player` are described in [protobuf](https://protobuf.dev/), in a single file: [`player.proto`](../../../src/machincast/shared/protocol/player.proto) ([#1087](https://github.com/dascritch/machincast/issues/1087)).
Each field carries its own comment there, in French: that file is the reference, and this page does not copy it.

**The state socket does not use this contract yet.** It carries the JSON lines of [§ 5.4](../spec/5-binaire-lecture.md#54-state-socket). Requests will move to it with [#1089](https://github.com/dascritch/machincast/issues/1089), the state and the replies with [#1090](https://github.com/dascritch/machincast/issues/1090).

## The messages

- **`Request`**: what a client asks `Machin player`. A request carries a single command: interrupt, insert, advance, cut, reread the grid or redo the draw.
- **`Publication`**: what `Machin player` sends, a state of the antenna (`State`) or the reply to a request (`Reply`).

Three conventions apply everywhere:

- an instant is a `Timestamp`; a wall-clock time of the grid is an ISO 8601 text without time zone, and its name starts with `wall_`;
- a duration is in seconds, and its name ends with `_seconds`;
- an absent `optional` field says that the value does not exist or is not known. `HasField("artist")` tells an unknown artist from an empty one.

## Using it

```python
from machincast.shared.protocol import player_pb2 as contract

request = contract.Request(advance=contract.Advance(event_id=12))
sent = request.SerializeToString()
received = contract.Request.FromString(sent)
received.WhichOneof("command")  # "advance"
```

`mypy --strict` refuses an unknown field, or a text in place of a number. At run time, protobuf refuses them too, when the message is built.

It does not check everything: a message without a command, or with an ordinary field left out, stays readable, and that field is zero or an empty text. The code that receives a message therefore checks what the value must be.

## Changing it

1. Edit `player.proto`, with a comment above each field and each value.
2. Generate the Python code again:

   ```bash
   python -m harness.player_contract
   ```

3. Put `player.proto`, `player_pb2.py` and `player_pb2.pyi` in the same commit.

The command needs `grpcio-tools`, which `./install.sh --dev` installs. Installing MachinCast only needs `protobuf`: the generated code is in the repository. The CI refuses a PR where it no longer matches the contract.

During an update, a new interface may talk to a `Machin player` that has not restarted yet. A change must therefore stay readable on both sides:

| Change | Compatible |
| --- | --- |
| Add a field, with a number never used before | Yes |
| Add a value to an enumeration | Yes, if the other side can ignore an unknown value |
| Remove a field | Yes, if its number and its name are reserved: `reserved 4; reserved "progress";` |
| Change the number or the type of a field | No |
| Give a field another meaning | No: add a field |

An incompatible change needs a new package, `machincast.player.v2`.
