"""Ce qui est commun aux fiches : banque, sonore, séquence (https://github.com/dascritch/machincast/issues/31,
https://github.com/dascritch/machincast/issues/28, https://github.com/dascritch/machincast/issues/112).

Une fiche s'ouvre dans un onglet de la fenêtre (machincast.interface.window). Ses modifications restent dans la fiche
jusqu'à « Enregistrer », qui les écrit en base en une seule transaction, puis relit la fiche ; « Annuler » relit la
fiche sans rien écrire. Les deux boutons ne servent qu'à une fiche modifiée. Une fiche modifiée qui se ferme demande
quoi faire de ses modifications (machincast.interface.dialogs).

Une fiche concrète décrit son genre et son titre, lit l'élément en base (_lire) et l'y écrit (_ecrire). Un refus
(Refus) laisse la fiche modifiée, avec son message.

Avertissement (https://github.com/dascritch/machincast/issues/328) : ce qui ne refuse rien, mais que la diffusion ne
jouera pas comme prévu, une liste vide par exemple, s'affiche en haut de la fiche, sous l'erreur, sur un liseré orange
(avertir, WARNING_OUTLINE).

Erreurs (https://github.com/dascritch/machincast/issues/270) : un refus, un enregistrement, une suppression ou une
restauration impossible s'affiche en haut de la fiche, sur un liseré rouge de 4 pixels (erreur, LISERET), et le
libellé de chaque champ en cause, que nomme le refus, est précédé de ⚠️ (SIGNALE) ; jusqu'au prochain enregistrement,
à « Annuler », ou à la relecture de la fiche. Le message du bas (message) ne dit plus que ce qui informe : fichiers
ignorés d'un dépôt, élément supprimé, copie dont l'original a disparu.

Le rafraîchissement des onglets (https://github.com/dascritch/machincast/issues/148) relit la fiche ; une fiche modifiée
demande d'abord quoi faire de ses modifications, et la fiche d'un élément effacé de la base est à fermer.

« Supprimer… » supprime l'élément, après une confirmation qui dit où il figure
(machincast.interface.deletion, https://github.com/dascritch/machincast/issues/33) : jamais un fichier ni un
répertoire. Une fiche qui n'est pas encore enregistrée n'a rien à supprimer. La fiche d'un élément supprimé, rouverte
depuis l'historique, dit quand il l'a été ; ses champs ne se modifient pas, et « Restaurer » prend la place de
« Supprimer… » (https://github.com/dascritch/machincast/issues/267).

« Dupliquer » (https://github.com/dascritch/machincast/issues/130), pour un élément enregistré et une fiche non
modifiée, demande une copie (requested_duplication) : une nouvelle fiche, qui lit l'élément copié (modele) au lieu
d'être vide, sous un nom interne suivi de « (copie) » (copy_name). Elle est modifiée dès sa lecture : rien n'entre
en base avant « Enregistrer », et l'original n'est jamais écrit. « Annuler » et le rafraîchissement relisent
l'original ; s'il a été effacé entre-temps, la copie reste telle quelle. Ce que chaque fiche copie est dit dans son
module.

Pendant l'enregistrement, toute la fiche est grisée, pour montrer que l'application y travaille ; elle se dégrise à la
fin, réussie ou refusée (https://github.com/dascritch/machincast/issues/382). Au-delà d'une seconde, un encadré dit le
traitement en cours et sa progression (progress, https://github.com/dascritch/machincast/issues/780). Réussi par
« Enregistrer », l'enregistrement d'une banque, d'un événement, d'une séquence, d'un sonore ou d'un feed ferme son onglet
(CLOSES_AFTER_SAVE, finished) ; refusé, la fiche reste ouverte, et dit pourquoi.

Les plugins (https://github.com/dascritch/machincast/issues/591) : à sa première lecture, la fiche demande leurs
sections (CardSection, point « interface.<genre>_card »), lues après elle, écrites dans la transaction de son
enregistrement ; elle notifie interface.load_<genre> après chaque lecture ; avant de valider l'enregistrement, elle
demande interface.presave_<genre>, avec la ligne écrite, qu'une raison refuse ; enregistrée, elle notifie
interface.save_<genre>.
"""

