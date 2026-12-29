"""Fiche d'une séquence (https://github.com/dascritch/machincast/issues/112, spec § 8.12).

La fiche s'ouvre dans un onglet de la fenêtre (machincast.interface.window), depuis la liste des séquences, ou vide
pour une nouvelle séquence. Enregistrement, annulation et fermeture : machincast.interface.card.

- Les noms sont enregistrés conformés (machincast.conformation, https://github.com/dascritch/machincast/issues/108) ; un
  nom public vide n'en est pas un (NULL).
- Le masquage « selon la banque ou le sonore » (NULL) laisse décider le niveau suivant ; « masqués » et « affichés »
  l'imposent.
- Les éléments sont des sonores et des banques, jamais une autre séquence (machincast.interface.items). Une
  séquence vide s'enregistre, pour être complétée plus tard, avec un avertissement : elle ne joue rien, la diffusion
  la saute, et la liste des séquences la montre en anomalie (https://github.com/dascritch/machincast/issues/138).
  L'avertissement d'une banque « ne pas répéter » appelée deux fois de suite ne boucle pas : la séquence ne reprend
  pas à son début.
- Les événements où la séquence figure sont montrés ; ouvrir un événement ouvre sa fiche.
- Sa copie (https://github.com/dascritch/machincast/issues/130) garde tout : nom public, masquage et éléments ; elle
  ne figure encore dans aucun événement.
"""

from typing import assert_never

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QListWidgetItem, QWidget

from machincast import blank_cards
from machincast.clock import Clock
from machincast.conformation import conform
from machincast.i18n import _
from machincast.interface import preferences, public_title, scrolling
from machincast.interface.card import Card, Refusal, rank_of
from machincast.interface.card_ports_postgres import Connection, card_ports
from machincast.interface.items import Buttons, ItemList
from machincast.interface.lists import EMPTY_SEQUENCE
from machincast.interface.queries import sequences as queries
from machincast.interface.sequence_name import NameGate
from machincast.interface.ui.sequence_card import Ui_SequenceCard
from machincast.player.schedule_postgres import PostgresRepository
from machincast.shared.result import Err, Ok
from machincast.shared.sequence_rules import FIELD, NameProblem, NameRefusal

HIDINGS: tuple[tuple[bool | None, str], ...] = (
	(None, _("According to the bank or the sound")),
	(True, _("Hidden by the public name of the sequence")),
	(False, _("Shown")),
)
"""Valeurs de sequences.hide_metadata, dans l'ordre du choix de la fiche."""
EVENT = Qt.ItemDataRole.UserRole
"""Rôle qui porte l'identifiant d'un événement, dans la liste des événements."""
REPETITION = _("A sound or a bank may come back several times in a sequence.")
"""Remarque des choix de sonores et de banques."""


