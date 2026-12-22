# Architecture memo: global decoupling, ports and adapters

This memo lists all the peripheral dependencies of the MachinCast system and defines the target abstraction interfaces (ports) to allow the implementations (adapters) to be interchanged.

---

## 1. Abstraction of the file storage (`AudioStoragePort`)

### 1.1 Context and current limits
The code handles the paths of the local file system directly, through `pathlib.Path` and the `os` primitives. This organisation imposes:
* The required presence of the sound files on the hard disk of the local computer.
* The impossibility of hosting the sound banks on a distributed object storage or a remote share.
* The creation of real copies of audio files (`.flac`, `.aac`) while the tests run.

### 1.2 Definition of the `AudioStoragePort` port
The `AudioStoragePort` port abstracts the operations that handle the sound files:

```python
class AudioStoragePort(Protocol):
	def exists(self, location: str) -> bool: ...
	def open_read(self, location: str) -> BinaryIO: ...
	def get_size(self, location: str) -> int: ...
	def list_sounds(self, bank_prefix: str) -> Iterator[str]: ...
	def get_uri(self, location: str) -> str: ...
```

### 1.3 Planned adapters
* **`LocalStorageAdapter` (POSIX)**: reads the files in the local tree of the radio computer.
* **`S3StorageAdapter` (AWS S3 / MinIO / Ceph)**: plays and indexes the sounds directly from an S3-compatible bucket.
* **`InMemoryStorageAdapter` (tests)**: stores light binary streams in memory for validations without writing to disk.

---

## 2. Abstraction of the audio analysis and decoding (`AudioMetadataExtractorPort`)

### 2.1 Context
The indexer extracts the metadata (duration, artist/title tag, peak level, silences) by combining `libmagic` and GStreamer C analysis pipelines.

### 2.2 Definition of the port
```python
class AudioMetadataExtractorPort(Protocol):
	def inspect(self, sound_stream: BinaryIO) -> AudioMetadata: ...
	def detect_silences(self, sound_stream: BinaryIO, threshold_db: float) -> SilenceIntervals: ...
```

### 2.3 Adapters
* **`GstreamerExtractorAdapter`**: high-fidelity analysis in production.
* **`StaticMetadataStub`**: instantly returns predefined metadata during the unit tests.

---

## 3. Abstraction of the inter-process communication (`PlayerControlPort` and `PlayerStatePort`)

### 3.1 Context
The playout engine (`player`) and the graphical interface (`interface`) exchange commands and metadata through a physical Unix socket located in `/run/machincast/player.sock`.

### 3.2 Definition of the ports
* **`PlayerControlPort` (commands)**: passes on the orders of interruption, of moving forward in time and of reading the grid again.
* **`PlayerStatePort` (telemetry)**: broadcasts the on-air state (current title, time left, VU-meter level).

### 3.3 Adapters
* **`UnixSocketAdapter`**: standard multi-process IPC communication under Linux.
* **`DirectMemoryBusAdapter`**: communication through a synchronous queue in memory, for running together in a single process or in a test.

---

## 4. Abstraction of the on-air publications (`AirplayPublisherPort`)

### 4.1 Context
At each change of track, the `outputs.py` module writes the on-air files (`airplay.csv`, `playlist.pls`, `airplay.html`) directly on the local disk.

### 4.2 Definition of the port
```python
class AirplayPublisherPort(Protocol):
	def publish(self, play_info: PlayRecord) -> None: ...
```

### 4.3 Adapters
* **`LocalFilesPublisherAdapter`**: generation of the historical local files.
* **`WebhookPublisherAdapter`**: instant publication towards a web API or a remote server.
* **`InMemoryPublisherStub`** (`tests/doubles/publisher.py`): retention of the records in an in-memory list for assertions in the tests.

---

## 5. Abstraction of the system operations (`SystemOperationsPort`)

### 5.1 Context
The administration scripts call infrastructure commands directly (`pg_dump`, `systemctl`, `setfacl`).

### 5.2 Definition of the port
```python
class SystemOperationsPort(Protocol):
	def backup_database(self, destination: Path) -> None: ...
	def restore_database(self, source: Path) -> None: ...
	def get_service_status(self) -> ServiceStatus: ...
	def restart_service(self) -> None: ...
```

### 5.3 Adapters
* **`LinuxSystemAdapter`**: real execution of the system binaries on Ubuntu LTS.
* **`SystemOperationsStub`**: simulation of the return codes and logging of the calls for validation in continuous integration.

---

## 6. Global map of the hexagonal architecture

```
                         DRIVING PORTS (inbound)
           ┌──────────────────────────────────────────────────┐
           │  • Qt Desktop UI (PySide6)                       │
           │  • Machin CLI (bin/Machin)                       │
           │  • Intranet HTTPS / REST API                     │
           └────────────────────────┬─────────────────────────┘
                                    │
                                    ▼
┌────────────────────────────────────────────────────────────────────────┐
│                              DOMAIN CORE                               │
│                                                                        │
│   Rundown (scheduler) · Broadcast · Grid                               │
│   Event · Bank · Sound                                                 │
│   Fade & Transitions · Expiry (quotas & expiry)                        │
└───────────────────────────────────┬────────────────────────────────────┘
                                    │
                                    ▼
                         DRIVEN PORTS (outbound)
  ┌────────────────────────┬────────────────────────┬───────────────────┐
  │      Persistence       │       Broadcast        │      Storage      │
  ├────────────────────────┼────────────────────────┼───────────────────┤
  │ ScheduleRepository     │ AudioPort              │ AudioStoragePort  │
  │ SoundRepository        │ PlayerStatePort        │                   │
  │ AirplayRepository      │ AirplayPublisherPort   │                   │
  └────────────────────────┴────────────────────────┴───────────────────┘
```
