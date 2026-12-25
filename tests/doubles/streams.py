"""Doublure en mémoire du port du test d'un flux (machincast.interface.stream_port), sans GStreamer ni réseau
(https://github.com/dascritch/machincast/issues/1015)."""

from datetime import timedelta

from machincast.interface.stream_port import Heard, StreamFailure

MP3 = Heard(timedelta(seconds=2), "MPEG-1 Layer 3 (MP3)", 224_000)
"""Un flux qui a donné deux secondes de son."""


class InMemoryStream:
	"""Un flux qui a donné ce que le test y met."""

	def __init__(self, heard: Heard) -> None:
		self.heard = heard
		self.problem: str | None = None
		"""L'erreur qui a arrêté le flux."""
		self.closed = False

	def read(self) -> Heard:
		if self.problem is not None:
			raise StreamFailure(self.problem)
		return self.heard

	def close(self) -> None:
		self.closed = True


class InMemoryStreams:
	"""Adaptateur en mémoire pour StreamPort : toute adresse y répond de même."""

	def __init__(self, heard: Heard = MP3) -> None:
		self.heard = heard
		self.opened: list[InMemoryStream] = []

	def open(self, address: str) -> InMemoryStream:
		if "://" not in address:
			raise StreamFailure(f"« {address} » n'est pas une adresse.")
		stream = InMemoryStream(self.heard)
		self.opened.append(stream)
		return stream
