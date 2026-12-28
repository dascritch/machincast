"""La signature d'une demande à un stockage S3, « AWS Signature Version 4 »
(https://docs.aws.amazon.com/AmazonS3/latest/API/sig-v4-header-based-auth.html).

La clé secrète ne part jamais : elle signe la demande, dont la signature ne vaut qu'un quart d'heure, et pour ce contenu.
"""

import hashlib
import hmac
from collections.abc import Mapping
from dataclasses import dataclass, field
from datetime import UTC, datetime
from urllib.parse import quote, unquote, urlsplit

ALGORITHM = "AWS4-HMAC-SHA256"
SERVICE = "s3"
UNRESERVED = "/-_.~"
"""Ce que l'adresse d'un objet garde tel quel, avec les lettres et les chiffres."""


@dataclass(frozen=True)
class Key:
	identifier: str
	secret: str = field(repr=False)
	region: str


def encoded(path: str) -> str:
	"""Le chemin d'une adresse, tel que S3 le signe."""
	return (quote(unquote(path), safe=UNRESERVED)) or ("/")


def _hmac(key: bytes, text: str) -> bytes:
	return hmac.new(key, text.encode(), hashlib.sha256).digest()


def signed(key: Key, method: str, url: str, headers: Mapping[str, str], body: bytes, now: datetime) -> dict[str, str]:
	"""Les en-têtes de la demande, avec ceux de sa signature ; url, sans argument, est déjà encodée."""
	address = urlsplit(url)
	moment = now.astimezone(UTC)
	stamp, day = f"{moment:%Y%m%dT%H%M%SZ}", f"{moment:%Y%m%d}"
	digest = hashlib.sha256(body).hexdigest()
	found = {**headers, "x-amz-content-sha256": digest, "x-amz-date": stamp}
	canonical = {"host": address.netloc}
	for name, value in found.items():
		canonical[name.lower()] = value.strip()
	names = ";".join(sorted(canonical))
	lines = [f"{name}:{canonical[name]}\n" for name in sorted(canonical)]
	request = "\n".join([method, address.path, "", "".join(lines), names, digest])
	scope = f"{day}/{key.region}/{SERVICE}/aws4_request"
	to_sign = "\n".join([ALGORITHM, stamp, scope, hashlib.sha256(request.encode()).hexdigest()])
	signing = f"AWS4{key.secret}".encode()
	for part in (day, key.region, SERVICE, "aws4_request"):
		signing = _hmac(signing, part)
	signature = _hmac(signing, to_sign).hex()
	found["Authorization"] = (
		f"{ALGORITHM} Credential={key.identifier}/{scope}, SignedHeaders={names}, Signature={signature}"
	)
	return found
