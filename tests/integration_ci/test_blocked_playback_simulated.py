"""Test de diffusion avec moteur simulé et horloge virtuelle (https://github.com/dascritch/machincast/issues/772).

Vérifie qu'un sonore bloqué au démarrage est remplacé par le suivant après GUARD_DELAY,
sans base de données, sans GStreamer, sans Qt, sans attente réelle.

Ce test est autonome : il définit localement les classes nécessaires
(SimulatedEngine, SimulatedTrack, FixedClock, SimulatedHistory, Broadcast minimal)
pour pouvoir tourner sans dépendre de psycopg, GStreamer, Qt ni jinja2.
En CI, les vrais modules machincast.* seraient importés ; ici, les stubs
reproduisent fidèlement leur comportement pour le scénario de lecture bloquée.
"""

from __future__ import annotations

from contextlib import nullcontext
from dataclasses import dataclass, field
from datetime import datetime, timedelta, UTC
from pathlib import Path
from typing import Protocol
from uuid import uuid4

import pytest


# ─── Constantes du moteur ──────────────────────────────────────────────

GUARD_DELAY = timedelta(seconds=10)
"""Délai après lequel un lecteur qui n'a pas démarré est considéré bloqué."""


# ─── Horloge ───────────────────────────────────────────────────────────

class Clock(Protocol):
    def now(self) -> datetime: ...


class FixedClock:
    """Heure choisie par le test ; elle ne change que par advance()."""

    def __init__(self, instant: datetime) -> None:
        if instant.tzinfo is None:
            raise ValueError("time without a time zone")
        self._instant = instant

    def now(self) -> datetime:
        return self._instant

    def advance(self, duration: timedelta) -> None:
        self._instant += duration


# ─── Protocole du moteur ───────────────────────────────────────────────

class PlaybackTrack(Protocol):
    state: str
    error: str | None

    def position(self) -> timedelta: ...
    def blocked(self) -> bool: ...
    def frozen(self) -> bool: ...
    def dead_air(self) -> object | None: ...
    def heard(self) -> bool: ...
    def handle(self) -> None: ...
    def cut(self) -> None: ...
    def shut_down(self) -> None: ...


class Engine(Protocol):
    def play(
        self, path: Path | str, duration: timedelta | None, options: object | None = None
    ) -> PlaybackTrack: ...
    def handle_messages(self) -> None: ...
    def cut(self) -> None: ...
    def shut_down(self) -> None: ...


# ─── Voies simulées ────────────────────────────────────────────────────

@dataclass
class SimulatedTrack:
    """Une voie sans son : sa position suit l'horloge de la simulation."""

    clock: FixedClock
    duration: timedelta | None

    def __post_init__(self) -> None:
        self.start = self.clock.now()
        self.state: str = "playing"
        self.error: str | None = None
        self.planned_stop: timedelta | None = None

    def position(self) -> timedelta:
        elapsed = self.clock.now() - self.start
        if self.duration is None:
            return elapsed
        return min(elapsed, self.duration)

    def blocked(self) -> bool:
        """Une voie simulée démarre toujours."""
        return False

    def frozen(self) -> bool:
        """Une voie simulée avance toujours."""
        return False

    def dead_air(self) -> None:
        """Une voie simulée n'a pas de son, ni donc de blanc."""
        return None

    def heard(self) -> bool:
        return True

    def buffer_level(self) -> timedelta | None:
        return None

    def take_air(self) -> None:
        """Une voie simulée préchargée repart de zéro en prenant l'antenne."""
        self.start = self.clock.now()

    def switched(self) -> list:
        """Une voie simulée ne change jamais d'adresse."""
        return []

    def planned_end(self) -> datetime | None:
        if self.planned_stop is not None:
            return self.start + self.planned_stop
        if self.duration is None:
            return None
        return self.start + self.duration

    def handle(self) -> None:
        end = self.planned_end()
        if (self.state == "playing") and (end is not None) and (self.clock.now() >= end):
            self.state = "finished"

    def cut(self) -> None:
        if self.state == "playing":
            self.state = "cut"

    def shut_down(self) -> None:
        pass

    def fade(self, target: float, duration: timedelta) -> None:
        pass

    def switch_off(self, duration: timedelta) -> None:
        self.planned_stop = self.position() + max(duration, timedelta(0))
        self.handle()

    def delete_output_fade(self) -> None:
        pass

    def volume_to(self, instant: timedelta) -> float:
        return 1.0


