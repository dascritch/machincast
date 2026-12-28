"""Les textes du plugin « push_sftp », en anglais, et leur traduction, dans la langue de MachinCast."""

from machincast import i18n

TRANSLATIONS: dict[str, dict[str, str]] = {
	"fr": {
		"SFTP": "SFTP",
		"not an SFTP address, {example}: {url}": "pas une adresse SFTP, {example} : {url}",
		"placed in {directory}, on {host}": "déposé dans {directory}, sur {host}",
		"{host} shows the fingerprint {fingerprint}: check it with your partner, then paste it in “Fingerprint of the"
		" server”": (
			"{host} montre l'empreinte {fingerprint} : la vérifier auprès du partenaire, puis la coller dans « Empreinte"
			" du serveur »"
		),
		"{host} shows another fingerprint, {fingerprint}: nothing is sent; ask your partner whether the server changed": (
			"{host} montre une autre empreinte, {fingerprint} : rien n'est envoyé ; demander au partenaire si le serveur"
			" a changé"
		),
		"the server refuses the account “{account}”: check its password, or its key": (
			"le serveur refuse le compte « {account} » : vérifier son mot de passe, ou sa clé"
		),
		"directory not found on the server: {directory}": "répertoire introuvable sur le serveur : {directory}",
		"the account “{account}” cannot write in {directory}": (
			"le compte « {account} » ne peut pas écrire dans {directory}"
		),
		"no answer in {seconds:g} seconds": "pas de réponse en {seconds:g} secondes",
		"private key that cannot be read: {error}": "clé privée illisible : {error}",
		"Username": "Identifiant",
		"Password": "Mot de passe",
		"empty with an SSH key": "vide avec une clé SSH",
		"Fingerprint of the server": "Empreinte du serveur",
		"Generate an SSH key": "Générer une clé SSH",
		"Copy the public key": "Copier la clé publique",
		"Public key, to give to your partner, for the file authorized_keys of the account:\n{key}": (
			"Clé publique, à donner au partenaire, pour le fichier authorized_keys du compte :\n{key}"
		),
		"New SSH key: save the destination, then give its public key to your partner.": (
			"Nouvelle clé SSH : enregistrer la destination, puis donner sa clé publique au partenaire."
		),
		"Public key copied.": "Clé publique copiée.",
	},
}


def t(text: str) -> str:
	return TRANSLATIONS.get(i18n.current(), {}).get(text, text)
