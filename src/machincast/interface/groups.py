"""Actions sur plusieurs sonores ou plusieurs banques à la fois (https://github.com/dascritch/machincast/issues/114,
spec § 8.2).

Les listes des sonores et des banques (machincast.interface.lists) proposent ces actions au clic droit sur leur
sélection ; la fenêtre (machincast.interface.window) fait choisir des banques s'il le faut, demande confirmation
(dialogs.confirm_action), puis exécute l'action dans une transaction, avec le rôle de l'interface.

- Activer maintenant, désactiver : l'état des sonores choisis ; un sonore en aperçu reste en aperçu, jusqu'à sa
  vérification. Un sonore défectueux ne s'active pas, et la barre d'état le dit : seul l'indexeur le rend jouable
  (https://github.com/dascritch/machincast/issues/1018). La diffusion d'un sonore activé qui devait commencer plus tard
  commence aussitôt, sauf s'il est laissé en attente de sa date (dialogs.left_waiting,
  https://github.com/dascritch/machincast/issues/962). Ce qu'il était est gardé, et la fenêtre propose d'annuler
  l'activation au clic droit (MainWindow._offer_undoing).
- Ajouter à des banques : chaque sonore à la fin de chaque banque choisie, sauf s'il y est déjà.
- Retirer de banques : parmi les banques où figure l'un des sonores ; les positions restantes se resserrent. Un
  sonore dont le fichier est dans un répertoire de la banque y reviendra à la prochaine indexation.
- Audit complet demandé (sounds.audit_requested) : la prochaine indexation, même rapide, revérifie en entier les
  fichiers marqués (machincast.indexer.check) ; un stream n'est jamais vérifié.
- Masquage de l'artiste et du titre des banques choisies : masqués, affichés, ou hérités du sonore.

Chaque action rend la phrase qu'annonce la barre d'état : ce qui a réellement changé.
"""

from collections.abc import Callable
from dataclasses import dataclass

import psycopg
from psycopg.rows import TupleRow

from machincast.i18n import _, counted
from machincast.interface.intents import ADD, REMOVE, label, without_intent
from machincast.interface.queries import groups as queries
from machincast.interface.queries.banks import place_sounds

Connection = psycopg.Connection[TupleRow]
RECHECK = _("The next indexing, even quick, will check them again in full.")


def _sounds(quantity: int) -> str:
	"""« 1 sonore », « 2 sonores », « 0 sonore »."""
	return counted("{count} sound", "{count} sounds", quantity)


def _banks(quantity: int) -> str:
	return counted("{count} bank", "{count} banks", quantity)


def _names(names: list[str]) -> str:
	name_list = []
	for name in names:
		name_list.append(_("“{name}”").format(name=name))
	return ", ".join(name_list)


def _to_banks(names: list[str]) -> str:
	if len(names) == 1:
		return _("to bank {names}").format(names=_names(names))
	return _("to banks {names}").format(names=_names(names))


def _of_banks(names: list[str]) -> str:
	if len(names) == 1:
		return _("from bank {names}").format(names=_names(names))
	return _("from banks {names}").format(names=_names(names))


def _identifiers(rows: list[TupleRow]) -> set[int]:
	identifiers = set()
	for row in rows:
		identifiers.add(int(str(row[0])))
	return identifiers


@dataclass(frozen=True)
class Action:
	key: str
	text: str
	"""L'entrée du menu ; « … » quand un choix de banques la suit."""
	question: Callable[[int, list[str]], str]
	"""Le texte de la confirmation, selon le nombre d'éléments choisis et les noms des banques choisies."""
	run: Callable[[Connection, list[int], list[int]], str]
	"""Dans une transaction : l'action sur les éléments et les banques choisies ; l'annonce de la barre d'état."""
	choice: str = ""
	"""« toutes » : choisir parmi toutes les banques ; « leurs » : parmi celles des sonores ; « » : aucun choix."""

	@property
	def title(self) -> str:
		"""Le titre de la confirmation : l'entrée du menu, sans son emoji ni « … »
		(https://github.com/dascritch/machincast/issues/294)."""
		return without_intent(self.text).removesuffix("…")

	@property
	def button(self) -> str:
		"""Le bouton qui confirme : l'entrée du menu, avec son emoji, sans « … »."""
		return self.text.removesuffix("…")


