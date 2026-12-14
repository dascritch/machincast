"""Suggestions au lancement de l'interface (https://github.com/dascritch/machincast/issues/119, spec § 8.10).

Au lancement, si les suggestions sont actives (interface.suggestions), l'interface cherche ce qui manque pour démarrer
(manquants) : un événement de priorité fil musical, les banques de BANQUES (par leur nom interne, sans tenir compte des
majuscules) et, sur une vraie sortie, la carte son de l'antenne. S'il manque quelque chose, une fenêtre modale
(SuggestionsWindow, par machincast.interface.dialogs.suggest) le propose, chaque élément coché par défaut. Tant que
l'antenne n'a pas de carte son, la fenêtre propose d'abord, en tête, le bloc des cartes son des préférences
(machincast.interface.sound_cards, https://github.com/dascritch/machincast/issues/339) : le type de sortie, et les
cartes
de l'antenne et de la pré-écoute, chacune avec son bouton « Tester », selon le service de diffusion. Avec les seules
cartes son à choisir, son bouton est « Enregistrer », sinon « Créer » ; il est grisé tant que l'antenne et la
pré-écoute ont la même carte.

- « Créer » (creer) crée ce qui est coché : le fil musical, permanent, comme le fil musical garanti
  (machincast.interface.background_programming) ; les banques, sans répertoire, chacune avec ses réglages (REGLAGES) :
  l'identifiant station et les musiques, aléatoires ; les annonces (partenariats, publicités, bandes-annonces),
  séquentielles, enchaînées sans crossfade, imposé à 0 seconde à leurs sonores ; « Identifiant station » et
  « Bande-annonce émissions » marquées « ne pas répéter » ; les musiques de 15 minutes au plus, l'identifiant station
  et les annonces de 2 minutes au plus (https://github.com/dascritch/machincast/issues/231). Un fil musical encore
  vide, créé ou déjà là, reçoit la rotation type (ROTATION), avec les banques qui existent. Les cartes son choisies
  s'enregistrent dans audio.output, audio.device et audio.preview (enregistrer).
- « Plus tard » ne crée ni n'enregistre rien : la fenêtre revient au lancement suivant.
- « Ne plus proposer au lancement » écrit interface.suggestions = false dans le fichier de configuration
  (enregistrer), qui garde ses commentaires.
"""

import functools
from dataclasses import dataclass
from datetime import timedelta
from pathlib import Path

import psycopg
import tomlkit
from psycopg.rows import TupleRow
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QDialog, QDialogButtonBox, QListWidgetItem, QWidget

from machincast import created_files
from machincast.configuration import Audio, AudioOutput
from machincast.i18n import N_, _, translations
from machincast.interface import background_programming
from machincast.interface.preferences import write_audio
from machincast.interface.queries import suggestions as queries
from machincast.interface.sound_cards import SoundCards
from machincast.interface.ui.suggestions import Ui_SuggestionsWindow
from machincast.service import ABSENT, ServiceState

BACKGROUND_PROGRAMMING = _("Background programming")
"""La ligne du fil musical dans la fenêtre."""


@dataclass(frozen=True)
class Setting:
	"""Ce qu'une banque suggérée reçoit à sa création."""

	mode: str = "random"
	no_repeat: bool = False
	"""https://github.com/dascritch/machincast/issues/63"""
	max_duration: timedelta | None = None
	without_crossfade: bool = False
	"""Crossfades de début et de fin imposés à 0 seconde à tous ses sonores : ils s'enchaînent sans se mêler."""


MUSIC = Setting(max_duration=timedelta(minutes=15))
ANNOUNCEMENT = Setting(mode="sequential", max_duration=timedelta(minutes=2), without_crossfade=True)
CANONICAL_SETTINGS = {
	N_("Station identifier"): Setting(no_repeat=True, max_duration=timedelta(minutes=2)),
	N_("Music heavy rotation"): MUSIC,
	N_("Music normal rotation"): MUSIC,
	N_("Music rare rotation"): MUSIC,
	N_("Music night rotation"): Setting(),
	N_("Partnerships"): ANNOUNCEMENT,
	N_("Advertisements"): ANNOUNCEMENT,
	N_("Show trailers"): Setting(
		mode="sequential", no_repeat=True, max_duration=timedelta(minutes=2), without_crossfade=True
	),
}
"""Les banques suggérées, par leur nom canonique, en anglais, dans l'ordre où la fenêtre les propose, et leurs
réglages (https://github.com/dascritch/machincast/issues/231). Le nom canonique se marque dans properties de la banque
créée : ni la langue de l'interface, ni un renommage à la main ne la font proposer de nouveau
(https://github.com/dascritch/machincast/issues/825)."""
SETTINGS = {_(canonical): setting for canonical, setting in CANONICAL_SETTINGS.items()}
"""Les mêmes réglages, par le nom traduit dans la langue de l'interface, que la fenêtre montre et que la banque reçoit."""
CANONICAL = {_(canonical): canonical for canonical in CANONICAL_SETTINGS}
"""Le nom canonique de chaque nom traduit."""
BANKS = tuple(SETTINGS)
ROTATION = (
	N_("Station identifier"),
	N_("Music heavy rotation"),
	N_("Music normal rotation"),
	N_("Music heavy rotation"),
	N_("Music rare rotation"),
)
"""La liste d'un fil musical encore vide, par noms canoniques ; la rotation de nuit reste à placer à la main dans un
événement de nuit."""


