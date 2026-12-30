"""Port de la base pour Machin prepare (https://github.com/dascritch/machincast/issues/372).

Tout ce que l'assistant lit ou écrit en base passe par ce port, en valeurs métier : jamais de connexion ni de ligne
psycopg. Ce que le scénario d'usage crée est décrit par un Plan, que le code métier (machincast.prepare.creation)
construit sans entrée-sortie et que l'adaptateur écrit en une seule transaction.

Un adaptateur le réalise en production, PostgresRepository (machincast.prepare.prepare_postgres), et la suite de contrat
(tests/contrat) le vérifie aussi sur le faux en mémoire de tests/doubles/prepare.py.

Ce module n'importe ni psycopg ni la base : il se charge seul.
"""

from dataclasses import dataclass
from pathlib import Path
from typing import NamedTuple, Protocol

from machincast.prepare.scenarios import Bank


class RepositoryError(Exception):
	"""Ce que la base n'a pas pu faire, dit pour l'installateur."""


@dataclass(frozen=True)
class BankPlan:
	"""Une banque à créer, sous ce nom, sur ce répertoire s'il y en a un."""

	name: str
	bank: Bank
	directory: str | None


@dataclass(frozen=True)
class StreamPlan:
	"""Un feed à cette adresse, avec son stream actif."""

	name: str
	url: str


@dataclass(frozen=True)
class EventPlan:
	"""Un événement à créer : ses éléments sont le nom canonique d'une banque du plan, ou un stream."""

	name: str
	created_for: str
	"""Le nom canonique, en anglais, de l'événement : la marque de sa création par l'assistant."""
	priority: str
	station_id: bool
	items: tuple[str | StreamPlan, ...]
	fallback: str | None = None
	"""Le nom canonique de l'événement de secours quand un stream de la liste est perdu."""
	night: bool = False
	"""Un événement de nuit, tous les jours de 22 h 30 à 6 h 30."""


@dataclass(frozen=True)
class Plan:
	banks: tuple[BankPlan, ...]
	events: tuple[EventPlan, ...]


class ActiveFile(NamedTuple):
	"""Un sonore actif d'un répertoire de banque."""

	bank: str
	directory: str
	file: str


class PrepareRepository(Protocol):
	"""Ce que Machin prepare attend de la base de production."""

	def create(self, plan: Plan) -> None:
		"""Écrit le plan en une seule transaction ; lève RepositoryError, rien n'étant alors écrit."""
		...

	def is_fresh(self) -> bool:
		"""La base est jointe et n'a ni banque, ni événement, ni sonore, ni séquence ; injoignable, elle ne l'est pas."""
		...

	def active_files(self) -> list[ActiveFile]:
		"""Les sonores actifs des répertoires des banques."""
		...

	def start_over(self) -> None:
		"""Vide la base et la remet à neuf : son schéma, sans donnée ; lève RepositoryError."""
		...

	def restore(self, dump: Path) -> None:
		"""Remplace la base par cette sauvegarde ; lève RepositoryError, la base étant alors remise à neuf."""
		...