# ─── Sonores ───────────────────────────────────────────────


def left_aside(count: int) -> str:
	"""Les sonores défectueux qu'une activation laisse de côté ; rien sans eux."""
	if count == 0:
		return ""
	return counted(
		"{count} faulty sound left aside: only a successful full check of its file enables it.",
		"{count} faulty sounds left aside: only a successful full check of their files enables them.",
		count,
	)


def _enable(connection: Connection, sounds: list[int], _banks: list[int]) -> str:
	aside = left_aside(queries.defective(connection, sounds))
	enabled = len(queries.enable(connection, sounds))
	return " ".join([counted("{count} sound enabled.", "{count} sounds enabled.", enabled), aside]).strip()


def _disable(connection: Connection, sounds: list[int], _banks: list[int]) -> str:
	return counted("{count} sound disabled.", "{count} sounds disabled.", len(queries.disable(connection, sounds)))


def _state_question(text: str) -> Callable[[int, list[str]], str]:
	def question(quantity: int, _bank_names: list[str]) -> str:
		return text.format(sounds=_sounds(quantity))

	return question


def _add(connection: Connection, sounds: list[int], banks: list[int]) -> str:
	added_list: set[int] = set()
	touched_list: set[int] = set()

	def add_to_bank(bank: int) -> None:
		nonlocal added_list
		present_list = _identifiers(queries.bank_sounds_locked(connection, bank))
		new_list = []
		for sound in sounds:
			if sound not in present_list:
				new_list.append(sound)
		if new_list == []:
			return
		place_sounds(connection, bank, new_list, queries.last_position(connection, bank))
		added_list |= set(new_list)
		touched_list.add(bank)

	for bank in banks:
		add_to_bank(bank)
	return _("{sounds} {banks}.").format(
		sounds=counted("{count} sound added", "{count} sounds added", len(added_list)),
		banks=counted("to {count} bank", "to {count} banks", len(touched_list)),
	)


def _remove(connection: Connection, sounds: list[int], banks: list[int]) -> str:
	removed_list = queries.remove_from_banks(connection, sounds, banks)
	sound_set = set()
	for _sound, bank in removed_list:
		sound_set.add(int(str(bank)))
	touched_list = sorted(sound_set)
	queries.tighten(connection, touched_list)
	sound_count = len(_identifiers(removed_list))
	return _("{sounds} {banks}.").format(
		sounds=counted("{count} sound removed", "{count} sounds removed", sound_count),
		banks=counted("from {count} bank", "from {count} banks", len(touched_list)),
	)


def _audit_announcement(marks: int) -> str:
	return counted(
		"Full audit requested for {count} sound, at the next indexing.",
		"Full audit requested for {count} sounds, at the next indexing.",
		marks,
	)


def _ask_audit(connection: Connection, sounds: list[int], _banks: list[int]) -> str:
	marks = queries.ask_audit(connection, sounds)
	return _audit_announcement(len(marks))


def _audit_question(quantity: int, _bank_names: list[str]) -> str:
	recheck = RECHECK
	if quantity == 1:
		recheck = _("The next indexing, even quick, will check it again in full.")
	return _("Request the full audit of {sounds}? {recheck}").format(sounds=_sounds(quantity), recheck=recheck)


