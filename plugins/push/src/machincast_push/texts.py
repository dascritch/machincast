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
		"Local test": "Test local",
		"Test the destination": "Tester la destination",
		"Sends a small trial document, machincast_test.json, to check that it gets through": (
			"Envoie un petit document d'essai, machincast_test.json, pour vérifier que la communication passe"
		),
		"Nothing is sent: the documents are written in {directory}, to look at them.": (
			"Rien n'est envoyé : les documents sont écrits dans {directory}, pour les regarder."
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
		"The PHP implant cannot be generated: {error}": "L'implant PHP ne peut être généré : {error}",
		"A destination is where and how to send; a publication, the documents to push, when, and to which"
		" destinations. At each change of event or title, Machin player renders the documents of each enabled"
		" publication, and sends to each of its destinations those that changed. The secrets are encrypted in"
		" the database.": (
			"Une destination, c'est où et comment envoyer ; une publication, les documents à pousser, quand, et à"
			" quelles destinations. À chaque changement d'événement ou de titre, Machin player rend les documents de"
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
		"Saved. Machin player takes it at its next sending.": (
			"Enregistré. Machin player le prend à son prochain envoi."
		),
		"Saved. Machin player takes it without restarting: what waits leaves to the destination as it is now,"
		" and all its documents leave again at the next change.": (
			"Enregistré. Machin player la prend sans redémarrer : ce qui attend part vers la destination telle"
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
		"Enabled: Machin player sends at each trigger": "Active : Machin player envoie à chaque déclenchement",
		"Trigger": "Déclencheur",
		"At each change of event or title": "À chaque changement d'événement ou de titre",
		"At each change of the grid, and every hour": "À chaque changement de la grille, et chaque heure",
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
		"The PHP implant of “{destination}” takes file names of 4 to 16 letters, digits or _, and the extension xml,"
		" json, html, svg, csv, jpg or ics: {name}": (
			"L'implant PHP de « {destination} » prend des noms de fichier de 4 à 16 lettres, chiffres ou _, et"
			" l'extension xml, json, html, svg, csv, jpg ou ics : {name}"
		),
		"The publications cannot be read: {error}": "Les publications ne peuvent être lues : {error}",
		"The publication cannot be saved: {error}": "La publication ne peut être enregistrée : {error}",
		"The publication cannot be deleted: {error}": "La publication ne peut être supprimée : {error}",
		# Destinations
		"New destination…": "Nouvelle destination…",
		"New destination": "Nouvelle destination",
		"Sending mode": "Mode d'envoi",
		"PHP implant": "Implant PHP",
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
		"Generate the PHP implant…": "Générer l'implant PHP…",
		# Version de l'implant (https://github.com/dascritch/machincast/issues/781)
		"Generate the PHP implant again…": "Regénérer l'implant PHP…",
		"This implant is version {found}, and the plugin is at version {current}: generate it again, then replace it"
		" on the web server.": (
			"Cet implant est de la version {found}, et le plugin en est à la version {current} : regénérez-le, puis"
			" remplacez-le sur le serveur web."
		),
		"Version {version}: {change}": "Version {version} : {change}",
		"the implant tells its version, so that MachinCast knows when to replace it.": (
			"l'implant donne sa version, pour que MachinCast sache quand le remplacer."
		),
		"PHP implant version {version}": "implant PHP version {version}",
		"The PHP implant on the server is version {found}, and the plugin is at version {current}: generate it"
		" again, then replace it on the web server.": (
			"L'implant PHP posé sur le serveur est de la version {found}, et le plugin en est à la version {current} :"
			" regénérez-le, puis remplacez-le sur le serveur web."
		),
		"PHP implant to generate again: {destinations}": "implant PHP à regénérer : {destinations}",
		"Where to write the PHP implant": "Où écrire l'implant PHP",
		"Implant generated: {name}. The address ends with this name, that of the script on the web server:"
		" https://…/{name}": (
			"Implant généré : {name}. L'adresse finit par ce nom, celui du script sur le serveur web : https://…/{name}"
		),
		"Copy the name of the script": "Copier le nom du script",
		"“{name}” copied: paste it at the end of the address.": "« {name} » copié : le coller à la fin de l'adresse.",
		"The address must end with the name of the script: {name}": (
			"L'adresse doit finir par le nom du script : {name}"
		),
		"The PHP implant cannot be written: {error}": "L'implant PHP ne peut être écrit : {error}",
		"PHP implant written: {path}. Place it on the web server, in the directory where the files go, then give"
		" its address here, and save.": (
			"Implant PHP écrit : {path}. Le placer sur le serveur web, dans le répertoire où vont les fichiers, puis"
			" donner son adresse ici, et enregistrer."
		),
	},
}


def t(text: str) -> str:
	return TRANSLATIONS.get(i18n.current(), {}).get(text, text)