import logging
import os
from collections.abc import Callable, Sequence
from datetime import date, datetime
from enum import Enum
from pathlib import Path

from PySide6.QtCore import Signal
from PySide6.QtWidgets import (
	QAbstractButton,
	QAbstractItemView,
	QAbstractSpinBox,
	QBoxLayout,
	QComboBox,
	QFormLayout,
	QGroupBox,
	QLabel,
	QLineEdit,
	QPlainTextEdit,
	QPushButton,
	QSlider,
	QTextEdit,
	QVBoxLayout,
	QWidget,
)

from machincast.clock import Clock
from machincast.i18n import _
from machincast.interface import deletion, dialogs, intents, key_hints, preferences, scrolling
from machincast.interface.card_ports import CardPorts
from machincast.interface.dialogs import Closing
from machincast.interface.error_frame import error_frame
from machincast.interface.plugin_questions import of_kind
from machincast.interface.progress import SavingProgress
from machincast.plugins.repository import Unreachable
from machincast.protection import is_sound_file

log = logging.getLogger(__name__)

INPUTS = (
	QLineEdit,
	QAbstractSpinBox,
	QComboBox,
	QAbstractButton,
	QAbstractItemView,
	QSlider,
	QTextEdit,
	QPlainTextEdit,
)
"""Ce qui se modifie dans une fiche, et que la fiche d'un élément supprimé fige."""
DELETE = intents.label(intents.DELETE, _("Delete…"))
RESTORE = _("Restore")
REPORTED = "⚠️ "
"""Ce qui précède le libellé d'un champ en cause dans l'erreur de la fiche (https://github.com/dascritch/machincast/issues/270)."""
ORANGE = "#ef6c00"
"""Orange d'un avertissement, qui ne refuse rien : lisible sur un fond clair comme sur un fond sombre."""
WARNING_OUTLINE = f"QLabel#avertissement_de_la_fiche {{ border: 4px solid {ORANGE}; padding: 6px; }}"
WARNED = "⚠️ "
"""Ce qui précède l'avertissement en haut de la fiche (https://github.com/dascritch/machincast/issues/328)."""
ADDING_FILES = _("Adding the files to the database…")
CHECKING = _("Checking the card…")
READING_AGAIN = _("Reading the card again…")
"""Les traitements qu'un enregistrement long annonce, avec ceux de chaque fiche (https://github.com/dascritch/machincast/issues/780)."""
NAME_LENGTH = 255
"""Longueur maximale d'un nom interne en base (varchar)."""


def rank_of(choices: Sequence[tuple[object, str]], wanted: object) -> int:
	"""Le rang du choix de valeur wanted, parmi des couples (valeur, texte) : celui à montrer dans une liste déroulante
	(https://github.com/dascritch/machincast/issues/340). ValueError pour une valeur qui n'en est pas."""
	for rank, (value, _text) in enumerate(choices):
		if value == wanted:
			return rank
	raise ValueError(wanted)


def sound_files(paths: list[Path]) -> tuple[list[str], list[Path]]:
	"""Les fichiers sonores d'un dépôt, sous leur forme normale et dans l'ordre ; puis ce qui n'en est pas."""
	sounds = []
	others = []
	for path in paths:
		if (path.is_file()) and (is_sound_file(path)):
			sounds.append(os.path.normpath(path))
		else:
			others.append(path)
	return sounds, others


def copy_name(taken: Callable[[str], bool], name: str) -> str:
	"""« Nom (copie) », ou « Nom (copie 2) », « Nom (copie 3) »… s'il est pris ; le nom est raccourci pour que la copie
	tienne en base."""
	number = 1
	while True:
		suffix = " (copie)"
		if number > 1:
			suffix = f" (copie {number})"
		candidate = f"{name[: NAME_LENGTH - len(suffix)]}{suffix}"
		if not taken(candidate):
			return candidate
		number += 1


