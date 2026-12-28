"""Les textes du plugin « push_email », en anglais, et leur traduction, dans la langue de MachinCast."""

from machincast import i18n

TRANSLATIONS: dict[str, dict[str, str]] = {
	"fr": {
		"E-mail": "E-mail",
		"give the address of the sender, and those of the recipients": (
			"donner l'adresse de l'expéditeur, et celles des destinataires"
		),
		"nothing to send, the documents are empty": "rien à envoyer, les documents sont vides",
		"sent to {count} recipient(s)": "parti à {count} destinataire(s)",
		"refused: {address}, {reason}": "refusé : {address}, {reason}",
		"the server refuses the account “{account}”: check its password": (
			"le serveur refuse le compte « {account} » : vérifier son mot de passe"
		),
		"the certificate of {host} is not valid: {reason}": "le certificat de {host} n'est pas valide : {reason}",
		"This message is in HTML.": "Ce message est en HTML.",
		"Attached: {names}": "En pièce jointe : {names}",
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
