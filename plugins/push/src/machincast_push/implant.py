"""L'implant PHP du plugin « push » : un petit script, posé sur un site, qui y dépose les documents de MachinCast
(https://github.com/dascritch/machincast/issues/665).

La fenêtre du plugin génère, pour une destination, un script PHP d'un seul fichier, implant_machincast_XXXX.php (XXXX : 4
caractères \\w au hasard), à placer par le technicien dans le répertoire de son choix sur le serveur web. Le script
embarque la clé publique Ed25519 de cette destination et son jeton de 8 caractères \\w ; la clé privée et le jeton restent
chiffrés en base, secrets de la destination.

Le script n'accepte que POST, avec pour seul argument de requête le jeton, ?XXXXXXXX. Le corps est un objet JSON,
{"files": {"onair.xml": "<contenu en base64>"}} ; l'en-tête X-MachinCast-Time donne l'heure de l'envoi, en secondes
Unix, et X-MachinCast-Signature la signature Ed25519, en base64, de « heure\\ncorps ». Il refuse un envoi de plus de
WINDOW secondes d'écart avec son horloge, un corps de plus de LONGEST_BODY octets, et tout nom de fichier qui ne suit
pas FILE_NAME ; il n'écrit rien tant que tout n'est pas valide, puis remplace chaque fichier d'un coup, dans son propre
répertoire, jamais ailleurs. PHP 7.2 au moins, avec sodium, présent par défaut.

Le script porte sa version, VERSION, qu'il donne dans l'en-tête VERSION_HEADER de sa réponse à un envoi authentifié et
réussi, et à lui seul (https://github.com/dascritch/machincast/issues/781) : un implant d'avant ne la donne pas, il est
de la version FIRST_VERSION. Une destination garde la version de l'implant généré pour elle ; un implant plus ancien
que VERSION est à regénérer, puis à remplacer sur le serveur. VERSION ne change qu'avec le script, et CHANGES dit
pourquoi : une faille corrigée, un autre algorithme de signature…
"""

import base64
import json
import re
import secrets
import string
from dataclasses import dataclass

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from cryptography.hazmat.primitives.serialization import Encoding, NoEncryption, PrivateFormat, PublicFormat

WORD = string.ascii_letters + string.digits + "_"
"""Les caractères de \\w, en ASCII."""
SCRIPT = re.compile(r"^implant_machincast_\w{4}\.php$", re.ASCII)
TOKEN = re.compile(r"^\w{8}$", re.ASCII)
FILE_NAME = re.compile(r"^\w{4,16}\.(xml|json|html|svg|csv|jpg|ics)$", re.ASCII)
"""Les fichiers que l'implant accepte de déposer."""
WINDOW = 300
"""L'écart le plus grand, en secondes, entre l'heure d'un envoi et l'horloge du serveur."""
LONGEST_BODY = 10 * 1024 * 1024
TIME_HEADER = "X-MachinCast-Time"
SIGNATURE_HEADER = "X-MachinCast-Signature"
VERSION_HEADER = "X-MachinCast-Implant-Version"
"""L'en-tête de la réponse de l'implant qui donne sa version, à un envoi authentifié et réussi."""
FIRST_VERSION = 1
"""La version d'un implant qui ne donne pas la sienne, généré avant https://github.com/dascritch/machincast/issues/781."""
VERSION = 2
"""La version du script que le plugin génère : elle change avec lui."""
CHANGES = {
	2: "the implant tells its version, so that MachinCast knows when to replace it.",
}
"""Pourquoi remplacer un implant plus ancien : ce qu'apporte chaque version, en anglais, traduit par texts.t."""


def changes_since(version: int) -> list[tuple[int, str]]:
	"""Ce qu'apportent les versions venues après celle-ci, de la plus ancienne à la plus récente."""
	found = []
	for number in sorted(CHANGES):
		if number > version:
			found.append((number, CHANGES[number]))
	return found


@dataclass(frozen=True)
class Implant:
	"""Un implant : le nom de son script, son jeton, et sa paire de clés Ed25519, brutes, en base64."""

	name: str
	token: str
	private_key: str
	public_key: str


def _word(length: int) -> str:
	found = ""
	while len(found) < length:
		found += secrets.choice(WORD)
	return found


def new_implant() -> Implant:
	"""Un nouvel implant : son nom et son jeton au hasard, et une nouvelle paire de clés."""
	private = Ed25519PrivateKey.generate()
	private_bytes = private.private_bytes(Encoding.Raw, PrivateFormat.Raw, NoEncryption())
	public_bytes = private.public_key().public_bytes(Encoding.Raw, PublicFormat.Raw)
	return Implant(
		name=f"implant_machincast_{_word(4)}.php",
		token=_word(8),
		private_key=base64.b64encode(private_bytes).decode("ascii"),
		public_key=base64.b64encode(public_bytes).decode("ascii"),
	)


def payload(files: dict[str, bytes]) -> bytes:
	"""Le corps d'un envoi : chaque fichier par son nom, son contenu en base64."""
	encoded = {}
	for name, content in files.items():
		encoded[name] = base64.b64encode(content).decode("ascii")
	return json.dumps({"files": encoded}).encode("utf-8")


