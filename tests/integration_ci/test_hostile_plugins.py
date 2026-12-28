"""Un plugin qui se trompe, ou qui tarde, ne change ni l'antenne ni ce que reçoivent les autres
(https://github.com/dascritch/machincast/issues/1155).

Ces tests tournent en CI sans GStreamer, Qt ni PostgreSQL : l'ordonnanceur, le gain et les effets sont branchés sur leurs
ports, et chaque plugin hostile est une fonction abonnée au point.
"""

import logging
import sys
from collections.abc import Callable
from datetime import date, datetime, timedelta
from typing import Any
from zoneinfo import ZoneInfo

import pytest

from machincast.player import plugin_points
from machincast.player.airplay_repository import PlayStart
from machincast.player.plugin_answers import MAXIMUM_GAIN, MINIMUM_GAIN
from machincast.player.rundown import BEFORE_CHOICE, Choice, Item, Scheduler
from machincast.plugins.on_air import Candidate, SoundToPlay, WatchedBank
from machincast.plugins.points import BUDGET, SUBSTITUTIONS, Points
from machincast.randomness import create_randomness
from machincast.shared.grid import Event, Priority, Substitution, substitutions_of
from tests.doubles.airplay import InMemoryRepository as InMemoryAirplay
from tests.doubles.grid import InMemoryGrid
from tests.doubles.schedule import InMemoryRepository as InMemorySchedule
from tests.doubles.sound import InMemoryRepository as InMemorySounds

INSTANT = datetime(2026, 10, 14, 20, 0, 0, tzinfo=ZoneInfo("Europe/Paris"))
STATION = 7
IN_LIST, IN_BANK = 1, 2
"""Le sonore de la liste, et celui de la banque « Station »."""
type Answer = Callable[[Any], object]


class Antenna:
	"""Un fil musical d'un sonore, une banque que suit un plugin, et les points."""

	def __init__(self, points: Points) -> None:
		self.points = points
		self.schedule = InMemorySchedule()
		self.sounds = InMemorySounds()
		self.airplay = InMemoryAirplay()
		self.sounds.add_sound(IN_LIST, location="/a.flac", properties={"loudness": {"peak": -3.0}})
		self.sounds.add_sound(IN_BANK, location="/id.flac", bank=STATION)
		self.schedule.add_bank(STATION, "Station", {"essai": {"cible": -23}})
		self.schedule.set_duration(IN_LIST, timedelta(minutes=3))
		event = Event(
			id=1,
			name="Continue",
			priority=Priority.BACKGROUND_PROGRAMMING,
			start=None,
			end=None,
			days=frozenset(),
			modified_at=INSTANT,
		)
		self.schedule.add_event(event, items=[Item(id=1, position=1, sound=IN_LIST, bank=None)])
		self.schedule.set_event_properties(1, {"essai": True})
		self.scheduler = Scheduler(
			None,
			create_randomness(0),
			repository=self.schedule,
			sound_repository=self.sounds,
			airplay_repository=self.airplay,
			points=points,
		)

	def choice(self) -> Choice:
		decision = self.scheduler.decide(INSTANT, None)
		assert decision.play is not None
		return decision.play

	def gain(self) -> float:
		return plugin_points.sound_gain(self.sounds, self.schedule, self.points, self.choice())

	def effects(self) -> str | None:
		return plugin_points.sound_effects(self.sounds, self.schedule, self.points, self.choice(), stream=False)


@pytest.fixture
def points() -> Points:
	return Points()


@pytest.fixture
def antenna(points: Points) -> Antenna:
	return Antenna(points)


def answering(answer: object) -> Answer:
	return lambda _data: answer


def raising(error: BaseException) -> Answer:
	def fail(_data: Any) -> object:
		raise error

	return fail


def quitting(_data: Any) -> object:
	sys.exit(1)


