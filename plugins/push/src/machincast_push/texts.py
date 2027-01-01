"""Les textes du plugin « push », en anglais, et leur traduction, dans la langue de MachinCast
(https://github.com/dascritch/machincast/issues/123). Le catalogue de MachinCast ne relève que son propre code : le
plugin garde le sien."""

from machincast import i18n

TRANSLATIONS: dict[str, dict[str, str]] = {
	"fr": {
		"Grid, in hour grid (HTML)": "Grille, en grille horaire (HTML)",
		"Programme schedule": "Grille des programmes",
		"Week of {day}": "Semaine du {day}",
		" (rerun of {day})": " (rediffusion du {day})",
		# Rendu et envois
		"Push": "Push",
		"HTTP": "HTTP",
		"invalid file name: {name}": "nom de fichier invalide : {name}",
		"MachinCast never writes a sound file: {name}": "MachinCast n'écrit jamais un fichier sonore : {name}",
		"not an address like {example}: {url}": "pas une adresse comme {example} : {url}",
		"no recipient": "aucun destinataire",
		"give the contact who removes a person, with an address or a number": (
			"donner le contact qui désinscrit une personne, avec une adresse ou un numéro"
		),
		"To stop receiving these messages, ask {contact}.": (
			"Pour ne plus recevoir ces messages, s'adresser à {contact}."
		),
		"Contact to unsubscribe": "Contact pour se désinscrire",
		"sent to {count} recipient(s)": "parti à {count} destinataire(s)",
		"nothing to send, the documents are empty": "rien à envoyer, les documents sont vides",
		"published": "publié",
		"not published, less than {minutes} minutes after the last": (
			"pas publié, moins de {minutes} minutes après le dernier"
		),
		"{account}; a trial publishes nothing": "{account} ; un essai ne publie rien",
		"“{destination}” publishes texts, in .txt, and images, in .jpg, .jpeg, .png or .webp: {name}": (
			"« {destination} » publie des textes, en .txt, et des images, en .jpg, .jpeg, .png ou .webp : {name}"
		),
		"At most one message per": "Au plus un message par",
		"The address contains a password, which would be stored in clear: remove it, and use the field for it.": (
			"L'adresse contient un mot de passe, qui serait enregistré en clair : le retirer, et le donner dans son champ."
		),
		"{mode} (plugin not enabled)": "{mode} (plugin non activé)",
		"the plugin of the sending mode “{mode}” is not enabled": "le plugin du mode d'envoi « {mode} » n'est pas activé",
		"{destinations}: {reason}": "{destinations} : {reason}",
		"Test the destination": "Tester la destination",
		"Sends a small trial document, machincast_test.json, to check that it gets through": (
			"Envoie un petit document d'essai, machincast_test.json, pour vérifier que la communication passe"
		),
		"Create a destination with “➕ New destination…”, or choose one, to set it.": (
			"Créez une destination par « ➕ Nouvelle destination… », ou choisissez-en une, pour la régler."
		),
		"Create a publication with “➕ New publication…”, or choose one, to set it.": (
			"Créez une publication par « ➕ Nouvelle publication… », ou choisissez-en une, pour la régler."
		),
		"site web": "site web",
		"Name": "Nom",
		"Name of the destination, to find it again, for instance “site web”:": (
			"Nom de la destination, pour s'y retrouver, par exemple « site web » :"
		),
		"Create or choose a destination first.": "Créez d'abord une destination, ou choisissez-en une.",
		"A destination is where and how to send; a publication, the documents to push, when, and to which"
		" destinations. At each change of event or title, MachinCast renders the documents of each enabled"
		" publication, and sends to each of its destinations those that changed. The secrets are encrypted in"
		" the database.": (
			"Une destination, c'est où et comment envoyer ; une publication, les documents à pousser, quand, et à"
			" quelles destinations. À chaque changement d'événement ou de titre, MachinCast rend les documents de"
			" chaque publication active, et envoie à chacune de ses destinations ceux qui ont changé. Les secrets sont"
			" chiffrés en base."
		),
		"line {line}: {reason}": "ligne {line} : {reason}",
		"not an absolute path: {path}": "pas un chemin absolu : {path}",
		"file larger than 10 MiB: {path}": "fichier de plus de 10 Mio : {path}",
		"file not readable: {error}": "fichier illisible : {error}",
		"push: the destination “{name}” failed": "push : la destination « {name} » a échoué",
		"push: the antenna could not be read": "push : l'antenne n'a pu être lue",
		"push: the antenna could not be read: {error}": "push : l'antenne n'a pu être lue : {error}",
		# Fenêtre
		"Publications": "Publications",
		"Destinations": "Destinations",
		"Delete": "Supprimer",
		"Delete the destination": "Supprimer la destination",
		"Delete the destination “{name}”?\nIt will receive nothing more, not even a sending that is waiting.": (
			"Supprimer la destination « {name} » ?\nElle ne recevra plus rien, même un envoi qui attend."
		),
		"Publications that send it their documents: {names}.": "Publications qui lui envoient leurs documents : {names}.",
		"Delete the publication": "Supprimer la publication",
		"Delete the publication “{name}”?\nIts documents and their templates are deleted with it, and are sent no more.": (
			"Supprimer la publication « {name} » ?\nSes documents et leurs templates sont supprimés avec elle, et ne partent"
			" plus."
		),
		"Save": "Enregistrer",
		"Preview": "Aperçu",
		"“{name}” is not a free name": "« {name} » n'est pas un nom libre",
		"Saved. MachinCast takes it at its next sending.": ("Enregistré. MachinCast le prend à son prochain envoi."),
		"Saved. MachinCast takes it without restarting: what waits leaves to the destination as it is now,"
		" and all its documents leave again at the next change.": (
			"Enregistré. MachinCast la prend sans redémarrer : ce qui attend part vers la destination telle"
			" qu'elle est maintenant, et tous ses documents repartent au prochain changement."
		),
		"push: the destination “{name}” is not read again: {error}": (
			"push : la destination « {name} » n'est pas relue : {error}"
		),
		"push: “{name}” was deleted, its sending is dropped": (
			"push : « {name} » a été supprimée, son envoi est abandonné"
		),
		"Sending…": "Envoi…",
		"Not sent: {reason}": "Non envoyé : {reason}",
		"Sent: {reason}": "Envoyé : {reason}",
		"The antenna cannot be read: {error}": "L'antenne ne peut être lue : {error}",
		# Publications
		"New publication…": "Nouvelle publication…",
		"New publication": "Nouvelle publication",
		"Name of the publication (letters, digits, _ and -):": "Nom de la publication (lettres, chiffres, _ et -) :",
		"Enabled: MachinCast sends at each trigger": "Active : MachinCast envoie à chaque déclenchement",
		"Trigger": "Déclencheur",
		"At each change of event or title": "À chaque changement d'événement ou de titre",
		"At each change of the grid, and every hour": "À chaque changement de la grille, et chaque heure",
		"At each incident": "À chaque incident",
		"Alerts": "Alertes",
		"Contact": "Contact",
		"By": "Par",
		"Start": "Début",
		"End": "Fin",
		"Daily report": "Bilan quotidien",
		"alert": "alerte",
		"end": "fin",
		"report": "bilan",
		"New contact": "Nouveau contact",
		"Edit the contact…": "Modifier le contact…",
		"Test the contact": "Tester le contact",
		"Add the contacts to warn of a broadcast incident, then tick when: a tick is saved at once.": (
			"Ajouter les contacts à prévenir d'un incident de diffusion, puis cocher quand : une coche s'enregistre aussitôt."
		),
		"To warn someone, enable a plugin that sends messages, such as E-mail for Push, Signal for Push or Slack for Push:"
		" File → Broadcast service settings…, “Plugins” tab.": (
			"Pour prévenir quelqu'un, activer un plugin qui envoie des messages, comme E-mail pour Push, Signal pour Push ou"
			" Slack pour Push : Fichier → Paramètres du service…, onglet « Plugins »."
		),
		"At the end of an incident": "À la fin d'un incident",
		"Every day, the report of the incidents": "Chaque jour, le bilan des incidents",
		"Send also a day without incident nor warning": "Envoyer aussi un jour sans incident ni alerte",
		"At most one sending every": "Au plus un envoi toutes les",
		" minutes": " minutes",
		"The incidents of the meantime leave together, in the next sending": (
			"Les incidents d'entre-temps partent ensemble, à l'envoi suivant"
		),
		"push: the log could not be read": "push : le log n'a pas pu être lu",
		"push: what was sent could not be noted: {error}": "push : ce qui est parti n'a pas pu être noté : {error}",
		"Grid published": "Grille publiée",
		"Mark the reruns: “(rerun of 02/12/2026)” in the models": (
			"Signaler les rediffusions : « (rediffusion du 02/12/2026) » dans les modèles"
		),
		"show.rerun, the start of the replayed session, for the templates; without it, a rerun is a session like"
		" another": (
			"show.rerun, le début de la session rejouée, pour les templates ; sans lui, une rediffusion est une session"
			" comme une autre"
		),
		" days ahead, and the current week since {day}": " jours à venir, et la semaine en cours depuis {day}",
		"Empty document": "Document vide",
		"Start from:": "Partir de :",
		"On air, in XML": "Antenne, en XML",
		"Show on air, in a message": "Émission à l'antenne, en message",
		"Incidents, the subject of the e-mail": "Incidents, l'objet de l'e-mail",
		"Incidents, the text of the message": "Incidents, le texte du message",
		"End of an incident, the subject of the e-mail": "Fin d'un incident, l'objet de l'e-mail",
		"Report of the incidents, the subject of the e-mail": "Bilan des incidents, l'objet de l'e-mail",
		"Report of the incidents, the text of the message": "Bilan des incidents, le texte du message",
		"Grid, in iCalendar": "Grille, en iCalendar",
		"Grid, in HTML": "Grille, en HTML",
		"Documents": "Documents",
		"Add a document…": "Ajouter un document…",
		"Remove the document": "Retirer le document",
		"New document": "Nouveau document",
		"Cancel the addition": "Annuler l'ajout",
		"Cancel the creation": "Annuler la création",
		"File name of the document:": "Nom de fichier du document :",
		"File name": "Nom du fichier",
		"The template gives": "Le template donne",
		"The document": "Le document",
		"The path of a file of the computer, sent as it is": "Le chemin d'un fichier du poste, envoyé tel quel",
		"Content type": "Type de contenu",
		"Encoding": "Encodage",
		"Escaping": "Échappement",
		"Minimal": "Minimal",
		"No escaping": "Aucun",
		"Extended": "Étendu",
		(
			'What the xml filter of the template escapes: nothing; minimal, only & < > and "; extended, also the apostrophe'
			" and every character outside ASCII as a numeric entity, for a character set that lacks them."
		): (
			"Ce qu'échappe le filtre xml du template : rien ; minimal, seulement & < > et \" ; étendu, aussi l'apostrophe"
			" et chaque caractère hors de l'ASCII en entité numérique, pour un jeu de caractères qui ne les contient pas."
		),
		"UTF-8 with BOM": "UTF-8 avec BOM",
		"UCS-2 with BOM": "UCS-2 avec BOM",
		"UTF-16 with BOM": "UTF-16 avec BOM",
		"ISO-8859-15 (Latin-9)": "ISO-8859-15 (Latin-9)",
		"ISO-8859-1 (Latin-1)": "ISO-8859-1 (Latin-1)",
		"US-ASCII (7 bits)": "US-ASCII (7 bits)",
		"MS-DOS CP437": "MS-DOS CP437",
		"Template": "Template",
		"Edit in an external editor": "Éditer dans un éditeur externe",
		"Test the documents": "Tester les documents",
		"Test the sending": "Tester l'envoi",
		"Send again": "Refaire l'envoi",
		"{count} bytes read from the file": "{count} octets lus du fichier",
		"No destination ticked.": "Aucune destination cochée.",
		"Each document needs its own file name, without a directory.": (
			"Chaque document demande son propre nom de fichier, sans répertoire."
		),
		"The publications cannot be read: {error}": "Les publications ne peuvent être lues : {error}",
		"The publication cannot be saved: {error}": "La publication ne peut être enregistrée : {error}",
		"The publication cannot be deleted: {error}": "La publication ne peut être supprimée : {error}",
		# Destinations
		"New destination…": "Nouvelle destination…",
		"New destination": "Nouvelle destination",
		"Sending mode": "Mode d'envoi",
		"Address": "Adresse",
		"Method": "Méthode",
		"Authentication": "Authentification",
		"None": "Aucune",
		"Username and password": "Identifiant et mot de passe",
		"Token": "Jeton",
		"Free headers": "En-têtes libres",
		"Username": "Identifiant",
		"Password": "Mot de passe",
		"Headers": "En-têtes",
		"One header per line: Name: value": "Un en-tête par ligne : Nom: valeur",
		"Attempts": "Tentatives",
		"Wait between attempts": "Attente entre les tentatives",
		"saved, leave empty to keep it": "enregistré, laisser vide pour le garder",
		"The destinations cannot be read: {error}": "Les destinations ne peuvent être lues : {error}",
		"The destination cannot be saved: {error}": "La destination ne peut être enregistrée : {error}",
		"The destination cannot be deleted: {error}": "La destination ne peut être supprimée : {error}",
	},
}


def t(text: str) -> str:
	return TRANSLATIONS.get(i18n.current(), {}).get(text, text)
