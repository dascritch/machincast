"""Ce que reçoit toute fiche pour lire et écrire la base, interroger les plugins et faire choisir des éléments
(https://github.com/dascritch/machincast/issues/1159, machincast.interface.card)."""

from collections.abc import Sequence
from dataclasses import dataclass
from typing import Protocol

from PySide6.QtWidgets import QWidget

from machincast.interface.card_repository import CardRepository
from machincast.interface.deletion_repository import DeletionRepository
from machincast.interface.plugin_questions import AskPlugins, TellPlugins


class ChooseElements(Protocol):
	def __call__(
		self, parent: QWidget, category: str, remark: str, among: Sequence[int] | None = None, /, *, one: bool = False
	) -> list[int]:
		"""Fait choisir, au-dessus de parent, des éléments de ce genre déjà en base, avec cette remarque ; aucun si le
		choix est abandonné. among : les seuls proposés ; None, tous. one : un seul se choisit."""
		...


@dataclass(frozen=True)
class CardPorts:
	card: CardRepository
	deletion: DeletionRepository
	ask_plugins: AskPlugins
	tell_plugins: TellPlugins
	choose: ChooseElements
