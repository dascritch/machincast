"""L'emoji de la banque, devant son nom interne, dans sa fiche (https://github.com/dascritch/machincast/issues/505),
par le point « interface.bank_card » (https://github.com/dascritch/machincast/issues/591).

La section n'a rien à montrer sous la fiche : elle remplace, dans la ligne « Nom interne » du formulaire, le champ du
nom interne par le bouton de l'emoji, qui ouvre le sélecteur d'emojis de KDE, ou une grille d'emojis
(machincast_bank_as_an_emoji.picker), celui qui retire l'emoji, puis le nom sans son emoji. Le champ de la fiche, caché, garde le nom complet,
« 🌟 Publicités », que la fiche vérifie et enregistre comme avant : son libellé, son raccourci et ses signalements
d'erreur passent au nom sans emoji.

Le travail est dans machincast_bank_as_an_emoji.field, qui ne connaît de la fiche que le champ du nom interne et son
formulaire : la section en est l'adaptateur de la fiche (https://github.com/dascritch/machincast/issues/909).
"""

from PySide6.QtWidgets import QWidget

from machincast.interface.bank_card import BankCard
from machincast.interface.card import CardSection
from machincast_bank_as_an_emoji.field import EmojiField


class EmojiSection(CardSection):
	def __init__(self, card: BankCard, parent: QWidget | None = None) -> None:
		super().__init__(parent)
		self.setObjectName("bank_as_an_emoji")
		self.hide()
		self.emoji_field = EmojiField(card.ui.internal_name, card.ui.form, card)

	def read(self, identifier: int | None) -> None:
		"""Le nom interne que la fiche vient de lire, ou de copier, séparé de son emoji."""
		self.emoji_field.read()