class Samples:
	"""Un tableau de mesures, qui ne se compare pas et ne se montre pas, comme ceux des bibliothèques de calcul."""

	def __eq__(self, other: object) -> bool:
		raise ValueError("plusieurs valeurs")

	def __hash__(self) -> int:
		return 0

	def __repr__(self) -> str:
		raise ValueError("plusieurs valeurs")


WRONG: dict[str, Answer] = {
	"un tableau": answering(Samples()),
	"un texte": answering("fort"),
	"un booléen": answering(True),
	"une liste": answering([STATION]),
	"pas un nombre": answering(float("nan")),
	"l'infini": answering(float("-inf")),
	"une erreur": raising(RuntimeError("boum")),
	"l'arrêt du programme": quitting,
}


@pytest.mark.parametrize("answer", WRONG.values(), ids=WRONG.keys())
def test_une_reponse_fausse_laisse_le_gain_et_se_consigne(
	antenna: Antenna, caplog: pytest.LogCaptureFixture, answer: Answer
) -> None:
	antenna.points.subscribe("hostile", plugin_points.SOUND_GAIN, answer)
	assert antenna.gain() == 0.0
	assert ["hostile" in message for message in caplog.messages] == [True]


@pytest.mark.parametrize("answer", WRONG.values(), ids=WRONG.keys())
def test_le_gain_du_plugin_suivant_sapplique(antenna: Antenna, answer: Answer) -> None:
	antenna.points.subscribe("hostile", plugin_points.SOUND_GAIN, answer)
	antenna.points.subscribe("sage", plugin_points.SOUND_GAIN, answering(-4))
	assert antenna.gain() == -4.0


@pytest.mark.parametrize(("answer", "gain"), [(90, MAXIMUM_GAIN), (-900, MINIMUM_GAIN), (0, 0.0), (None, 0.0)])
def test_un_gain_reste_dans_ses_bornes(
	antenna: Antenna, caplog: pytest.LogCaptureFixture, answer: object, gain: float
) -> None:
	antenna.points.subscribe("hostile", plugin_points.SOUND_GAIN, answering(answer))
	assert antenna.gain() == gain
	assert caplog.messages == []


@pytest.mark.parametrize("answer", [answering(12), answering(["volume"]), raising(ValueError("boum")), quitting])
def test_des_effets_faux_laissent_ceux_des_autres(
	antenna: Antenna, caplog: pytest.LogCaptureFixture, answer: Answer
) -> None:
	antenna.points.subscribe("hostile", plugin_points.SOUND_EFFECTS, answer)
	assert antenna.effects() is None
	antenna.points.subscribe("sage", plugin_points.SOUND_EFFECTS, answering(" audiodynamic "))
	assert antenna.effects() == "audiodynamic"
	assert ["hostile" in message for message in caplog.messages] == [True, True]


@pytest.mark.parametrize(
	"answer",
	[*WRONG.values(), answering(0), answering(-1), answering(2**70), answering(999_999), answering(7.0)],
)
def test_une_banque_fausse_laisse_le_sonore_choisi(antenna: Antenna, answer: Answer) -> None:
	antenna.points.subscribe("hostile", BEFORE_CHOICE, answer)
	assert antenna.choice().sound == IN_LIST
	antenna.points.subscribe("sage", BEFORE_CHOICE, answering(STATION))
	assert antenna.choice().sound == IN_BANK


@pytest.mark.parametrize(("bank", "refused"), [(0, 1), (-1, 1), (2**70, 1), (999_999, 0), (None, 0)])
def test_un_identifiant_impossible_ne_va_pas_jusqu_a_la_base(
	antenna: Antenna, caplog: pytest.LogCaptureFixture, bank: object, refused: int
) -> None:
	"""PostgreSQL refuserait un identifiant trop grand par une erreur, qui arrêterait la diffusion."""
	antenna.points.subscribe("hostile", BEFORE_CHOICE, answering(bank))
	antenna.choice()
	assert len(caplog.messages) == refused