def signature(private_key: str, instant: int, body: bytes) -> str:
	"""La signature Ed25519, en base64, de « heure\\ncorps »."""
	private = Ed25519PrivateKey.from_private_bytes(base64.b64decode(private_key))
	return base64.b64encode(private.sign(f"{instant}\n".encode("ascii") + body)).decode("ascii")


def signed_headers(private_key: str, instant: int, body: bytes) -> dict[str, str]:
	return {
		"Content-Type": "application/json",
		TIME_HEADER: str(instant),
		SIGNATURE_HEADER: signature(private_key, instant, body),
	}


PHP = r"""<?php
// Implant MachinCast : dépose dans ce répertoire les documents que le plugin « push » de MachinCast lui envoie
// (https://github.com/dascritch/machincast/issues/665). Généré pour une seule destination ; ne pas le modifier : sa clé publique
// et son jeton n'ont de sens qu'avec ceux que MachinCast garde. Seuls POST, le jeton en argument et une signature
// Ed25519 valide, de moins de 5 minutes, sont acceptés ; seuls les fichiers aux noms \w{4,16}.(xml|json|html|svg|csv|jpg|ics)
// sont écrits, ici, jamais ailleurs. Sa version, donnée à un envoi authentifié réussi, dit à MachinCast quand le
// remplacer (https://github.com/dascritch/machincast/issues/781).

const MACHINCAST_IMPLANT_VERSION = @VERSION@;
const MACHINCAST_PUBLIC_KEY = '@PUBLIC_KEY@';
const MACHINCAST_TOKEN = '@TOKEN@';
const MACHINCAST_WINDOW = @WINDOW@;
const MACHINCAST_LONGEST_BODY = @LONGEST_BODY@;
const MACHINCAST_FILE_NAME = '/^\w{4,16}\.(xml|json|html|svg|csv|jpg|ics)$/';

function machincast_refuse(int $code, string $reason): void
{
	http_response_code($code);
	header('Content-Type: text/plain; charset=utf-8');
	echo $reason, "\n";
	exit;
}

if (($_SERVER['REQUEST_METHOD'] ?? '') !== 'POST') {
	header('Allow: POST');
	machincast_refuse(405, 'POST only');
}
$query = $_SERVER['QUERY_STRING'] ?? '';
if ((preg_match('/^\w{8}$/', $query) !== 1) || (!hash_equals(MACHINCAST_TOKEN, $query))) {
	machincast_refuse(403, 'forbidden');
}
$time = $_SERVER['HTTP_X_MACHINCAST_TIME'] ?? '';
$signature = base64_decode($_SERVER['HTTP_X_MACHINCAST_SIGNATURE'] ?? '', true);
if ((preg_match('/^\d{1,12}$/', $time) !== 1) || (abs(time() - (int) $time) > MACHINCAST_WINDOW)) {
	machincast_refuse(403, 'forbidden');
}
$body = file_get_contents('php://input', false, null, 0, MACHINCAST_LONGEST_BODY + 1);
if (($body === false) || (strlen($body) > MACHINCAST_LONGEST_BODY)) {
	machincast_refuse(413, 'too large');
}
if (
	($signature === false)
	|| (strlen($signature) !== SODIUM_CRYPTO_SIGN_BYTES)
	|| (!sodium_crypto_sign_verify_detached($signature, $time . "\n" . $body, base64_decode(MACHINCAST_PUBLIC_KEY)))
) {
	machincast_refuse(403, 'forbidden');
}
$request = json_decode($body, true);
if ((!is_array($request)) || (!isset($request['files'])) || (!is_array($request['files'])) || ($request['files'] === [])) {
	machincast_refuse(400, 'no files');
}
$contents = [];
foreach ($request['files'] as $name => $encoded) {
	if ((!is_string($name)) || (preg_match(MACHINCAST_FILE_NAME, $name) !== 1) || (!is_string($encoded))) {
		machincast_refuse(400, 'invalid file name');
	}
	$content = base64_decode($encoded, true);
	if ($content === false) {
		machincast_refuse(400, 'invalid content');
	}
	$contents[$name] = $content;
}
foreach ($contents as $name => $content) {
	$temporary = tempnam(__DIR__, '.machincast');
	if (($temporary === false) || (file_put_contents($temporary, $content) === false)) {
		machincast_refuse(500, 'not written');
	}
	chmod($temporary, 0644);
	if (!rename($temporary, __DIR__ . '/' . $name)) {
		@unlink($temporary);
		machincast_refuse(500, 'not written');
	}
}
header('Content-Type: text/plain; charset=utf-8');
header('X-MachinCast-Implant-Version: ' . MACHINCAST_IMPLANT_VERSION);
echo 'OK ', count($contents), "\n";
"""


def script(implant: Implant) -> str:
	"""Le script PHP de l'implant, sa clé publique et son jeton embarqués."""
	found = PHP
	for marker, value in (
		("@VERSION@", str(VERSION)),
		("@PUBLIC_KEY@", implant.public_key),
		("@TOKEN@", implant.token),
		("@WINDOW@", str(WINDOW)),
		("@LONGEST_BODY@", str(LONGEST_BODY)),
	):
		found = found.replace(marker, value)
	return found