@functools.cache
def _known_names() -> dict[str, str]:
	"""Le nom canonique de chaque nom sous lequel l'assistant a pu créer une banque, dans n'importe quelle langue, sans
	tenir compte des majuscules : les banques d'avant le marquage s'y retrouvent."""
	names = {}
	for canonical in CANONICAL_SETTINGS:
		for name in translations(canonical):
			names[name.casefold()] = canonical
	return names


def suggested_banks(connection: psycopg.Connection[TupleRow]) -> dict[str, int]:
	"""Les banques suggérées qui existent déjà, non supprimées, par nom canonique : celles que l'assistant a marquées,
	ou, avant le marquage, celles dont le nom est l'un des siens, dans n'importe quelle langue ; la dernière l'emporte
	(https://github.com/dascritch/machincast/issues/825)."""
	found = {}
	for identifier, name, created_for in queries.banks(connection):
		canonical = created_for
		if canonical not in CANONICAL_SETTINGS:
			canonical = _known_names().get(name.casefold())
		if canonical is not None:
			found[canonical] = identifier
	return found


def label(bank: str) -> str:
	"""« Banque « Identifiant station » » : la ligne d'une banque dans la fenêtre."""
	return _("Bank “{bank}”").format(bank=bank)


@dataclass(frozen=True)
class Shortfalls:
	"""Ce qui manque pour démarrer."""

	background_programming: bool
	banks: tuple[str, ...]
	audio: Audio | None = None
	"""La configuration audio, que montrent les cartes son, quand l'antenne n'a pas de carte sur une vraie sortie ; None
	sinon (https://github.com/dascritch/machincast/issues/339)."""

	def items(self) -> list[str]:
		"""Les lignes à cocher de la fenêtre."""
		lines = []
		for bank in self.banks:
			lines.append(label(bank))
		if self.background_programming:
			lines.insert(0, BACKGROUND_PROGRAMMING)
		return lines

	def empty(self) -> bool:
		return (not self.background_programming) and (not self.banks) and (self.audio is None)


@dataclass(frozen=True)
class Response:
	"""Ce que la fenêtre a décidé : creer est faux pour « Plus tard »."""

	create: bool
	background_programming: bool = False
	banks: tuple[str, ...] = ()
	output: AudioOutput | None = None
	"""Le type de sortie choisi ; None sans cartes son à choisir."""
	on_air: str | None = None
	preview: str | None = None
	more_offer: bool = False


def missing_list(connection: psycopg.Connection[TupleRow], audio: Audio) -> Shortfalls:
	"""Ce qui manque : fil musical, banques suggérées, carte son d'antenne sur une vraie sortie."""
	with connection.transaction():
		feed = queries.has_background_programming(connection)
		existing = suggested_banks(connection)
	bank_list = []
	for bank in BANKS:
		if CANONICAL[bank] not in existing:
			bank_list.append(bank)
	banks = tuple(bank_list)
	to_choose = None
	if audio.to_fill_in_on_air():
		to_choose = audio
	return Shortfalls(not feed, banks, to_choose)


def create(connection: psycopg.Connection[TupleRow], response: Response) -> str | None:
	"""Crée ce que la réponse demande, puis remplit un fil musical encore vide ; ce que dit la barre d'état, ou None
	si rien n'est créé."""
	created_list: list[str] = []
	with connection.transaction():
		if response.background_programming:
			name = background_programming.guarantee(connection)
			if name is not None:
				created_list.append(_("the background programming “{name}”").format(name=name))
		new_list = []
		for bank in response.banks:
			setting = SETTINGS[bank]
			rule = "sound"
			if setting.without_crossfade:
				rule = "forced"
			queries.insert_bank(
				connection,
				bank,
				setting.mode,
				no_repeat=setting.no_repeat,
				max_duration=setting.max_duration,
				rule=rule,
				created_for=CANONICAL[bank],
			)
			new_list.append(_("“{bank}”").format(bank=bank))
		if len(new_list) == 1:
			created_list.append(_("the bank {new_list}").format(new_list=new_list[0]))
		else:
			if new_list:
				created_list.append(_("the banks {list}").format(list=", ".join(new_list)))
		_fill_empty_feed(connection)
	if not created_list:
		return None
	return _("Created: {list}.").format(list=", ".join(created_list))