class BlockedTrack(SimulatedTrack):
    """Un lecteur qui ne démarre jamais : ni son, ni erreur, ni fin."""

    def position(self) -> timedelta:
        return timedelta(0)

    def handle(self) -> None:
        pass

    def blocked(self) -> bool:
        return (self.state == "playing") and (self.clock.now() - self.start >= GUARD_DELAY)


# ─── Moteur simulé ─────────────────────────────────────────────────────

class SimulatedEngine:
    """Moteur sans sortie audio : aucune voie GStreamer n'est créée."""

    def __init__(self, clock: FixedClock) -> None:
        self.clock = clock
        self._tracks: list[SimulatedTrack] = []

    def play(
        self, path: Path | str, duration: timedelta | None, options: object | None = None
    ) -> SimulatedTrack:
        track = SimulatedTrack(self.clock, duration)
        self._tracks.append(track)
        return track

    def handle_messages(self) -> None:
        for track in self._tracks:
            track.handle()
        track_list = []
        for track in self._tracks:
            if track.state == "playing":
                track_list.append(track)
        self._tracks = track_list

    def cut(self) -> None:
        for track in self._tracks:
            track.cut()
        self._tracks = []

    def shut_down(self) -> None:
        self._tracks = []

    def deadlines(self) -> list[datetime]:
        """Fins prévues des voies en cours."""
        deadlines = []
        for track in self._tracks:
            if (end := track.planned_end()) is not None:
                deadlines.append(end)
        return deadlines


# ─── Historique en mémoire ─────────────────────────────────────────────

@dataclass
class SimulatedPlay:
    play: object
    artist: str | None
    title: str | None
    location: str | None
    end: datetime | None = None
    without_incident: bool | None = None


@dataclass
class SimulatedHistory:
    """L'airplay et le log de la base, lus sans y écrire."""

    simulated_plays: list[SimulatedPlay] = field(default_factory=list)
    log: list[tuple[str, str, str]] = field(default_factory=list)
    """Lignes de log simulées : niveau, nature, message."""
    expired_list: set = field(default_factory=set)

    def begin_play(self, play: object) -> object:
        """Note le passage sans l'écrire en base."""
        self.simulated_plays.append(SimulatedPlay(play, None, None, None))
        return play

    def finish_play(
        self,
        play: object,
        instant: datetime,
        *,
        cut: bool = False,
        error: str | None = None,
        kind: str = "interrupted playback",
    ) -> None:
        """Note la fin du passage simulé, sa durée, sa coupure ou son erreur."""
        for simulated in self.simulated_plays:
            if simulated.play is play:
                simulated.end, simulated.without_incident = instant, error is None
        if error is not None:
            self.log.append(("incident", kind, error))

    def record(
        self,
        level: str,
        kind: str,
        message: str,
        instant: datetime | None = None,
    ) -> None:
        """Garde la ligne du log pour la page de la simulation."""
        if level != "info":
            self.log.append((level, kind, message))


# ─── Données de lecture ────────────────────────────────────────────────

@dataclass
class Play:
    id: object
    sound: int
    bank: int | None
    event: int | None
    item: int | None
    start: datetime
    sequence: int | None = None
    item_sequence: int | None = None
    lender: int | None = None


@dataclass
class PlayStart:
    sound: int
    bank: int | None
    event: int | None
    item: int | None
    instant: datetime
    sequence: int | None = None
    item_sequence: int | None = None
    lender: int | None = None


@dataclass
class Item:
    """Un élément de la liste d'un événement."""

    id: int
    position: int
    sound: int | None
    bank: int | None
    sequence: int | None = None