def test_un_plugin_ne_change_ni_le_candidat_ni_ce_que_recoit_le_suivant(antenna: Antenna) -> None:
	antenna.points.watch_banks(["Station", "Inconnue"])
	seen: list[Candidate] = []
	refused: list[str] = []

	def hostile(candidate: Any) -> None:
		for name, change in {
			"sound": lambda: setattr(candidate, "sound", 99),
			"banks": lambda: candidate.banks.clear(),
			"event_properties": lambda: candidate.event_properties.__setitem__("essai", False),
			"last_play": lambda: setattr(candidate.banks["Station"], "last_play", INSTANT),
		}.items():
			try:
				change()
			except (AttributeError, TypeError):
				refused.append(name)

	def noting(candidate: Candidate) -> None:
		seen.append(candidate)

	antenna.points.subscribe("hostile", BEFORE_CHOICE, hostile)
	antenna.points.subscribe("sage", BEFORE_CHOICE, noting)
	choice = antenna.choice()
	assert refused == ["sound", "banks", "event_properties", "last_play"]
	assert choice.sound == IN_LIST
	assert seen == [
		Candidate(
			instant=INSTANT,
			event=1,
			priority="background_programming",
			sound=IN_LIST,
			bank=None,
			sequence=None,
			duration=timedelta(minutes=3),
			event_properties={"essai": True},
			banks={"Station": WatchedBank(STATION, None)},
			forecast=False,
		)
	]


def test_le_dernier_passage_dune_banque_compte_les_passages_prevus(antenna: Antenna) -> None:
	antenna.points.watch_banks(["Station"])
	seen: list[Candidate] = []
	antenna.points.subscribe("sage", BEFORE_CHOICE, seen.append)
	antenna.airplay.begin_play(PlayStart(sound=IN_BANK, bank=STATION, event=1, item=None, instant=INSTANT))
	antenna.choice()
	assert seen[0].banks["Station"].last_play == INSTANT


def test_un_plugin_ne_change_pas_les_proprietes_du_sonore(antenna: Antenna) -> None:
	def hostile(sound: SoundToPlay) -> float:
		sound.properties["loudness"].clear()  # type: ignore[attr-defined]
		return 6.0

	antenna.points.subscribe("hostile", plugin_points.SOUND_GAIN, hostile)
	antenna.points.subscribe("sage", plugin_points.SOUND_GAIN, lambda sound: sound.properties["loudness"]["peak"])
	assert antenna.gain() == -3.0
	assert antenna.sounds.sound_properties(IN_LIST) == {"loudness": {"peak": -3.0}}


def test_un_plugin_lent_est_nomme_une_fois_jusqu_a_ce_qu_il_reponde_a_temps(caplog: pytest.LogCaptureFixture) -> None:
	"""Un chronomètre à la place de l'attente : chaque appel dure ce que dit la liste."""
	caplog.set_level(logging.WARNING)
	seconds = iter([0.0, BUDGET * 2, 0.0, BUDGET * 3, 0.0, BUDGET / 2, 0.0, BUDGET * 4])
	points = Points(chronometer=lambda: next(seconds))
	points.subscribe("lent", plugin_points.SOUND_GAIN, answering(-4))
	antenna = Antenna(points)
	assert [antenna.gain() for _call in range(4)] == [-4.0] * 4
	assert [("lent" in message, plugin_points.SOUND_GAIN in message) for message in caplog.messages] == [
		(True, True)
	] * 2
	assert "100 ms" in caplog.messages[0]


DAY = date(2026, 10, 14)
SHOW, GUEST = 1, 2
"""L'émission du créneau, et celle qu'un plugin peut faire jouer à sa place."""


def show(identifier: int) -> Event:
	return Event(
		id=identifier,
		name=f"Émission {identifier}",
		priority=Priority.SHOW,
		start=INSTANT,
		end=INSTANT + timedelta(hours=1),
		days=frozenset({DAY.weekday()}),
		modified_at=INSTANT,
		properties={"essai": {"invitée": GUEST}},
	)


