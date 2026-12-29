"""Ce que reçoit toute fiche pour lire et écrire la base, interroger les plugins et faire choisir des éléments
(https://github.com/dascritch/machincast/issues/1159, machincast.interface.card)."""

from collections.abc import Callable
from dataclasses import dataclass

from PySide6.QtWidgets import QWidget

from machincast.interface.card_repository import CardRepository
from machincast.interface.deletion_repository import DeletionRepository
from machincast.interface.plugin_questions import AskPlugins, TellPlugins

type ChooseElements = Callable[[QWidget, str, str], list[int]]
"""Fait choisir, au-dessus de ce widget, des éléments de ce genre déjà en base, avec cette remarque ; aucun si le choix
est abandonné."""


@dataclass(frozen=True)
class CardPorts:
	card: CardRepository
	deletion: DeletionRepository
	ask_plugins: AskPlugins
	tell_plugins: TellPlugins
	choose: ChooseElements