class Refreshed(Enum):
	"""Ce qu'est devenue une fiche rafraîchie."""

	REREAD = "relue"
	LEFT = _("left as is")
	"""Ses modifications sont gardées : la réponse « Annuler », ou un enregistrement refusé."""
	ERASED = _("erased")
	"""Son élément n'est plus en base : la fiche est à fermer, ses modifications perdues."""


class Refusal(Exception):
	"""La fiche n'est pas enregistrée : le message dit pourquoi, et les champs en cause sont nommés, dans l'ordre de la
	fiche (https://github.com/dascritch/machincast/issues/270)."""

	def __init__(self, message: str, *fields: QWidget) -> None:
		super().__init__(message)
		self.fields = fields


class CardSection(QWidget):
	"""La section qu'un plugin ajoute à une fiche (https://github.com/dascritch/machincast/issues/611,
	https://github.com/dascritch/machincast/issues/591), par le point « interface.<genre>_card ». Elle lit l'élément
	avec la fiche, la rend modifiée à chaque changement (changed), s'écrit dans la même transaction que lui, et peut le
	refuser (Refusal)."""

	changed = Signal()
	"""Un changement de la section : la fiche est modifiée."""
	replaces_items = Signal(bool)
	"""Vrai : la section remplace la liste de l'événement, cachée ; faux, elle la rend. Seule la fiche d'un événement
	l'écoute."""
	replaces_grid = Signal(bool)
	"""Vrai : son grid_replacement prend la place de l'encadré de la grille de l'événement, caché ; faux, l'encadré
	revient (https://github.com/dascritch/machincast/issues/609). Seule la fiche d'un événement l'écoute."""
	replaces_settings = Signal(bool)
	"""Vrai : la section fixe les réglages de l'événement, que sa fiche cache, sauf son nom interne et sa grille : nom
	public, priorité, artiste et titre, fin de liste et secours, sa liste, et les sections des autres plugins, qui ne
	s'écrivent plus ; faux, tout revient (https://github.com/dascritch/machincast/issues/693). Seule la fiche d'un
	événement l'écoute."""
	opens = Signal(str, int, str)
	"""Ouvre la fiche d'un élément : son genre, son identifiant et son nom, comme requested_opening de la fiche."""
	warned = Signal()
	"""L'avertissement de la section a changé : la fiche relit warning (https://github.com/dascritch/machincast/issues/433)."""
	modified_grid = Signal(str)
	"""La section a changé la grille aussitôt, sans attendre l'enregistrement, par exemple une session annulée : ce que
	la barre d'état en annonce ; Machin player relit la grille (https://github.com/dascritch/machincast/issues/661).
	Seule la fiche d'un événement l'écoute."""

	def warning(self) -> str:
		"""L'avertissement de la section, en haut de la fiche, sous celui de la fiche ; il ne refuse rien. Lu après
		chaque lecture de l'élément, et à chaque warned ; vide, aucun (https://github.com/dascritch/machincast/issues/433)."""
		return ""

	def grid_widget(self) -> QWidget | None:
		"""Ce que la section place sous les jours de la récurrence de la fiche d'un événement, au-dessus de
		l'explication des dates, par exemple la case qui la montre ; None, rien."""
		return None

	def grid_replacement(self) -> QWidget | None:
		"""Ce qui peut prendre la place de l'encadré de la grille de la fiche d'un événement (replaces_grid) ; None,
		rien."""
		return None

	def days_changed(self, days: frozenset[int]) -> None:
		"""Les jours de la récurrence cochés dans la fiche d'un événement, de 0 (lundi) à 6, à chaque changement."""

	def start_changed(self, start: date | None) -> None:
		"""Le jour du début de la fiche d'un événement, à chaque changement ; None sans début
		(https://github.com/dascritch/machincast/issues/661)."""

	def read(self, identifier: int | None) -> None:
		"""Lit l'élément, ou celui que la fiche copie, dans une transaction ; None pour un nouvel élément."""

	def write(self, identifier: int) -> None:
		"""Écrit la section, dans la transaction de l'enregistrement de l'élément ; Refusal pour le refuser."""