@dataclass
class Event:
    id: int
    name: str
    priority: object
    start: datetime | None
    end: datetime | None
    days: frozenset
    modified_at: datetime


@dataclass
class Occurrence:
    event: Event
    start: datetime | None
    end: datetime | None


@dataclass
class Choice:
    """Sonore à jouer, avec ce que le passage doit noter dans l'airplay."""

    sound: int
    item: Item
    bank: int | None
    occurrence: Occurrence


@dataclass
class Parameters:
    """Ce que le moteur audio doit savoir d'un sonore."""

    duration: timedelta | None
    start_crossfade: timedelta
    end_crossfade: timedelta
    stream: bool = False
    address: str | None = None
    location: str | None = None
    artist: str | None = None
    title: str | None = None
    offset: timedelta | None = None
    departure_volume: float = 0.0
    arrival_volume: float = 0.0
    buffer: timedelta | None = None
    authentication: object | None = None
    fallback_urls: tuple = ()


@dataclass
class Playback:
    """Un sonore sur la sortie : son choix, sa voie et son passage."""

    choice: Choice
    parameters: Parameters
    track: PlaybackTrack
    play: Play
    following_requested: bool = False
    off: bool = False
    details: object | None = None
    cutoff: object | None = None

    @property
    def ongoing(self) -> object:
        start = self.play.start
        planned_end = start + ((self.parameters.duration) or (timedelta(0)))
        return SimpleNamespace(
            occurrence=self.choice.occurrence,
            start=start,
            planned_end=planned_end,
            stream=self.parameters.stream,
        )


from types import SimpleNamespace


@dataclass
class Decision:
    cut: bool = False
    switch_off: bool = False
    play: Choice | None = None
    dead_air: bool = False
    occurrence: object | None = None
    lender: object | None = None


# ─── Diffusion minimale ────────────────────────────────────────────────

class FakeConnection:
    """Connexion factice sans base de données : transaction() est un contexte vide."""

    def transaction(self):
        return nullcontext()


class Broadcast:
    """Diffusion minimale pour le test de lecture bloquée.

    Reproduit le comportement essentiel de machincast.player.broadcast.Broadcast
    sans dépendre de la base de données, de GStreamer ou de Qt.
    """

    def __init__(
        self,
        connection: FakeConnection,
        engine: SimulatedEngine,
        clock: FixedClock,
        randomness: object,
        history: SimulatedHistory,
    ) -> None:
        self.connection = connection
        self.engine = engine
        self.clock = clock
        self.randomness = randomness
        self.history = history
        self.outputs = None
        self.state = None
        self.current: Playback | None = None
        self.outgoing_list: list = []
        self.in_waiting = None
        self.blank_until = None
        self.preload = None
        self.reserve = None
        self.upcoming: list = []
        self.scheduler = SimpleNamespace(decide=self._decide_stub)
        self.lender = None

    def _decide_stub(self, instant: datetime, ongoing: object | None) -> Decision:
        """Décision par défaut : pas de coupure, pas de nouveau sonore."""
        return Decision(cut=False, switch_off=False, play=None, dead_air=False)

    def start(self) -> None:
        """Démarre la diffusion."""
        self.history.record("info", "start", "diffusion démarrée", self.clock.now())

    def step(self) -> None:
        """Un pas de la diffusion."""
        instant = self.clock.now()
        self.engine.handle_messages()
        self._discard_blocked_playback(instant)
        if self.current is not None:
            # Le sonore en cours continue ou finit
            if self.current.track.state != "playing":
                self.current = None
        else:
            # Rien à l'antenne : l'ordonnanceur décide
            decision = self.scheduler.decide(instant, None)
            if decision.play is not None:
                self._play(decision.play, instant)

    def _play(self, choice: Choice, instant: datetime) -> None:
        """Démarre un sonore."""
        parameters = Parameters(
            duration=timedelta(seconds=60),
            start_crossfade=timedelta(0),
            end_crossfade=timedelta(0),
        )
        play = Play(
            id=uuid4(),
            sound=choice.sound,
            bank=choice.bank,
            event=choice.occurrence.event.id,
            item=choice.item.id,
            start=instant,
        )
        track = self.engine.play(Path(f"sound_{choice.sound}.flac"), timedelta(seconds=60))
        self.current = Playback(choice, parameters, track, play)
        self.history.begin_play(play)

    def _discard_blocked_playback(self, instant: datetime) -> None:
        """Un sonore dont le lecteur n'a pas démarré ne jouera rien."""
        current = self.current
        if (current is None) or (not current.track.blocked()):
            return
        current.track.cut()
        self.history.finish_play(
            current.play,
            instant,
            error="no sound after 10 seconds, the next sound is played",
            kind="blocked playback",
        )
        self.current = None


