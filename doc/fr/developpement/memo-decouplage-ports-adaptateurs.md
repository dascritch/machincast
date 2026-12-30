# Mémo d'Architecture : Découplage Global, Ports et Adaptateurs

Ce mémo recense l'ensemble des dépendances périphériques du système MachinCast et définit les interfaces d'abstraction cibles (Ports) pour autoriser l'interchangeabilité des implémentations (Adaptateurs).

---

## 1. Abstraction du stockage des fichiers (`AudioStoragePort`)

### 1.1 Contexte et limites actuelles
Le code manipule directement les chemins du système de fichiers local via `pathlib.Path` et les primitives `os`. Cette organisation impose :
* La présence obligatoire des fichiers sonores sur le disque dur de la machine locale.
* L'impossibilité d'héberger les banques sonores sur un stockage objet distribué ou un partage distant.
* La création de copies réelles de fichiers audio (`.flac`, `.aac`) pendant l'exécution des tests.

### 1.2 Définition du Port `AudioStoragePort`
Le port `AudioStoragePort` abstrait les opérations de manipulation des fichiers sonores :

```python
class AudioStoragePort(Protocol):
	def exists(self, location: str) -> bool: ...
	def open_read(self, location: str) -> BinaryIO: ...
	def get_size(self, location: str) -> int: ...
	def list_sounds(self, bank_prefix: str) -> Iterator[str]: ...
	def get_uri(self, location: str) -> str: ...
```

### 1.3 Adaptateurs prévus
* **`LocalStorageAdapter` (POSIX)** : lit les fichiers sur l'arborescence locale du poste radio.
* **`S3StorageAdapter` (AWS S3 / MinIO / Ceph)** : diffuse et indexe les sonores directement depuis un bucket compatible S3.
* **`InMemoryStorageAdapter` (Tests)** : stocke des flux binaires légers en mémoire vive pour des validations sans écriture disque.

---

## 2. Abstraction de l'analyse et du décodage audio (`AudioMetadataExtractorPort`)

### 2.1 Contexte
L'indexeur extrait les métadonnées (durée, tag artiste/titre, niveau crête, silences) en combinant `libmagic` et des pipelines d'analyse C GStreamer.

### 2.2 Définition du Port
```python
class AudioMetadataExtractorPort(Protocol):
	def inspect(self, sound_stream: BinaryIO) -> AudioMetadata: ...
	def detect_silences(self, sound_stream: BinaryIO, threshold_db: float) -> SilenceIntervals: ...
```

### 2.3 Adaptateurs
* **`GstreamerExtractorAdapter`** : analyse haute fidélité en production.
* **`StaticMetadataStub`** : retourne instantanément des métadonnées prédéfinies pendant les tests unitaires.

---

## 3. Abstraction de la communication inter-processus (`PlayerControlPort` et `PlayerStatePort`)

### 3.1 Contexte
Le moteur de diffusion (`player`) et l'interface graphique (`interface`) s'échangent des commandes et des métadonnées via un socket Unix physique situé dans `/run/machincast/player.sock`.

### 3.2 Définition des Ports
* **`PlayerControlPort` (Commandes)** : transmet les ordres d'interruption, d'avance horaire et de relecture de grille.
* **`PlayerStatePort` (Télémétrie)** : diffuse l'état d'antenne (titre en cours, temps restant, niveau VU-mètre).

### 3.3 Adaptateurs
* **`UnixSocketAdapter`** : communication IPC multi-processus standard sous Linux.
* **`DirectMemoryBusAdapter`** : communication par file synchrone en mémoire vive pour l'exécution conjointe dans un processus unique ou en test.

---

## 4. Abstraction des publications d'antenne (`AirplayPublisherPort`)

### 4.1 Contexte
À chaque transition de morceau, le module `outputs.py` écrit directement les fichiers d'antenne (`airplay.csv`, `playlist.pls`, `airplay.html`) sur le disque local.

### 4.2 Définition du Port
```python
class AirplayPublisherPort(Protocol):
	def publish(self, play_info: PlayRecord) -> None: ...
```

### 4.3 Adaptateurs
* **`LocalFilesPublisherAdapter`** : génération des fichiers locaux historiques.
* **`WebhookPublisherAdapter`** : diffusion instantanée vers une API web ou un serveur distant.
* **`InMemoryPublisherStub`** (`tests/doubles/publisher.py`) : rétention des enregistrements dans une liste mémoire pour assertion dans les tests.

---

## 5. Abstraction des opérations système (`SystemOperationsPort`)

### 5.1 Contexte
Les scripts d'administration invoquent directement des commandes d'infrastructure (`pg_dump`, `systemctl`, `setfacl`).

### 5.2 Définition du Port
```python
class SystemOperationsPort(Protocol):
	def backup_database(self, destination: Path) -> None: ...
	def restore_database(self, source: Path) -> None: ...
	def get_service_status(self) -> ServiceStatus: ...
	def restart_service(self) -> None: ...
```

### 5.3 Adaptateurs
* **`LinuxSystemAdapter`** : exécution réelle des binaires système sur Ubuntu LTS.
* **`SystemOperationsStub`** : simulation des codes retour et journalisation des invocations pour validation en intégration continue.

---

## 6. Cartographie globale de l'Architecture Hexagonale

```
                         PORTS ENTRANTS (Driving)
           ┌──────────────────────────────────────────────────┐
           │  • Qt Desktop UI (PySide6)                       │
           │  • Machin CLI (bin/Machin)                       │
           │  • Intranet HTTPS / REST API                     │
           └────────────────────────┬─────────────────────────┘
                                    │
                                    ▼
┌────────────────────────────────────────────────────────────────────────┐
│                             CŒUR DOMAINE                               │
│                                                                        │
│   Rundown (Ordonnanceur) · Broadcast (Diffusion) · Grid (Grille)       │
│   Event (Événements) · Bank (Banques) · Sound (Sonores)                │
│   Fade & Transitions (Fondus) · Expiry (Quotas & Péremption)           │
└───────────────────────────────────┬────────────────────────────────────┘
                                    │
                                    ▼
                         PORTS SORTANTS (Driven)
  ┌────────────────────────┬────────────────────────┬───────────────────┐
  │      Persistance       │       Diffusion        │      Stockage     │
  ├────────────────────────┼────────────────────────┼───────────────────┤
  │ ScheduleRepository     │ AudioPort              │ AudioStoragePort  │
  │ SoundRepository        │ PlayerStatePort        │                   │
  │ AirplayRepository      │ AirplayPublisherPort   │                   │
  └────────────────────────┴────────────────────────┴───────────────────┘
```
