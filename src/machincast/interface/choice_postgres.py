"""Le choix d'éléments déjà en base, sur la connexion de l'interface (https://github.com/dascritch/machincast/issues/1159,
machincast.interface.choice)."""

from collections.abc import Sequence

import psycopg
from psycopg.rows import TupleRow
from PySide6.QtWidgets import QDialog, QWidget

from machincast.interface.card_ports import ChooseElements
from machincast.interface.choice import Choice
from machincast.interface.lists import BANKS, FEEDS, SEQUENCES, SOUNDS, Source, view_name
from machincast.interface.lists_postgres import create

Connection = psycopg.Connection[TupleRow]
SOURCES = {source.category: source for source in (SOUNDS, BANKS, SEQUENCES, FEEDS)}


def choice_of(
	connection: Connection,
	source: Source,
	remark: str = "",
	parent: QWidget | None = None,
	among: Sequence[int] | None = None,
	*,
	one: bool = False,
) -> Choice:
	"""La fenêtre du choix. among : les seuls éléments proposés ; None, tous. one : un seul se choisit."""
	list_ = create(source, connection, actions=False, view=f"choix-{view_name(source.views)}", among=among)
	return Choice(source, list_, remark, parent, one=one)


def choose(
	connection: Connection,
	parent: QWidget,
	category: str,
	remark: str = "",
	among: Sequence[int] | None = None,
	*,
	one: bool = False,
) -> list[int]:
	"""Les éléments choisis ; aucun si le choix est abandonné."""
	choice = choice_of(connection, SOURCES[category], remark, parent, among, one=one)
	if choice.exec() != QDialog.DialogCode.Accepted:
		return []
	return choice.selection()


def choosing(connection: Connection) -> ChooseElements:
	"""De quoi faire choisir des éléments à un écran, qui ne voit pas cette connexion."""

	def ask(
		parent: QWidget, category: str, remark: str, among: Sequence[int] | None = None, *, one: bool = False
	) -> list[int]:
		return choose(connection, parent, category, remark, among, one=one)

	return ask