class SequenceCard(Card):
	category = "sequence"
	CLOSES_AFTER_SAVE = True

	def __init__(
		self,
		connection: Connection,
		identifier: int | None,
		clock: Clock,
		parent: QWidget | None = None,
		*,
		offered: frozenset[str] = frozenset(),
	) -> None:
		super().__init__(card_ports(connection, self.category), identifier, clock, parent)
		self.connection = connection
		self.ui = Ui_SequenceCard()
		self.ui.setupUi(self)
		public_title.conceal(offered, self.ui.form, self.ui.public_name, self.ui.hiding)
		self.plug(self.ui.save, self.ui.cancel, self.ui.delete, self.ui.message, self.ui.duplicate)
		scrolling.separate(self.ui.lists)
		for _value, text in HIDINGS:
			self.ui.hiding.addItem(text)
		self._name = ""
		ui = self.ui
		buttons = Buttons({"sound": ui.add_sounds, "bank": ui.add_banks}, ui.remove_item, ui.raise_, ui.go_down)
		self.items = ItemList(
			self, self.connection, ui.items, buttons, "sequence_items", "sequence_id", REPETITION, ui.item_group
		)
		self.items.changed.connect(self._modify)
		self.items.changed.connect(self._warn)
		self.items.loaded.connect(self._warn)
		ui.internal_name.textChanged.connect(self._modify)
		ui.public_name.textChanged.connect(self._modify)
		ui.hiding.currentIndexChanged.connect(self._modify)
		ui.events.itemActivated.connect(self._open_event)
		self.load()

	def title(self) -> str:
		if self.is_copy():
			return _("New sequence, copy of {name}").format(name=self._name)
		if self.identifier is None:
			return _("New sequence")
		return _("Sequence: {name}").format(name=self._name)

	def _read(self) -> None:
		"""Lit la séquence en base, ou celle qu'elle copie ; une nouvelle séquence est vide, au masquage des fiches
		vierges (https://github.com/dascritch/machincast/issues/667)."""
		sequence: tuple[object, ...] = ("", None, blank_cards.hiding(preferences.blank_cards().sequence_hiding))
		events: list[tuple[object, ...]] = []
		lu = self.lu()
		with self.connection.transaction():
			if lu is not None:
				line = queries.read_sequence(self.connection, lu)
				assert line is not None, f"séquence {lu} absente"
				sequence = line
			if self.identifier is not None:
				events = queries.events_calling(self.connection, self.identifier)
			self.items.load(lu, copies=self.is_copy())
		name, public_name, hiding = sequence
		self._name = str(name)
		self.ui.internal_name.setText(self._name)
		if self.is_copy():
			self.ui.internal_name.setText(self.name_of_copy(self._name))
		self.ui.public_name.setText(str((public_name) or ("")))
		self.ui.hiding.setCurrentIndex(rank_of(HIDINGS, hiding))
		self.ui.events.clear()
		for identifier, event_name in events:
			item = QListWidgetItem(str(event_name))
			item.setData(EVENT, int(str(identifier)))
			self.ui.events.addItem(item)
		# Une liste lue vide ne change pas : l'avertissement d'une séquence vide se pose ici.
		self._warn()

	def _write(self) -> int:
		name = self._checked_name()
		values = (
			name,
			(conform(self.ui.public_name.text())) or (None),
			HIDINGS[self.ui.hiding.currentIndex()][0],
		)
		if self.identifier is None:
			identifier = queries.insert(self.connection, values)
		else:
			identifier = self.identifier
			queries.update(self.connection, identifier, values)
		self.items.write(identifier)
		return identifier

	def _checked_name(self) -> str:
		"""Le nom interne, accepté par la règle du nom (machincast.shared.sequence_rules) ; sinon le refus, traduit."""
		gate = NameGate(PostgresRepository(self.connection, None), self)
		match gate.check(self.ui.internal_name.text(), self.identifier):
			case Ok(value=name):
				return name
			case Err(error=refusal):
				raise self._refusal(refusal)

	def _refusal(self, refusal: NameRefusal) -> Refusal:
		"""Le refus du service, avec son message traduit et le champ de la fiche qu'il désigne."""
		field = {FIELD: self.ui.internal_name}[refusal.field]
		match refusal.reason:
			case NameProblem.REQUIRED:
				return Refusal(_("The internal name is required."), field)
			case NameProblem.TAKEN:
				return Refusal(_("Another sequence is already called “{name}”.").format(name=refusal.name), field)
			case unreachable:
				assert_never(unreachable)

	def _warn(self) -> None:
		"""Une séquence vide, ou une banque « ne pas répéter » appelée juste après elle-même : cet appel sera sauté."""
		self.ui.warning.setText("\n".join(self.items.warnings(loop=False)))
		empty = ""
		if self.items.lines() == []:
			empty = EMPTY_SEQUENCE
		self.warn(empty)

	def _open_event(self, item: QListWidgetItem) -> None:
		self.requested_opening.emit("event", int(item.data(EVENT)), item.text())