SOUNDS: tuple[Action, ...] = (
	Action(
		"activer",
		_("Enable now"),
		_state_question(
			_(
				"Enable {sounds} now? A sound in preview or faulty keeps its state; a scheduled sound starts its "
				"broadcast at once."
			)
		),
		_enable,
	),
	Action(
		"desactiver",
		_("Disable"),
		_state_question(_("Disable {sounds}? A sound in preview stays in preview.")),
		_disable,
	),
	Action(
		"ajouter",
		label(ADD, _("Add to banks…")),
		lambda quantity, names: _(
			"Add {sounds} {to_banks}? A sound already in a bank is not added a second time."
		).format(sounds=_sounds(quantity), to_banks=_to_banks(names)),
		_add,
		"toutes",
	),
	Action(
		"retirer",
		label(REMOVE, _("Remove from banks…")),
		lambda quantity, names: _(
			"Remove {sounds} {of_banks}? A sound whose file is in a directory of a bank will come back "
			"at the next indexing."
		).format(sounds=_sounds(quantity), of_banks=_of_banks(names)),
		_remove,
		"leurs",
	),
	Action("audit", _("Request a full audit"), _audit_question, _ask_audit),
)


# ─── Banques ───────────────────────────────────────────────


def _ask_bank_audit(connection: Connection, banks: list[int], _chosen_list: list[int]) -> str:
	marks = queries.ask_bank_audit(connection, banks)
	return _audit_announcement(len(marks))


def _hide(*, value: bool | None, state: str) -> Callable[[Connection, list[int], list[int]], str]:
	def run(connection: Connection, banks: list[int], _chosen_list: list[int]) -> str:
		changed_list = queries.hide(connection, banks, value=value)
		return _("Artist and title {state} for {banks}.").format(state=state, banks=_banks(len(changed_list)))

	return run


BANKS: tuple[Action, ...] = (
	Action(
		"audit",
		_("Request the full audit of their sounds"),
		lambda quantity, _names: _("Request the full audit of the sounds of {banks}? {recheck}").format(
			banks=_banks(quantity), recheck=RECHECK
		),
		_ask_bank_audit,
	),
	Action(
		"masquer",
		_("Hide the artist and the title"),
		lambda quantity, _names: _("Hide the artist and the title of the sounds of {banks}?").format(
			banks=_banks(quantity)
		),
		_hide(value=True, state=_("hidden")),
	),
	Action(
		"afficher",
		_("Show the artist and the title"),
		lambda quantity, _names: _("Show the artist and the title of the sounds of {banks}?").format(
			banks=_banks(quantity)
		),
		_hide(value=False, state=_("shown")),
	),
	Action(
		"heriter",
		_("Artist and title inherited from the sound"),
		lambda quantity, _names: _("Leave to the sound the hiding of the artist and the title of {banks}?").format(
			banks=_banks(quantity)
		),
		_hide(value=None, state=_("inherited from the sound")),
	),
)

ACTIONS: dict[str, tuple[Action, ...]] = {"sound": SOUNDS, "bank": BANKS}
"""Les actions sur la sélection de chaque liste ; les autres listes ne sélectionnent qu'une ligne."""


def action(category: str, key: str) -> Action:
	action_list = []
	for candidate in ACTIONS[category]:
		if candidate.key == key:
			action_list.append(candidate)
	(found,) = action_list
	return found


def sound_banks(connection: Connection, sounds: list[int]) -> list[int]:
	"""Les banques où figure l'un des sonores, par nom. À appeler dans une transaction."""
	sound_banks = []
	for (bank,) in queries.sound_banks(connection, sounds):
		sound_banks.append(int(str(bank)))
	return sound_banks


def bank_names(connection: Connection, banks: list[int]) -> list[str]:
	"""Les noms des banques, dans l'ordre donné. À appeler dans une transaction."""
	names = {}
	for bank, name in queries.bank_names(connection, banks):
		names[int(str(bank))] = str(name)
	bank_names = []
	for wanted in banks:
		if wanted in names:
			bank_names.append(names[wanted])
	return bank_names
