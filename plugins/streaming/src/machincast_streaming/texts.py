"""Les textes de la diffusion en stream, en anglais, et leur traduction, dans la langue de MachinCast
(https://github.com/dascritch/machincast/issues/386). Le catalogue de MachinCast ne relève que son propre code : le
plugin garde le sien."""

from machincast import i18n

TRANSLATIONS: dict[str, dict[str, str]] = {
	"fr": {
		"Name": "Nom",
		"Active": "Active",
		"Address": "Adresse",
		"Account": "Compte",
		"Password": "Mot de passe",
		"Format": "Format",
		"Mode": "Mode",
		"Bitrate (kb/s)": "Débit (kb/s)",
		"Public name": "Nom public",
		"Add a destination": "Ajouter une destination",
		"Remove the destination": "Retirer la destination",
		"Save": "Enregistrer",
		"Saved.": "Enregistré.",
		"unchanged": "inchangé",
		"Without database: {error}": "Sans base : {error}",
		"Set in the window of the plugin “Streaming”, menu “Plugins”.": (
			"Réglé dans la fenêtre du plugin « Diffusion en stream », menu « Plugins »."
		),
		"The Icecast relays to which Machin player sends the on-air sound, captured on the monitoring port of the on-air"
		" sound card, with the public text of each sound as the title. The pre-listen is never streamed. A destination"
		" changed here is read again by Machin player within a minute.": (
			"Les relais Icecast auxquels Machin player envoie le son de l'antenne, capté sur le port de monitoring de la"
			" carte de l'antenne, avec le texte public de chaque sonore pour titre. La pré-écoute ne part jamais en"
			" stream. Une destination changée ici est relue par Machin player en moins d'une minute."
		),
		"Destination “{name}”: a name has only letters without accent, digits, - and _.": (
			"Destination « {name} » : un nom n'a que des lettres sans accent, des chiffres, - et _."
		),
		"Destination “{name}”: the address starts with http:// or https://, then the relay and the mount.": (
			"Destination « {name} » : l'adresse commence par http:// ou https://, puis le relais et le point de montage."
		),
		"Destination “{name}”: unknown format.": "Destination « {name} » : format inconnu.",
		"Destination “{name}”: unknown mode.": "Destination « {name} » : mode inconnu.",
		"Destination “{name}”: a bounded variable bitrate is only possible in Ogg Vorbis.": (
			"Destination « {name} » : un débit variable borné n'est possible qu'en Ogg Vorbis."
		),
		"Destination “{name}”: a bitrate goes from 8 to 320 kb/s.": (
			"Destination « {name} » : un débit va de 8 à 320 kb/s."
		),
		"Destination “{name}”: the account of the source is missing.": (
			"Destination « {name} » : le compte de la source manque."
		),
		"Two destinations are called “{name}”.": "Deux destinations s'appellent « {name} ».",
		"“{name}”: {reason}": "« {name} » : {reason}",
		"the relay cannot be reached: {error}": "le relais ne se joint pas : {error}",
		"the relay does not answer: {error}": "le relais ne répond pas : {error}",
		"the relay refused the source: {status} {reason}": "le relais refuse la source : {status} {reason}",
		"the relay refused the title: {status} {reason}": "le relais refuse le titre : {status} {reason}",
		"the relay cut the source: {error}": "le relais a coupé la source : {error}",
		"connection closed": "connexion fermée",
		"answer too long": "réponse trop longue",
		"unexpected answer: {line}": "réponse inattendue : {line}",
		"the encoding pipeline does not start": "le pipeline d'encodage ne démarre pas",
		"the capture of the on-air sound has given nothing": "la capture du son de l'antenne n'a rien donné",
		"streaming: destinations unreadable: {error}": "diffusion en stream : destinations illisibles : {error}",
	}
}


def t(text: str) -> str:
	"""Le texte dans la langue de MachinCast, sinon en anglais."""
	return TRANSLATIONS.get(i18n.current(), {}).get(text, text)
