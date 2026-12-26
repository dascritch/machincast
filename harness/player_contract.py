"""Le code Python du contrat des échanges avec Machin player (https://github.com/dascritch/machincast/issues/1088).

« python -m harness.player_contract » régénère player_pb2.py et player_pb2.pyi à partir de player.proto. Il demande
grpcio-tools, une dépendance de développement ; installer MachinCast n'en a pas besoin, le code généré est versionné.
"""

import subprocess
import sys
from pathlib import Path

SOURCES = Path(__file__).resolve().parents[1] / "src"
CONTRACT = Path("machincast") / "shared" / "protocol" / "player.proto"
GENERATED = (CONTRACT.with_name("player_pb2.py"), CONTRACT.with_name("player_pb2.pyi"))


def generate(destination: Path) -> None:
	"""Écrit sous destination le code du contrat, à la place qu'il a dans src/ ; CalledProcessError si le contrat est
	invalide, protoc ayant dit pourquoi sur la sortie d'erreur."""
	command = [
		sys.executable,
		"-m",
		"grpc_tools.protoc",
		f"--proto_path={SOURCES}",
		f"--python_out={destination}",
		f"--pyi_out={destination}",
		str(CONTRACT),
	]
	subprocess.run(command, check=True, timeout=60)


if __name__ == "__main__":
	generate(SOURCES)
