"""Les passages d'une simulation, tels que les donne son CSV : ceux que gardent les filtres de l'onglet Simulation, et ses
sorties réduites à eux (https://github.com/dascritch/machincast/issues/827)."""

import csv
import io
import re
from collections.abc import Mapping, Sequence
from datetime import datetime

from PySide6.QtCore import QModelIndex, QPersistentModelIndex
from PySide6.QtWidgets import QWidget

from machincast.interface.filters import Sieve
from machincast.interface.incidents import FilterWithoutAccents
from machincast.shared.log_levels import LEVELS
from machincast.shared.play_documents import Entry, pls, simulation_page

type Row = Mapping[str, str]
"""Une ligne du CSV, par colonne."""
AFTER = ("location", "event", "sequence", "bank")
"""Les colonnes de la page HTML, après l'artiste et le titre."""


class SimulatedPlays(FilterWithoutAccents):
	"""Les lignes de l'onglet que gardent le texte et les filtres."""

	def __init__(self, parent: QWidget) -> None:
		super().__init__(parent)
		self.rows: list[Row] = []
		"""Tous les passages, un par ligne du tableau."""
		self.sounds: Mapping[str, int] = {}
		"""L'identifiant de leurs sonores, par emplacement."""
		self._sieve = Sieve()

	def sift(self, text: str, sieve: Sieve) -> None:
		self._sieve = sieve
		self.apply_filter(text)

	def filterAcceptsRow(self, row: int, parent: QModelIndex | QPersistentModelIndex) -> bool:
		play = self.rows[row]
		values = {**play, "sound": self.sounds.get(play["location"])}
		return (self._sieve.keeps(values)) and (super().filterAcceptsRow(row, parent))

	def row(self, index: QModelIndex) -> Row:
		return self.rows[self.mapToSource(index).row()]

	def shown(self) -> list[Row]:
		"""Les passages montrés, dans leur ordre, celui de la simulation."""
		return [self.row(self.index(row, 0)) for row in range(self.rowCount())]

	def outputs(self, anomalies: Sequence[str], period: tuple[datetime, datetime]) -> Mapping[str, str]:
		"""Les sorties de Machin player, par extension, pour les seuls passages montrés."""
		shown = self.shown()
		told = [(_level(anomaly), anomaly) for anomaly in anomalies]
		return {
			".csv": _in_csv(list(self.rows[0]), shown),
			".pls": pls([_entry(row) for row in shown if row["location"] != ""]),
			".html": simulation_page([_cells(row) for row in shown], told, *period),
		}


def _public(row: Row) -> tuple[str, str]:
	"""L'artiste et le titre tels que la page publique les montre : masqués ou mis en forme, son texte public est à leur
	place (machincast.player.simulation.hide)."""
	if " – ".join(filter(None, (row["artist"], row["title"]))) == row["public_text"]:
		return row["artist"], row["title"]
	return "", row["public_text"]


def _entry(row: Row) -> Entry:
	hours, minutes, seconds = map(int, ((row["duration"]) or ("0:0:-1")).split(":"))
	return row["location"], " – ".join(filter(None, _public(row))), 3600 * hours + 60 * minutes + seconds


def _cells(row: Row) -> list[str]:
	"""Le début en entier, la fin sans sa date."""
	return [row["start"], row["end"].rpartition(" ")[2], *_public(row), *(row[column] for column in AFTER)]


def _level(anomaly: str) -> str:
	"""Le niveau d'une alerte ou d'un incident, que dit son texte, « 2026-10-21 09:00:00 : alerte : blanc… » : la page le
	montre en couleur."""
	return next((level for level, word in LEVELS.items() if re.search(rf"(^|: ){word}\s?: ", anomaly)), "")


def _in_csv(columns: Sequence[str], rows: Sequence[Row]) -> str:
	"""Avec la marque d'ordre des octets, qui laisse les tableurs reconnaître l'UTF-8."""
	buffer = io.StringIO("\ufeff", newline="")
	buffer.seek(0, io.SEEK_END)
	writer = csv.DictWriter(buffer, columns, delimiter=";", lineterminator="\r\n")
	writer.writeheader()
	writer.writerows(rows)
	return buffer.getvalue()