def hiding_an_absent(_event: Event) -> frozenset[int]:
	"""Un événement effacé depuis : la grille n'y perd rien, mais demande au plugin ce qui joue le créneau."""
	return frozenset({99})


def playing_itself(_event: Event, _day: date) -> None:
	return None


def substituting(points: Points, plugin: str, **functions: Any) -> None:
	"""Abonne un plugin à la grille ; il ne substitue rien, hors de ces fonctions."""
	given = {"hidden": hiding_an_absent, "playing": playing_itself, **functions}
	points.subscribe(plugin, SUBSTITUTIONS, lambda _data: Substitution(**given))


def played(points: Points) -> list[tuple[int, int | None, bool]]:
	"""Chaque événement de la grille, ce qui joue son occurrence du jour, et si elle a lieu."""
	found = []
	for event in InMemoryGrid([show(SHOW), show(GUEST)], substitutions_of(points)).grid():
		player = None
		if (event.played_by is not None) and (event.played_by(DAY) is not None):
			player = GUEST
		found.append((event.id, player, (event.occurs is None) or (event.occurs(DAY))))
	return found


WRONG_IN_GRID: dict[str, Callable[..., object]] = {
	"un nombre à virgule": lambda *_given: 2.5,
	"un texte": lambda *_given: "demain",
	"une erreur": lambda *_given: {}["absente"],
	"l'arrêt du programme": lambda *_given: sys.exit(1),
}


@pytest.mark.parametrize("function", ["hidden", "playing", "occurs", "replaying"])
@pytest.mark.parametrize("answer", WRONG_IN_GRID.values(), ids=WRONG_IN_GRID.keys())
def test_une_fonction_fausse_laisse_la_grille_et_se_consigne_une_fois(
	points: Points, caplog: pytest.LogCaptureFixture, answer: Callable[..., object], function: str
) -> None:
	"""La diffusion lit la grille sans cesse : une exception l'arrêterait, une ligne par lecture noierait le journal."""
	substituting(points, "hostile", **{function: answer})
	assert [played(points) for _reading in range(3)] == [[(SHOW, None, True), (GUEST, None, True)]] * 3
	assert ["hostile" in message for message in caplog.messages] == [True]


@pytest.mark.parametrize("function", ["hidden", "playing", "occurs", "replaying"])
def test_la_substitution_du_plugin_suivant_sapplique(points: Points, function: str) -> None:
	substituting(points, "hostile", **{function: WRONG_IN_GRID["une erreur"]})
	guests = {SHOW: frozenset({GUEST})}
	substituting(
		points,
		"sage",
		hidden=lambda event: guests.get(event.id, frozenset()),
		playing=lambda _event, _day: GUEST,
	)
	assert played(points) == [(SHOW, GUEST, True)]


def test_un_plugin_ne_change_pas_les_proprietes_dun_evenement(points: Points) -> None:
	seen: list[object] = []

	def hostile(event: Any) -> frozenset[int]:
		event.properties["essai"].clear()
		return frozenset({GUEST})

	def noting(event: Event) -> frozenset[int]:
		seen.append(event.properties)
		return frozenset()

	substituting(points, "hostile", hidden=hostile)
	substituting(points, "sage", hidden=noting)
	assert [event for event, _player, _occurs in played(points)] == [SHOW, GUEST]
	assert seen == [{"essai": {"invitée": GUEST}}] * 2


def test_une_fonction_lente_est_nommee_une_fois(caplog: pytest.LogCaptureFixture) -> None:
	clock = iter(range(1000))
	points = Points(chronometer=lambda: float(next(clock)))
	points.subscribe("lent", SUBSTITUTIONS, lambda _data: Substitution(hiding_an_absent, playing_itself))
	caplog.clear()
	played(points)
	played(points)
	assert [("lent" in message, "1000 ms" in message) for message in caplog.messages] == [(True, True)]
