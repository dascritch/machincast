"""Les textes du plugin « push_email », en anglais, et leur traduction, dans la langue de MachinCast."""

from machincast import i18n

TRANSLATIONS: dict[str, dict[str, str]] = {
	"fr": {
		"E-mail": "E-mail",
		"give the address of the sender": "donner l'adresse de l'expéditeur",
		"the server refuses the account “{account}”: {said}": "le serveur refuse le compte « {account} » : {said}",
		"the certificate of {host} is not valid: {said}": "le certificat de {host} n'est pas valide : {said}",
		"See the attached files, or the version in HTML.": "Voir les pièces jointes, ou la version en HTML.",
		"Sending server (SMTP)": "Serveur d'envoi (SMTP)",
		"Port": "Port",
		"Encryption": "Chiffrement",
		"None: the password travels in clear": "Aucun : le mot de passe passe en clair",
		"Username": "Identifiant",
		"empty for a server that asks for none": "vide pour un serveur qui n'en demande pas",
		"Password": "Mot de passe",
		"Sender": "Expéditeur",
		"Recipients": "Destinataires",
		"separated by commas; they do not see each other": "séparés de virgules ; ils ne se voient pas",
		"Subject": "Objet",
		"or the document {name}": "ou le document {name}",
	},
}


def t(text: str) -> str:
	return TRANSLATIONS.get(i18n.current(), {}).get(text, text)