def card_point(category: str) -> str:
	"""Le point des sections des plugins d'une fiche : « interface.event_card », « interface.bank_card »…"""
	return f"interface.{category}_card"


def load_point(category: str) -> str:
	"""Notifié quand la fiche a lu l'élément (https://github.com/dascritch/machincast/issues/591)."""
	return f"interface.load_{category}"


def presave_point(category: str) -> str:
	"""Demandé avant que l'enregistrement de l'élément ne soit validé : une raison le refuse."""
	return f"interface.presave_{category}"


def save_point(category: str) -> str:
	"""Notifié quand l'élément est enregistré."""
	return f"interface.save_{category}"


class Card(QWidget):
	changed_title = Signal(str)
	"""Le titre de l'onglet de la fiche a changé : à la lecture, et après un enregistrement."""
	saved = Signal(int)
	"""L'élément est enregistré : son identifiant en base."""
	requested_opening = Signal(str, int, str)
	"""Un élément cité par la fiche est à ouvrir : son genre, son identifiant et son nom."""
	deleted = Signal()
	"""L'élément n'est plus en base : la fiche est à fermer, sans rien demander."""
	requested_duplication = Signal(str, int)
	finished = Signal()
	"""« Enregistrer » a réussi, pour une fiche qui se ferme alors (CLOSES_AFTER_SAVE) : son onglet est à fermer
	(https://github.com/dascritch/machincast/issues/382)."""
	requested_preview = Signal(int)
	"""Un sonore est à pré-écouter : depuis le bouton de la fiche d'un sonore, ou le menu contextuel d'une ligne de
	sonore d'une banque, d'une séquence ou d'un événement (https://github.com/dascritch/machincast/issues/226)."""
	"""« Dupliquer » cliqué : le genre et l'identifiant de l'élément à copier dans une nouvelle fiche."""

	category = ""
	CLOSES_AFTER_SAVE = False
	"""La fiche se ferme après « Enregistrer », s'il réussit : celle d'une banque, d'un événement, d'une séquence, d'un
	sonore ou d'un feed (https://github.com/dascritch/machincast/issues/382)."""
	"""Genre de l'élément, celui des listes et de detail_demande : « banque », « sonore », « séquence »."""
	button_save: QPushButton
	button_cancel: QPushButton
	button_delete: QPushButton
	message: QLabel
	"""Ce que la fiche a ignoré, ou ce qui informe ; une erreur va en haut (erreur)."""
	error: QLabel
	"""L'erreur, en haut de la fiche, sur un liseré rouge ; cachée sans erreur."""
	button_duplicate: QPushButton | None = None
	"""Seules les fiches d'un événement, d'une séquence et d'une banque en ont un."""

	def __init__(self, ports: CardPorts, identifier: int | None, clock: Clock, parent: QWidget | None = None) -> None:
		super().__init__(parent)
		self.ports = ports
		self.identifier = identifier
		self.clock = clock
		self.modified = False
		self.added_files: list[int] = []
		"""Les sonores des fichiers déposés, créés par le dernier enregistrement, que la fenêtre fait vérifier
		(https://github.com/dascritch/machincast/issues/1146)."""
		self.reenabled: list[int] = []
		"""Les fichiers que le dernier enregistrement a réactivés, à vérifier (https://github.com/dascritch/machincast/issues/1018)."""
		self.progress = SavingProgress(self, clock)
		self.section_area = QVBoxLayout()
		"""La place des sections des plugins : sous le reste de la fiche, au-dessus de ses boutons."""
		self.model: int | None = None
		"""L'élément que copie une nouvelle fiche, jusqu'à son enregistrement ; None sinon."""
		self.deleted_at: datetime | None = None
		"""L'élément est supprimé, depuis cet instant (https://github.com/dascritch/machincast/issues/267)."""
		self._frozen: list[QWidget] = []
		"""Ce que la fiche d'un élément supprimé a figé."""
		self._reported_list: list[tuple[QLabel | QAbstractButton | QGroupBox, str]] = []
		"""Les libellés précédés de ⚠️, avec leur texte d'origine."""
		self.sections: list[CardSection] = []
		"""Les sections des plugins, demandées à la première lecture, quand l'écran de la fiche est construit."""
		self._sections_asked = False
		self._card_warning = ""
		"""L'avertissement de la fiche elle-même, au-dessus de ceux des sections."""

	def plug(
		self,
		save: QPushButton,
		cancel: QPushButton,
		delete: QPushButton,
		message: QLabel,
		duplicate: QPushButton | None = None,
	) -> None:
		"""Les boutons et le message de la fiche ; à appeler une fois son écran construit, avant charger()."""
		self.button_save = save
		# En gras même grisé (https://github.com/dascritch/machincast/issues/996) : il garde sa taille en devenant actif.
		font = save.font()
		font.setBold(True)
		save.setFont(font)
		# Montrés en surimpression, Ctrl tenue (https://github.com/dascritch/machincast/issues/529).
		key_hints.attach(save, key_hints.SAVE, key_hints.SAVE_AND_CLOSE)
		key_hints.attach(cancel, key_hints.CANCEL_AND_CLOSE)
		self.button_cancel = cancel
		self.button_delete = delete
		self.message = message
		self.button_duplicate = duplicate
		self.error = error_frame(self)
		arrangement = self._scroll()
		arrangement.insertWidget(0, self.error)
		self.warning = QLabel(self)
		self.warning.setObjectName("avertissement_de_la_fiche")
		self.warning.setWordWrap(True)
		self.warning.setStyleSheet(WARNING_OUTLINE)
		self.warning.setAccessibleName(_("Warning"))
		self.warning.hide()
		arrangement.insertWidget(1, self.warning)
		save.clicked.connect(self._save_and_close)
		cancel.clicked.connect(self.load)
		delete.clicked.connect(self._delete_or_restore)
		if duplicate is not None:
			duplicate.clicked.connect(self._duplicate)

	def _scroll(self) -> QBoxLayout:
		"""Le contenu de la fiche défile, au-dessus de ses boutons (https://github.com/dascritch/machincast/issues/978) ;
		rend la disposition où se placent ses annonces, en haut."""
		self.scrolling = scrolling.Scrolling(self)
		self.scrolling.leave_foot()
		self.scrolling.arrangement.addLayout(self.section_area)
		return self.scrolling.outer

	def copy(self, model: int) -> None:
		"""La fiche, nouvelle, devient la copie de cet élément ; rien n'est enregistré."""
		self.model = model
		self.load()

	def is_copy(self) -> bool:
		"""Jusqu'à son enregistrement, qui oublie l'élément copié."""
		return self.model is not None

	def lu(self) -> int | None:
		"""L'élément que la fiche lit en base : le sien, ou celui qu'elle copie ; None pour une fiche vide."""
		if self.identifier is not None:
			return self.identifier
		return self.model

	def title(self) -> str:
		raise NotImplementedError

	def load(self) -> None:
		"""Lit l'élément en base et le montre ; la fiche n'est plus modifiée, même si la lecture a changé ses champs.
		Une copie reste modifiée : elle n'est pas en base. Une copie dont l'original a été effacé reste telle quelle."""
		if (self.model is not None) and (not self.ports.card.exists(self.model)):
			self.message.setText(_("The original is no longer in the database: the copy stays as it is."))
			return
		if not self._sections_asked:
			self._sections_asked = True
			self.sections = self._plugin_sections()
		self._read()
		with self.ports.card.together():
			for section in self.sections:
				section.read(self.lu())
		self._show_warnings()
		self.ports.tell_plugins(
			load_point(self.category), {"category": self.category, "identifier": self.lu(), "copy": self.is_copy()}
		)
		self._mark(modified=self.is_copy())
		self.button_delete.setEnabled(self.identifier is not None)
		self.message.clear()
		self.erase_error()
		self._show_deletion()
		self.changed_title.emit(self.title())

	def _show_deletion(self) -> None:
		"""La fiche d'un élément supprimé le dit, et se fige ; restauré, elle se modifie de nouveau."""
		self.deleted_at = None
		if self.identifier is not None:
			self.deleted_at = self.ports.deletion.deleted_at(self.identifier)
		if self.deleted_at is None:
			for input_ in self._frozen:
				input_.setEnabled(True)
			self._frozen = []
			self.button_delete.setText(DELETE)
			return
		for input_ in self.findChildren(QWidget):
			if (isinstance(input_, INPUTS)) and (input_ is not self.button_delete) and (input_.isEnabledTo(self)):
				input_.setEnabled(False)
				self._frozen.append(input_)
		self.button_delete.setText(RESTORE)
		self.message.setText(deletion.marks(self.category, self.deleted_at, preferences.retention()))

	def writing_sections(self) -> list[CardSection]:
		"""Les sections qui s'écrivent avec l'élément : toutes, sauf celles qu'une autre cache."""
		return list(self.sections)

	def _save_and_close(self) -> None:
		"""« Enregistrer » : la fiche qui se ferme après un enregistrement réussi le demande."""
		if (self.save()) and (self.CLOSES_AFTER_SAVE):
			self.finished.emit()

	def save(self) -> bool:
		"""Écrit la fiche en base, puis la relit ; une fiche refusée n'est pas enregistrée, et dit pourquoi. Toute la
		fiche est grisée pendant l'enregistrement (https://github.com/dascritch/machincast/issues/382)."""
		self.setEnabled(False)
		# Le gris se dessine avant l'enregistrement, qui tient le fil de l'interface, sans traiter d'autre événement.
		self.repaint()
		try:
			with self.progress.saving():
				return self._save()
		finally:
			self.setEnabled(True)

	def _save(self) -> bool:
		self.added_files, self.reenabled = [], []
		try:
			with self.ports.card.together():
				identifier = self._write()
				self.progress.follow(CHECKING)
				for section in self.writing_sections():
					section.write(identifier)
				self._check_written(identifier)
				row = self._presave(identifier)
		except Refusal as refusal:
			self.flag_error(str(refusal), refusal.fields)
			return False
		except Unreachable as error:
			log.error(_("{self_}: saving impossible: {error}").format(self_=self.title(), error=error))
			self.flag_error(_("Saving impossible: {error}").format(error=error))
			return False
		self.identifier = identifier
		self.model = None
		self.ports.tell_plugins(
			save_point(self.category), {"category": self.category, "identifier": identifier, "row": row}
		)
		self.progress.follow(READING_AGAIN)
		self.load()
		self.saved.emit(identifier)
		return True

	# ─── Les plugins (https://github.com/dascritch/machincast/issues/591) ───

	def _plugin_sections(self) -> list[CardSection]:
		"""Les sections des plugins abonnés au point de la fiche ; une réponse d'un autre type est consignée, et
		laissée."""
		answers = self.ports.ask_plugins(card_point(self.category), {"card": self, "parent": self})
		expected = _("plugin “{plugin}”: a section of the card is expected")
		found = [section for _plugin, section in of_kind(answers, CardSection, expected)]
		for section in found:
			self.place_section(section)
			section.changed.connect(self._modify)
			section.opens.connect(self.requested_opening)
			section.warned.connect(self._show_warnings)
		scrolling.prepare(self)
		return found

	def place_section(self, section: CardSection) -> None:
		"""Sous le reste de la fiche, au-dessus de ses boutons."""
		self.section_area.addWidget(section)

	def _presave(self, identifier: int) -> dict[str, object]:
		"""La ligne de l'élément écrit, dans la transaction de l'enregistrement, demandée aux plugins avant qu'elle ne
		soit validée : la première raison qu'un plugin donne la refuse."""
		row = self.ports.card.row(identifier)
		data: dict[str, object] = {"category": self.category, "identifier": identifier, "row": row, "card": self}
		for plugin, answer in self.ports.ask_plugins(presave_point(self.category), data):
			if (isinstance(answer, str)) and (answer != ""):
				log.info(_("plugin “{plugin}” refused the saving: {reason}").format(plugin=plugin, reason=answer))
				raise Refusal(answer)
		return row

	def _delete_or_restore(self) -> None:
		if self.deleted_at is None:
			self.delete()
		else:
			self.restore()

	def restore(self) -> None:
		"""L'élément supprimé est remis en service ; la fiche dit pourquoi elle ne le peut pas."""
		if self.identifier is None:
			return
		try:
			with self.ports.card.together():
				self._put_back(self.identifier)
		except deletion.Prevented as prevented:
			self.flag_error(str(prevented))
			return
		except Unreachable as error:
			log.error(_("{self_}: restoring impossible: {error}").format(self_=self.title(), error=error))
			self.flag_error(_("Restoring impossible: {error}").format(error=error))
			return
		self.load()
		self.saved.emit(self.identifier)

	def _put_back(self, identifier: int) -> None:
		"""Remet l'élément en service, dans la transaction en cours ; lève deletion.Prevented s'il ne le peut pas."""
		deletion.refuse_taken(self.category, self.ports.deletion.taken_by(identifier))
		self.ports.deletion.restore(identifier)

	def delete(self) -> None:
		"""Supprime l'élément, après confirmation ; un élément déjà effacé de la base ferme simplement la fiche."""
		if self.identifier is None:
			return
		try:
			stored = self.ports.deletion.stored(self.identifier)
			if stored is not None:
				if not dialogs.confirm_deletion(self, *deletion.question(self.category, stored)):
					return
				self.ports.deletion.delete(self.identifier, self.clock.now())
		except deletion.Prevented as prevented:
			self.flag_error(str(prevented))
			return
		except Unreachable as error:
			log.error(_("{self_}: deletion impossible: {error}").format(self_=self.title(), error=error))
			self.flag_error(_("Deletion impossible: {error}").format(error=error))
			return
		self.deleted.emit()

	def _reported(self, label: QWidget) -> bool:
		"""Le libellé signale déjà une erreur."""
		return any(reports is label for reports, _text in self._reported_list)

	def flag_error(self, text: str, fields: tuple[QWidget, ...] = ()) -> None:
		"""L'erreur en haut de la fiche, et ⚠️ devant le libellé de chaque champ en cause."""
		self.erase_error()
		self.error.setText(text)
		self.error.show()

		def flag_field(field: QWidget) -> None:
			label = self._label(field)
			if (label is None) or (self._reported(label)):
				return
			if isinstance(label, QGroupBox):
				self._reported_list.append((label, label.title()))
				label.setTitle(f"{REPORTED}{label.title()}")
			else:
				self._reported_list.append((label, label.text()))
				label.setText(f"{REPORTED}{label.text()}")

		for field in fields:
			flag_field(field)

	def warn(self, text: str) -> None:
		"""L'avertissement en haut de la fiche, sous l'erreur, sur un liseré orange : il ne refuse rien, et la fiche
		s'enregistre (https://github.com/dascritch/machincast/issues/328). Un texte vide le retire ; ceux des sections
		des plugins le suivent, chacun sur sa ligne (https://github.com/dascritch/machincast/issues/433)."""
		self._card_warning = text
		self._show_warnings()

	def _show_warnings(self) -> None:
		"""L'avertissement de la fiche, puis celui de chaque section ; sans aucun, le liseré se cache."""
		lines = []
		for text in [self._card_warning, *self._section_warnings()]:
			if text != "":
				lines.append(f"{WARNED}{text}")
		self.warning.setText("\n".join(lines))
		self.warning.setVisible(lines != [])

	def _section_warnings(self) -> list[str]:
		found = []
		for section in self.sections:
			found.append(section.warning())
		return found

	def erase_error(self) -> None:
		"""Plus d'erreur : le liseré se cache, et les champs signalés retrouvent leur libellé."""
		self.error.clear()
		self.error.hide()
		for label, text in self._reported_list:
			if isinstance(label, QGroupBox):
				label.setTitle(text)
			else:
				label.setText(text)
		self._reported_list = []

	def _label(self, field: QWidget) -> QLabel | QAbstractButton | QGroupBox | None:
		"""Le libellé d'un champ : celui de sa ligne de formulaire, ou l'étiquette dont il est le compagnon ; une case
		à cocher, un bouton ou un groupe est son propre libellé."""
		for form in self.findChildren(QFormLayout):
			caption = form.labelForField(field)
			if isinstance(caption, QLabel):
				return caption
		for caption in self.findChildren(QLabel):
			if caption.buddy() is field:
				return caption
		if isinstance(field, (QAbstractButton, QGroupBox)):
			return field
		return None

	def can_close(self) -> bool:
		"""Une fiche modifiée demande quoi faire de ses modifications avant de se fermer. Pendant son enregistrement,
		elle reste : le gestionnaire de fenêtres peut le demander quand la barre de progression se dessine
		(https://github.com/dascritch/machincast/issues/780)."""
		if self.progress.ongoing:
			return False
		if not self.modified:
			return True
		response = dialogs.confirm_closing(self, self.title())
		if response is Closing.SAVE:
			return self.save()
		return response is Closing.ABANDON

	def refresh(self) -> Refreshed:
		"""Relit la fiche ; une fiche modifiée demande d'abord quoi faire de ses modifications."""
		if (self.identifier is not None) and (not self.ports.card.exists(self.identifier)):
			return Refreshed.ERASED
		if self.modified:
			response = dialogs.confirm_closing(self, self.title(), _("refresh the card"))
			if response is Closing.CANCEL:
				return Refreshed.LEFT
			if response is Closing.SAVE:
				# Enregistrer relit la fiche.
				if self.save():
					return Refreshed.REREAD
				return Refreshed.LEFT
		self.load()
		return Refreshed.REREAD

	def name_of_copy(self, name: str) -> str:
		"""Le nom interne d'une copie de l'élément nommé ainsi."""
		return copy_name(self.ports.card.name_taken, name)

	def _duplicate(self) -> None:
		# Le bouton n'est actif que pour un élément enregistré, et une fiche non modifiée (_marquer).
		if self.identifier is not None:
			self.requested_duplication.emit(self.category, self.identifier)

	def save_files(self, files: list[str]) -> dict[str, int]:
		"""Dans la transaction d'« Enregistrer », le sonore de chacun de ces fichiers déposés : créé à l'état aperçu, à
		vérifier (added_files), ou repris, si le fichier a été enregistré entre-temps."""
		sounds: dict[str, int] = {}
		for some in self.progress.slices(ADDING_FILES, list(dict.fromkeys(files))):
			known = self.ports.card.sounds_of_files(some)
			new = [file for file in some if file not in known]
			created = self.ports.card.add_sounds(new)
			self.added_files += created.values()
			sounds |= known | created
		return sounds

	def flag_ignored(self, ignored: list[Path], reason: str, advice: str = "") -> None:
		"""Ce que la fiche n'a pas pris d'un dépôt, et pourquoi."""
		if ignored != []:
			path_list = []
			for path in ignored:
				path_list.append(path.name)
			self.message.setText(
				_("Ignored, {reason}: {list}.{advice}").format(reason=reason, list=", ".join(path_list), advice=advice)
			)

	def shut_down(self) -> None:
		"""La fiche va être détruite : elle arrête ce qu'elle a lancé."""

	def _read(self) -> None:
		raise NotImplementedError

	def _check_written(self, identifier: int) -> None:
		"""Vérifie l'élément tel qu'écrit, sections des plugins comprises, dans la transaction de l'enregistrement ;
		lève Refusal pour le refuser (https://github.com/dascritch/machincast/issues/712). Rien par défaut."""

	def _write(self) -> int:
		"""Écrit l'élément dans la transaction en cours ; son identifiant. Refus pour une fiche invalide."""
		raise NotImplementedError

	def _modify(self) -> None:
		self._mark(modified=True)

	def _mark(self, *, modified: bool) -> None:
		self.modified = modified
		self.button_save.setEnabled(modified)
		self.button_cancel.setEnabled(modified)
		if self.button_duplicate is not None:
			self.button_duplicate.setEnabled((self.identifier is not None) and (not modified))
