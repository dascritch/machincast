"""Scénarios du plugin « push_filesystem » (https://github.com/dascritch/machincast/issues/681). La fenêtre, les publications et
les envois sont ceux de « push », dont les étapes servent ici (push_steps)."""

import errno
import getpass
import os
import stat
from collections.abc import Iterator, Mapping
from dataclasses import dataclass, field
from pathlib import Path

import pytest
from machincast_push import model
from machincast_push.model import Destination
from machincast_push.rendering import Rendered
from machincast_push.transport import POINT, Outcome
from machincast_push_filesystem import disk
from machincast_push_filesystem.disk import Disk
from machincast_push_filesystem.shelf import Shelf
from machincast_push_filesystem.transport import FileSystem
from push_steps import Context, eventually, save_parameter
from pytest_bdd import given, parsers, scenarios, then, when

from conftest import PLUGIN
from machincast import created_files

scenarios(str(PLUGIN / "tests" / "features" / "push_filesystem.feature"))


@dataclass
class InMemoryShelf(Shelf):
	"""Les répertoires d'un poste, en mémoire."""

	directories: set[Path] = field(default_factory=set)
	forbidden: set[Path] = field(default_factory=set)
	mounted: set[Path] = field(default_factory=set)
	files: dict[Path, bytes] = field(default_factory=dict)

	def publish(self, directory: Path, files: Mapping[str, bytes]) -> None:
		if directory in self.forbidden:
			raise PermissionError(errno.EACCES, "Permission denied", str(directory))
		if directory not in self.directories:
			raise NotADirectoryError(directory)
		self.try_out(directory, files)

	def try_out(self, directory: Path, files: Mapping[str, bytes]) -> None:
		for name, content in files.items():
			self.files[directory / name] = content

	def on_network(self, directory: Path) -> bool:
		return directory in self.mounted


@dataclass
class Bench:
	shelf: InMemoryShelf
	transport: FileSystem
	destination: Destination | None = None
	outcome: Outcome | None = None


@given(parsers.parse("les répertoires du poste, en mémoire : « {directory} »"), target_fixture="bench")
def shelf(context: Context, directory: str) -> Bench:
	found = InMemoryShelf({Path(directory)})
	transport = FileSystem(found)
	context.points.subscribe("push_filesystem", POINT, lambda _data: transport)
	return Bench(found, transport)


def _store(context: Context, bench: Bench, name: str, own: dict[str, object]) -> None:
	bench.destination = Destination(name, transport="local", attempts=1, delay=0.0, settings={"local": own})
	save_parameter(context, model.DESTINATIONS, name, model.destination_public(bench.destination), {})


@given(parsers.parse("la destination « {name} », dans le répertoire « {directory} »"))
def in_directory(context: Context, bench: Bench, name: str, directory: str) -> None:
	_store(context, bench, name, {"directory": directory})


@given(parsers.parse("la destination « {name} », dans le partage réseau « {directory} »"))
def in_share(context: Context, bench: Bench, name: str, directory: str) -> None:
	_store(context, bench, name, {"directory": directory, "network": True})


@given(parsers.parse("la destination « {name} », sans répertoire"))
def without_directory(bench: Bench, name: str) -> None:
	bench.destination = Destination(name, transport="local")


@given(parsers.parse("le répertoire « {directory} » est interdit au compte"))
def forbidden(bench: Bench, directory: str) -> None:
	bench.shelf.forbidden.add(Path(directory))


@when(parsers.parse("le partage « {directory} » est monté"))
def mounts(bench: Bench, directory: str) -> None:
	bench.shelf.mounted.add(Path(directory))


@when(parsers.parse("la destination reçoit « {filename} »"))
def receives(bench: Bench, filename: str) -> None:
	assert bench.destination is not None
	bench.outcome = bench.transport.attempt(bench.destination, (Rendered(filename, "application/xml", b"<x/>"),))


@then(parsers.re(r"l'envoi (?P<fate>réussit|échoue), en disant « (?P<reason>.+?)(?: »)?$"))
def outcome(bench: Bench, fate: str, reason: str) -> None:
	assert bench.outcome is not None
	assert (bench.outcome.success, reason.strip() in bench.outcome.reason) == (fate == "réussit", True), bench.outcome


@then(parsers.parse("« {path} » contient bientôt « {text} »"))
def in_memory(bench: Bench, path: str, text: str) -> None:
	eventually(lambda: text in bench.shelf.files.get(Path(path), b"").decode(), f"{bench.shelf.files}")