def _fill_empty_feed(connection: psycopg.Connection[TupleRow]) -> None:
	"""Le premier fil musical sans élément, par nom, reçoit la rotation type, avec les banques qui existent."""
	empty = queries.empty_background_programming(connection)
	if empty is None:
		return
	banks = suggested_banks(connection)
	position = 0

	def add_bank(bank: str) -> None:
		nonlocal position
		identifier = banks.get(bank)
		if identifier is None:
			return
		position += 1
		queries.add_bank_item(connection, empty, position, identifier)

	for bank in ROTATION:
		add_bank(bank)


def save(path: Path, response: Response) -> None:
	"""Écrit dans le fichier de configuration les cartes son choisies, et l'arrêt des suggestions ; le reste du fichier
	reste tel quel, commentaires compris. « Plus tard » n'enregistre pas les cartes son."""
	cards = (response.create) and (response.output is not None)
	if (not cards) and (not response.more_offer):
		return
	document = tomlkit.parse(path.read_text(encoding="utf-8"))
	if cards:
		write_audio(document, response.output, response.on_air, response.preview)
	if response.more_offer:
		if "interface" not in document:
			document.add("interface", tomlkit.table())
		section_interface = document["interface"]
		assert isinstance(section_interface, tomlkit.items.Table)
		section_interface["suggestions"] = False
	created_files.write_text(path, tomlkit.dumps(document))


class SuggestionsWindow(QDialog):
	"""La fenêtre des suggestions : les cartes son en tête, tant que l'antenne n'en a pas ; puis une ligne cochée par
	élément manquant."""

	def __init__(self, gaps: Shortfalls, parent: QWidget | None = None, service: ServiceState = ABSENT) -> None:
		super().__init__(parent)
		self.ui = Ui_SuggestionsWindow()
		self.ui.setupUi(self)
		self.gaps = gaps
		for text in gaps.items():
			line = QListWidgetItem(text, self.ui.items)
			line.setFlags(line.flags() | Qt.ItemFlag.ItemIsUserCheckable)
			line.setCheckState(Qt.CheckState.Checked)
		to_create = bool(gaps.items())
		self.ui.items.setVisible(to_create)
		self.ui.explanation.setVisible(to_create)
		self.cards: SoundCards | None = None
		self.ui.sound_cards_group.setVisible(gaps.audio is not None)
		if gaps.audio is not None:
			audio = gaps.audio
			self.cards = SoundCards(audio.output, audio.device, audio.preview, service, self.ui.sound_cards_group)
			self.ui.sound_cards_layout.addWidget(self.cards)
			self.cards.changed.connect(self._validate)
		buttons = self.ui.buttons
		text = _("Save")
		if to_create:
			text = _("Create")
		buttons.button(QDialogButtonBox.StandardButton.Ok).setText(text)
		buttons.button(QDialogButtonBox.StandardButton.Cancel).setText(_("Later"))
		buttons.accepted.connect(self.accept)
		buttons.rejected.connect(self.reject)
		self._validate()

	def _validate(self) -> None:
		"""Jamais la même carte à l'antenne et à la pré-écoute."""
		valid = (self.cards is None) or (self.cards.valid())
		self.ui.buttons.button(QDialogButtonBox.StandardButton.Ok).setEnabled(valid)

	def _ticked_list(self) -> set[str]:
		list_ = self.ui.items
		lines = []
		for rank in range(list_.count()):
			lines.append(list_.item(rank))
		ticked_list = set()
		for line in lines:
			if line.checkState() == Qt.CheckState.Checked:
				ticked_list.add(line.text())
		return ticked_list

	def response(self) -> Response:
		"""Ce qui est décidé : tout ce qui est coché sur « Créer », rien sur « Plus tard »."""
		more = self.ui.more_offer.isChecked()
		if self.result() != QDialog.DialogCode.Accepted:
			return Response(create=False, more_offer=more)
		ticked_list = self._ticked_list()
		output, on_air, preview = None, None, None
		if self.cards is not None:
			output = self.cards.chosen_output()
			on_air = self.cards.chosen_on_air()
			preview = self.cards.chosen_preview()
		bank_list = []
		for bank in self.gaps.banks:
			if label(bank) in ticked_list:
				bank_list.append(bank)
		return Response(
			create=True,
			background_programming=BACKGROUND_PROGRAMMING in ticked_list,
			banks=tuple(bank_list),
			output=output,
			on_air=on_air,
			preview=preview,
			more_offer=more,
		)