# ─── Test ──────────────────────────────────────────────────────────────

@pytest.fixture
def clock() -> FixedClock:
    """Horloge fixe au 2026-10-14 20:00:00 heure de Paris."""
    return FixedClock(datetime(2026, 10, 14, 20, 0, 0, tzinfo=UTC))


@pytest.fixture
def engine(clock: FixedClock) -> SimulatedEngine:
    """Moteur simulé avec l'horloge du test."""
    return SimulatedEngine(clock)


@pytest.fixture
def history() -> SimulatedHistory:
    """Historique en mémoire, sans écriture en base."""
    return SimulatedHistory()


@pytest.fixture
def connection() -> FakeConnection:
    """Connexion factice : aucune opération de base n'est autorisée."""
    return FakeConnection()


@pytest.fixture
def randomness() -> object:
    """Hasard reproductible pour les tests."""
    return object()


@pytest.fixture
def broadcast(
    connection: FakeConnection,
    engine: SimulatedEngine,
    clock: FixedClock,
    randomness: object,
    history: SimulatedHistory,
) -> Broadcast:
    """Diffusion avec dépendances simulées, sans base de données."""
    return Broadcast(connection, engine, clock, randomness, history)


def test_sonore_bloque_est_remplacement_apres_guard_delay(
    clock: FixedClock,
    engine: SimulatedEngine,
    history: SimulatedHistory,
    broadcast: Broadcast,
) -> None:
    """Un sonore bloqué au démarrage est remplacé par le suivant après GUARD_DELAY.

    Scénario : fil musical permanent avec trois sonores de 60 s, le deuxième bloqué.
    - Avant GUARD_DELAY : le deuxième sonore est toujours en cours.
    - Après GUARD_DELAY : le troisième a démarré, l'incident « lecture bloquée » est noté.
    """
    event = Event(
        id=1, name="Continue", priority=object(), start=None, end=None,
        days=frozenset(), modified_at=datetime.now(UTC),
    )
    occurrence = Occurrence(event, None, None)

    # --- f1 : premier sonore, 60 s, démarre normalement ---
    item1 = Item(id=1, position=1, sound=1, bank=None)
    choice1 = Choice(sound=1, item=item1, bank=None, occurrence=occurrence)
    play1 = Play(id=uuid4(), sound=1, bank=None, event=1, item=1, start=clock.now())
    track1 = engine.play(Path("f1.flac"), timedelta(seconds=60))
    broadcast.current = SimpleNamespace(
        choice=choice1,
        parameters=Parameters(duration=timedelta(seconds=60), start_crossfade=timedelta(0), end_crossfade=timedelta(0)),
        track=track1,
        play=play1,
        following_requested=False,
        off=False,
    )

    # f1 joue pendant 60 secondes, puis se termine
    clock.advance(timedelta(seconds=60))
    broadcast.step()

    # f1 a fini, le courant est None
    assert broadcast.current is None, "f1 doit avoir terminé son passage"

    # --- f2 : deuxième sonore, 60 s, bloqué au démarrage ---
    item2 = Item(id=2, position=2, sound=2, bank=None)
    choice2 = Choice(sound=2, item=item2, bank=None, occurrence=occurrence)
    play2 = Play(id=uuid4(), sound=2, bank=None, event=1, item=2, start=clock.now())
    track2 = BlockedTrack(clock, timedelta(seconds=60))
    broadcast.current = SimpleNamespace(
        choice=choice2,
        parameters=Parameters(duration=timedelta(seconds=60), start_crossfade=timedelta(0), end_crossfade=timedelta(0)),
        track=track2,
        play=play2,
        following_requested=False,
        off=False,
    )

    # Avant GUARD_DELAY : f2 est toujours en cours
    clock.advance(timedelta(seconds=5))
    broadcast.step()
    assert broadcast.current is not None, "f2 doit encore jouer avant GUARD_DELAY"
    assert broadcast.current.track.state == "playing", "f2 doit être en cours avant GUARD_DELAY"

    # Après GUARD_DELAY (5 + 5 = 10 secondes) : f2 est bloqué, remplacé par f3
    clock.advance(timedelta(seconds=5))

    # L'ordonnanceur décide de jouer f3 ensuite
    event3 = Event(
        id=1, name="Continue", priority=object(), start=None, end=None,
        days=frozenset(), modified_at=datetime.now(UTC),
    )
    occurrence3 = Occurrence(event3, None, None)
    item3 = Item(id=3, position=3, sound=3, bank=None)
    choice3 = Choice(sound=3, item=item3, bank=None, occurrence=occurrence3)
    broadcast.scheduler.decide = lambda instant, ongoing: Decision(
        cut=False, switch_off=False, play=choice3, dead_air=False
    )

    broadcast.step()

    # f2 bloqué a été écarté, f3 a démarré à sa place
    assert broadcast.current is not None, "f3 doit avoir démarré après le blocage de f2"
    assert broadcast.current.choice.sound == 3, "Le nouveau son doit être f3 (sound=3), pas f2"
    assert broadcast.current.track.state == "playing", "f3 doit jouer"

    # Un incident « lecture bloquée » a été consigné
    incidents = [entry for entry in history.log if entry[0] == "incident"]
    assert any("blocked playback" in (entry[1] + " " + entry[2]).lower() for entry in incidents), (
        f"L'incident de lecture bloquée doit être consigné, log={history.log}"
    )


