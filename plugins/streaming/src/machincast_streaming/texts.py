"""Les textes de la diffusion en stream, en anglais, et leur traduction, dans la langue de MachinCast
(https://github.com/dascritch/machincast/issues/386). Le catalogue de MachinCast ne relève que son propre code : le
plugin garde le sien."""

from machincast import i18n

TRANSLATIONS: dict[str, dict[str, str]] = {
	"fr": {
		"Name": "Nom",
		"Live": "Live",
		"the stream is not open on {url}": "le flux n'est pas ouvert sur {url}",
		"the stream is not open on {url}, the relay does not give it back": "le flux n'est pas ouvert sur {url} : le relais ne le redonne pas",
		"the stream is open on {url}, but its title is “{title}” and not “{expected}”": "le flux est ouvert sur {url}, mais son titre est « {title} » et non « {expected} »",
		"Where the listeners hear the stream, optional. By default the address of the relay, as Icecast gives it. It lets the test hear the broadcast, and a refused mount (403) be checked as already taken.": "Où les auditeurs écoutent le flux, facultatif. Par défaut, l'adresse du relais, comme Icecast la donne. Il permet au test d'écouter la diffusion, et de vérifier qu'un point refusé (403) est déjà pris.",
		" s": " s",
		"If the relay refuses the source, error 4xx (password, mount already taken): seconds between two attempts.": "Si le relais refuse la source, erreur 4xx (mot de passe, point de montage déjà pris) : secondes entre deux tentatives.",
		"If the relay breaks down, error 5xx, does not answer or cuts the stream: seconds between two attempts, until it comes back.": "Si le relais est en panne, erreur 5xx, ne répond pas ou coupe le flux : secondes entre deux essais, jusqu'à son retour.",
		"If the relay refuses the source, error 4xx: refused attempts in a row, before giving up.": "Si le relais refuse la source, erreur 4xx : tentatives refusées de suite, avant d'y renoncer.",
		"no sound captured for {seconds:g} seconds": "plus aucun son capté depuis {seconds:g} secondes",
		"the capture loses sound, opened again": "la capture perd du son, rouverte",
		"the capture of the antenna loses sound, even opened again": "la capture de l'antenne perd du son, même rouverte",
		"Alert the failures in the interface": "Alerter les échecs dans l'interface",
		"A banner of the interface tells the failures to connect and the reconnections.": "Un bandeau de l'interface dit les échecs de connexion et les reconnexions.",
		"Test the broadcast": "Tester la diffusion",
		"Discard the changes": "Abandonner les modifications",
		"Output URL": "URL de sortie",
		"Delay after a refusal": "Délai après un refus",
		"Delay after a breakdown": "Délai après une panne",
		"Attempts after a refusal": "Tentatives après un refus",
		"Alerts": "Alertes",
		"Don't test": "Ne pas tester",
		"Testing the broadcast of {host}…": "Test de la diffusion de {host}…",
		"Broadcast failed: {error}": "Diffusion en échec : {error}",
		"The stream is already on air: opening {url} in the listening application.": "Le flux est déjà à l'antenne : ouverture de {url} dans l'application d'écoute.",
		"Broadcast succeeded: the stream opens on the output URL, with a blank and the title “{title}”.": "Diffusion réussie : le flux s'ouvre sur l'URL de sortie, avec un blanc et le titre « {title} ».",
		"Destination “{name}”: the output URL starts with http:// or https://.": "Destination « {name} » : l'URL de sortie commence par http:// ou https://.",
		"Destination “{name}”: the delay between two attempts goes from 1 to 3600 seconds.": "Destination « {name} » : le délai entre deux tentatives va de 1 à 3600 secondes.",
		"Destination “{name}”: the number of attempts goes from 1 to 100.": "Destination « {name} » : le nombre de tentatives va de 1 à 100.",
		"Connection to the streaming server for {name} refused: {reason}. Reconnecting in {delay}": "Connexion au serveur de streaming pour {name} refusé : {reason}. Reconnexion dans {delay}",
		"Trying to connect to the streaming server for {name}": "Tentative de connexion au serveur de streaming pour {name}",
		"Unable to connect to the streaming server for {name}: {reason}": "Impossible de se connecter au serveur de streaming pour {name} : {reason}",
		"streaming: state unwritable: {error}": "streaming : état impossible à écrire : {error}",
		"streaming: incident unwritable: {error}": "streaming : incident impossible à noter : {error}",
		"the mount is already taken by another source: it is on air at {url}": "le point de diffusion est déjà pris par une autre source : il est à l'antenne sur {url}",
		"Copy the output URL": "Copier l'URL de sortie",
		"Open the output URL": "Ouvrir l'URL de sortie",
		"Output URL copied: {url}": "URL de sortie copiée : {url}",
		"Active": "Active",
		"Address": "Adresse",
		"Account": "Compte",
		"Password": "Mot de passe",
		"Format": "Format",
		"Public name": "Nom public",
		"Titles": "Titres",
		"In ISO-8859-1 (Latin-1)": "En ISO-8859-1 (Latin-1)",
		"Titles sent in ISO-8859-1 characters, “–” becoming “-”: a relay set by default gives the titles of"
		" an MP3 or AAC stream to the listeners in this character set, and replaces a missing character with"
		" an HTML entity, “&#8211;”. Unnecessary if the mount of the relay is set in UTF-8,"
		" <charset>UTF-8</charset>.": "Titres envoyés en caractères ISO-8859-1, « – » devenant « - » : un relais au"
		" réglage par défaut donne les titres d'un flux MP3 ou AAC aux auditeurs dans ce jeu de caractères, et"
		" remplace un caractère absent par une entité HTML, « &#8211; ». Inutile si le point de montage du relais"
		" est réglé en UTF-8, <charset>UTF-8</charset>.",
		"Add a destination": "Ajouter une destination",
		"Remove the destination": "Retirer la destination",
		"Save": "Enregistrer",
		"Saved.": "Enregistré.",
		"unchanged": "inchangé",
		"Without database: {error}": "Sans base : {error}",
		"Set in the window of the plugin “Streaming”, menu “Plugins”.": (
			"Réglé dans la fenêtre du plugin « Diffusion en stream », menu « Plugins »."
		),
		"The Icecast relays to which MachinCast sends the on-air sound, captured on the monitoring port of the on-air"
		" sound card, with the public text of each sound as the title. The pre-listen is never streamed. A destination"
		" changed here is read again by MachinCast within a minute.": (
			"Les relais Icecast auxquels MachinCast envoie le son de l'antenne, capté sur le port de monitoring de la"
			" carte de l'antenne, avec le texte public de chaque sonore pour titre. La pré-écoute ne part jamais en"
			" stream. Une destination changée ici est relue par MachinCast en moins d'une minute."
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
		"Bitrate": "Débit",
		"Edit the destination": "Modifier la destination",
		"yes": "oui",
		"no": "non",
		"{mode} {bitrate} kb/s": "{mode} {bitrate} kb/s",
		"{bitrate} kb/s": "{bitrate} kb/s",
		"Removed.": "Retirée.",
		"Remove the destination “{name}”? MachinCast stops sending to it within a minute.": "Retirer la destination « {name} » ? MachinCast cesse de l'envoyer en moins d'une minute.",
		"New destination": "Nouvelle destination",
		"Destination “{name}”": "Destination « {name} »",
		"letters without accent, digits, - and _": "lettres sans accent, chiffres, - et _",
		"MachinCast sends it": "MachinCast l'envoie",
		"http:// or https://, the relay, its port (8000 without a port), then the mount: {example}": "http:// ou https://, le relais, son port (8000 sans port), puis le point de montage : {example}",
		"The account of the source on the relay, most often “{user}”.": "Le compte de la source sur le relais, « {user} » le plus souvent.",
		"Reveal the password": "Révéler le mot de passe",
		"Always a constant bitrate (CBR).": "Toujours en débit constant (CBR).",
		"By default: {name}": "Par défaut : {name}",
		"The public name of the stream, shown by the relay; empty, the public text of the radio, “{name}”.": "Le nom public du flux, que montre le relais ; vide, le texte public de la radio, « {name} ».",
		"Test the connection": "Tester la connexion",
		"Cancel": "Annuler",
		"Continue": "Continuer",
		"To reveal the password of the stream, type the password of your session, the one you use to log in to this computer, in the window that opens next: not the password of the stream.": "Pour révéler le mot de passe du stream, tapez le mot de passe de votre session, celui qui ouvre ce poste, dans la fenêtre qui s'ouvre ensuite : pas le mot de passe du stream.",
		"Password not revealed: the password of the session was not given.": "Mot de passe non révélé : le mot de passe de la session n'a pas été donné.",
		"Testing the connection to {host}…": "Test de la connexion à {host}…",
		"Connection succeeded: the relay accepts the source.": "Connexion réussie : le relais accepte la source.",
		"Connection failed: {error}": "Échec de la connexion : {error}",
		"The connection to the relay has not been tested since the last change. Test it before saving?": "La connexion au relais n'a pas été testée depuis la dernière modification. La tester avant d'enregistrer ?",
		"Without the key parameters.key, a renamed destination needs its password typed again.": "Sans la clé parameters.key, une destination renommée demande de retaper son mot de passe.",
		"Check the account and the password of the source.": "Vérifiez le compte et le mot de passe de la source.",
		"The mount may already be taken, by MachinCast itself if the destination is active and on air.": "Le point de montage est peut-être déjà pris, par MachinCast lui-même si la destination est active et à l'antenne.",
		"Check the mount, after the relay in the address.": "Vérifiez le point de montage, après le relais dans l'adresse.",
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
