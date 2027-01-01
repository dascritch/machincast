"""L'avancement d'une simulation, ou de son export en son, sur la sortie standard, pour l'interface."""

import sys
from datetime import datetime


class Progress:
	"""Compte sur la sortie standard la part faite de la période, en pour cent, une ligne à chaque changement : l'onglet
	Simulation de l'interface en tire sa barre de progression (https://github.com/dascritch/machincast/issues/996)."""

	def __init__(self, start: datetime, end: datetime) -> None:
		self.start = start
		self.period = end - start
		self.percent = -1

	def __call__(self, instant: datetime) -> None:
		percent = 100 * (instant - self.start) // self.period
		if percent > self.percent:
			self.percent = percent
			sys.stdout.write(f"{percent}\n")
			sys.stdout.flush()