@then(parsers.parse("« {filename} » est dans le répertoire d'essai de « {name} »"))
def in_trial(bench: Bench, filename: str, name: str) -> None:
	assert list(bench.shelf.files) == [Path("/tmp") / f"machincast-push-{getpass.getuser()}" / name / filename]


# ─── Le disque ─────────────────────────────────────────────


@dataclass
class Real:
	directory: Path
	disk: Disk = field(default_factory=Disk)
	error: OSError | None = None

	def publish(self, files: dict[str, bytes]) -> None:
		self.error = None
		try:
			self.disk.publish(self.directory, files)
		except OSError as error:
			self.error = error

	def contents(self) -> dict[str, str]:
		return {path.name: path.read_text(encoding="utf-8") for path in self.directory.iterdir()}


@pytest.fixture
def real(tmp_path: Path, created_files_list: Path, monkeypatch: pytest.MonkeyPatch) -> Iterator[Real]:
	monkeypatch.setattr(created_files, "LIST", created_files_list)
	directory = tmp_path / "site"
	directory.mkdir()
	umask = os.umask(0o022)
	yield Real(directory)
	os.umask(umask)


@given("un vrai répertoire")
def real_directory(real: Real) -> None:
	return


@given("le compte crée ses fichiers pour son seul groupe")
def service_umask(real: Real) -> None:
	os.umask(0o007)


@given(parsers.parse("il contient « {name} » : « {text} »"))
def already_there(real: Real, name: str, text: str) -> None:
	(real.directory / name).write_text(text, encoding="utf-8")


@given("le disque se remplit")
def full(real: Real, monkeypatch: pytest.MonkeyPatch) -> None:
	def refuse(_source: str, _target: Path) -> None:
		raise OSError(errno.ENOSPC, os.strerror(errno.ENOSPC))

	monkeypatch.setattr(disk.os, "replace", refuse)


@given("le compte n'a pas le droit d'y écrire")
def unwritable(real: Real, monkeypatch: pytest.MonkeyPatch) -> None:
	"""Vrai aussi pour root, qui joue parfois les tests."""

	def refuse(**_where: object) -> tuple[int, str]:
		raise PermissionError(errno.EACCES, os.strerror(errno.EACCES))

	monkeypatch.setattr(disk.tempfile, "mkstemp", refuse)


@given(parsers.re(r"j'y publie « (?P<name>[^»]+) » : « (?P<text>[^»]+) »$"))
@when(parsers.re(r"j'y publie « (?P<name>[^»]+) » : « (?P<text>[^»]+) »$"))
def publishes(real: Real, name: str, text: str) -> None:
	real.publish({name: text.encode()})


@when(parsers.re(r"j'y publie « (?P<first>[^»]+) » et « (?P<second>[^»]+) »$"))
def publishes_two(real: Real, first: str, second: str) -> None:
	real.publish({first: b"nouveau", second: b"nouveau"})


@then(parsers.parse("la publication est refusée, en disant « {text} »"))
def refused(real: Real, text: str) -> None:
	assert (real.error is not None) and (text in str(real.error)), real.error


@then(
	parsers.re(
		r"le répertoire ne contient que « (?P<name>[^»]+) » : « (?P<text>[^»]+) »(?P<readable>, lisible de tous)?$"
	)
)
def only(real: Real, name: str, text: str, readable: str | None) -> None:
	assert real.contents() == {name: text}
	if readable is not None:
		assert stat.S_IMODE((real.directory / name).stat().st_mode) == 0o644


@then("le répertoire est vide")
def nothing(real: Real) -> None:
	assert real.contents() == {}


@then(parsers.parse("« {name} » est dans la liste des fichiers de MachinCast"))
def in_list(real: Real, name: str) -> None:
	assert created_files.listed(real.directory / name)


@then(parsers.parse("« {name} » n'est pas dans la liste des fichiers de MachinCast"))
def not_in_list(real: Real, name: str) -> None:
	assert not created_files.listed(real.directory / name)


@given("les montages :")
def mount_table(real: Real, tmp_path: Path, datatable: list[list[str]]) -> None:
	table = tmp_path / "mounts"
	lines = []
	for point, kind in datatable[1:]:
		lines.append(f"appareil {point.replace(chr(92) * 2, chr(92))} {kind} rw 0 0\n")
	table.write_text("".join(lines), encoding="utf-8")
	real.disk = Disk(table)


@then(parsers.parse("« {directory} » est sur un partage réseau : {answer}"))
def on_network(real: Real, directory: str, answer: str) -> None:
	assert real.disk.on_network(Path(directory)) == (answer == "oui")
