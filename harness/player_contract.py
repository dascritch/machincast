"""Le code Python des contrats des échanges avec Machin player (https://github.com/dascritch/machincast/issues/1088) et avec
Machin cast (https://github.com/dascritch/machincast/issues/1153).

« python -m harness.player_contract » régénère le module et les types de chaque contrat, player_pb2.py et player_pb2.pyi à
partir de player.proto. Il demande grpcio-tools, une dépendance de développement ; installer MachinCast n'en a pas besoin,
le code généré est versionné.
"""

import subprocess
import sys
from pathlib import Path

SOURCES = Path(__file__).resolve().parents[1] / "src"
PROTOCOL = Path("machincast") / "shared" / "protocol"
CONTRACTS = (PROTOCOL / "player.proto", PROTOCOL / "cast.proto")
GENERATED = (
	PROTOCOL / "player_pb2.py",
	PROTOCOL / "player_pb2.pyi",
	PROTOCOL / "cast_pb2.py",
	PROTOCOL / "cast_pb2.pyi",
)


def generate(destination: Path) -> None:
	"""Écrit sous destination le code des contrats, à la place qu'il a dans src/ ; CalledProcessError si l'un est
	invalide, protoc ayant dit pourquoi sur la sortie d'erreur."""
	command = [
		sys.executable,
		"-m",
		"grpc_tools.protoc",
		f"--proto_path={SOURCES}",
		f"--python_out={destination}",
		f"--pyi_out={destination}",
		*[str(contract) for contract in CONTRACTS],
	]
	subprocess.run(command, check=True, timeout=60)


if __name__ == "__main__":
	generate(SOURCES)