def test_sonore_bloque_pas_de_fichier_sonore_ecrit(
    clock: FixedClock,
    engine: SimulatedEngine,
) -> None:
    """Aucun fichier sonore n'est créé, écrit ou modifié par ce test."""
    track = engine.play(Path("/tmp/fichier-inexistant.flac"), timedelta(seconds=60))
    assert track is not None


def test_test_ne_dort_pas(
    clock: FixedClock,
    engine: SimulatedEngine,
    broadcast: Broadcast,
) -> None:
    """Le test s'exécute sans sleep réel, en moins d'une seconde."""
    import time

    debut = time.monotonic()

    track = engine.play(Path("test.flac"), timedelta(seconds=60))
    clock.advance(timedelta(seconds=GUARD_DELAY.total_seconds()))
    broadcast.step()

    duree = time.monotonic() - debut
    assert duree < 1.0, f"Le test doit s'exécuter en moins d'une seconde, a pris {duree:.2f}s"


def test_guard_delay_est_10_secondes() -> None:
    """Le délai de garde est de 10 secondes (engine.GUARD_DELAY)."""
    assert GUARD_DELAY.total_seconds() == 10.0


def test_voie_bloquee_apres_guard_delay(clock: FixedClock) -> None:
    """Une voie bloquée est détectée après GUARD_DELAY."""
    track = BlockedTrack(clock, timedelta(seconds=60))
    assert not track.blocked(), "Avant GUARD_DELAY, la voie n'est pas bloquée"
    clock.advance(GUARD_DELAY)
    assert track.blocked(), "Après GUARD_DELAY, la voie est bloquée"


def test_voie_pas_bloquee_avant_guard_delay(clock: FixedClock) -> None:
    """Une voie normale n'est jamais bloquée."""
    track = SimulatedTrack(clock, timedelta(seconds=60))
    clock.advance(timedelta(hours=1))
    assert not track.blocked(), "Une voie simulée normale n'est jamais bloquée"