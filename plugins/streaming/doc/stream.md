# La diffusion en stream

Le plugin « Diffusion en stream » envoie le son de l'antenne à un ou plusieurs relais Icecast, qui le diffusent aux auditeurs.
Personne n'écoute la radio directement sur le poste d'antenne : le relais s'en charge, et supporte la charge.

## Ce qui part en stream

- Le son de l'antenne, tel que la carte de l'antenne le joue, capté sur son port de monitoring, comme le VU-mètre de l'onglet Antenne : sonores, fondus et streams compris.
	La pré-écoute ne part jamais en stream.
- Le titre du flux : le texte public de chaque sonore, comme sur la page publique, masquage compris ; un sonore masqué donne le nom public de son émission, de sa séquence ou de sa banque, sinon le texte public de la radio.
	En MP3 et en AAC, il passe par l'administration du relais ; en Ogg Vorbis, il est dans le flux lui-même : chaque sonore commence un nouveau flux chaîné, comme le font les autres sources Icecast.

L'antenne doit être sur une sortie PipeWire ou PulseAudio : la sortie ALSA n'a pas de port de monitoring, et le stream ne part pas.

## Régler les destinations

Menu **Plugins**, **Diffusion en stream**.

La fenêtre montre les destinations, une par ligne : **live**, son témoin, puis nom, active ou non, adresse, format, débit et nom public.
Le témoin **live** est celui du titre de la fenêtre de l'interface : 🟥 quand le flux part, avec le service de diffusion installé, 🟩 sans lui, ⚠ quand la connexion échoue, et rien quand la destination n'est pas active.
Un clic droit sur une ligne propose **Copier l'URL de sortie** et **Ouvrir l'URL de sortie**, que l'application de l'environnement ouvre ; grisés sans URL de sortie.
Tant qu'aucune destination n'existe, la fiche d'une nouvelle s'ouvre d'elle-même au lancement de l'interface ; fermée sans enregistrer, elle revient au lancement suivant.
Chaque destination se règle dans sa fiche : **➕ Ajouter une destination** en ouvre une nouvelle, **Modifier la destination** ou un double-clic sur sa ligne ouvre la sienne.

1. Remplir la fiche :
	- son **Nom**, des lettres sans accent, des chiffres, `-` et `_` : `principal`, `mobile` ;
	- **Active**, cochée pour que MachinCast l'envoie ;
	- son **Adresse** : `http://` ou `https://`, le relais, son port, 8000 sans port, puis le point de montage ; le champ vide montre le format attendu, `https://relais.example:8000/radio.mp3` ;
	- le **Compte** de la source sur le relais, `source` le plus souvent, déjà proposé ;
	- son **Mot de passe** sur le relais ;
	- le **Format**, parmi ceux dont l'encodeur est installé sur le poste : **MP3**, **Ogg Vorbis**, **AAC** ;
	- l'**URL de sortie**, facultative : où les auditeurs écoutent le flux. Elle se remplit d'après l'adresse, comme Icecast la donne par défaut (le même relais, le même port, le même point de montage), tant qu'on n'y touche pas ;
	- le **Débit**, de 64 à 224 kb/s, toujours constant (CBR) ;
	- le **Nom public** du flux, que montre le relais ; vide, c'est le texte public de la radio, que le champ montre ;
	- quand le relais refuse la source, les **Tentatives après un refus**, 3 par défaut, et le **Délai après un refus**, 30 secondes par défaut ;
	- quand le relais est en panne, le **Délai après une panne**, 60 secondes par défaut (voir [Quand le relais ne répond pas](#quand-le-relais-ne-répond-pas)) ;
	- **Alertes** : **Alerter les échecs dans l'interface**, cochée par défaut, pour le bandeau décrit plus bas ;
	- en MP3 et en AAC, **Titres** : **En ISO-8859-1 (Latin-1)**, à cocher si les auditeurs voient `&#8211;` à la place d'un tiret (voir [Les titres en MP3 et en AAC](#les-titres-en-mp3-et-en-aac)).
2. **Tester la diffusion**, grisé sans URL de sortie valable : si le flux est déjà ouvert à l'écoute, l'application de l'environnement l'ouvre ; sinon, MachinCast se connecte au relais, lui envoie un blanc et le titre « Test de diffusion », vérifie qu'ils arrivent sur l'URL de sortie, puis ferme. La fiche dit le résultat, ou ce qui manque, après quelques secondes, 10 au plus.
3. **Tester la connexion** : MachinCast ouvre une source sur le relais, sans rien envoyer, puis la ferme ; la fiche dit si le relais l'accepte, sinon l'erreur et ce qu'elle veut dire le plus souvent : compte ou mot de passe faux (401), point de montage déjà pris (403), y compris par MachinCast lui-même si la destination est active.
4. **Enregistrer** : une destination mal réglée est refusée, et la fiche dit pourquoi.
	Si la connexion n'a pas été testée depuis la dernière modification, la fiche propose de la tester d'abord : **Tester la connexion**, ou **Ne pas tester**, qui enregistre sans tester.
	**Abandonner les modifications** ferme la fiche sans rien enregistrer.

Les deux tests sont faits par Machin cast, le programme qui envoie le flux à l'antenne : ils disent ce que fera la diffusion, sous le même compte et par le même réseau.
Il doit donc tourner ; sinon, la fiche répond « Machin cast ne tourne pas : lancer la diffusion ».

Le mot de passe en base ne se montre pas : le champ vide, marqué « inchangé », le garde, même si la destination est renommée.
L'œil à côté du champ le révèle : il n'est lu qu'à ce moment, et quitte la fiche quand l'œil se referme.
Le service de diffusion installé, une fenêtre explique d'abord qu'il faut taper le mot de passe de la session, celui qui ouvre le poste, et pas celui du stream ; le poste le demande ensuite.
Sans le service installé, sur un poste d'essai, le mot de passe se révèle sans rien demander.
Il est enregistré chiffré ; sans la clé des secrets, que l'installation de MachinCast crée, il ne s'enregistre pas.

Une destination changée est relue par MachinCast en moins d'une minute, sans relancer la diffusion : elle repart avec ses nouveaux réglages.
**➖ Retirer la destination**, une fois confirmé, la retire de la base, et l'arrête.

Une destination réglée hors de la fiche, par l'administrateur, peut avoir un autre débit, ou un débit variable borné (VBR) en Ogg Vorbis : la fiche garde son débit, mais l'enregistre en débit constant.

Les destinations actives se montrent dans les **Paramètres du service**, page **Audio**, sous la carte de l'antenne, une ligne **Stream** chacune : « relais.example (MP3, CBR 128 kb/s) ».

## Les titres en MP3 et en AAC

MachinCast envoie le titre au relais en UTF-8.
Icecast le donne aux auditeurs d'un flux MP3 ou AAC dans le jeu de caractères du point de montage, ISO-8859-1 par défaut, et y remplace un caractère absent par une entité HTML : « Daft Punk – Around the World » devient « Daft Punk &#8211; Around the World ».
Deux remèdes, au choix :

- **Régler le point de montage en UTF-8**, dans la configuration d'Icecast, `icecast.xml`, si on y a la main :

	```xml
	<mount>
		<mount-name>/radio.mp3</mount-name>
		<charset>UTF-8</charset>
	</mount>
	```

	Le titre arrive tel quel ; un lecteur qui ne devine pas l'UTF-8 peut encore mal l'afficher, ICY ne disant jamais dans quel jeu de caractères est un titre.
- **Cocher Titres, En ISO-8859-1 (Latin-1)** dans la fiche de la destination : MachinCast translittère le titre avant de l'envoyer.
	Ce qui existe en ISO-8859-1 reste, accents français compris ; le reste prend son équivalent le plus proche : « – » et « — » deviennent « - », « ’ » devient « ' », « “ » et « ” » deviennent « " », « … » devient « ... », « Œ » devient « OE », « Dvořák » devient « Dvorák » ; un caractère sans équivalent, comme un idéogramme, devient « ? ».

En Ogg Vorbis, le titre est dans le flux, en UTF-8 : rien à régler.

## Quand le relais ne répond pas

Un relais injoignable, qui refuse la source (mauvais mot de passe, point de montage déjà pris), ou qui coupe la connexion, est un incident, « stream failed », dans l'onglet Incidents : « « principal » : le relais refuse la source : 401 Unauthorized ».
Il n'est noté qu'une fois tant que la destination échoue.
MachinCast réessaie, sans qu'il faille le relancer :

- **Un refus** du relais, erreur 4xx, comme un mauvais mot de passe ou un point de montage déjà pris : 3 tentatives de suite, à 30 secondes d'intervalle.
	Il renonce ensuite, et le dit par un second incident, « Impossible de se connecter au serveur de streaming pour principal : … » : la destination ne repart qu'une fois changée dans sa fiche, ou quand la diffusion redémarre.
- **Une panne**, toute autre erreur : relais injoignable ou qui ne répond pas, erreur 5xx, connexion coupée.
	Un stream coupé en pleine diffusion se reconnecte aussitôt ; si cela échoue, ou s'il venait de s'ouvrir, MachinCast réessaie toutes les minutes, sans limite, et l'envoi reprend dès que le relais l'accepte.
	Dix secondes sans aucun son capté sont une panne aussi, « « principal » : plus aucun son capté depuis 10 secondes » : la capture de l'antenne repart ; un silence à l'antenne n'en est pas une.
	Une capture qui perd une partie du son, et ferait entendre un stream haché, repart d'elle-même, sans déconnecter les auditeurs ; si cela ne suffit pas après trois fois, un incident le dit.

Quand la diffusion s'arrête, le stream ne se ferme pas aussitôt : il envoie du silence pendant 30 secondes, le temps qu'elle redémarre, après un plantage ou un changement de paramètres.
Si elle redémarre avant, les auditeurs restent connectés ; si elle redémarre après, le stream se reconnecte aussitôt.
Quelques changements des **Paramètres du service…** coupent quand même le stream quelques secondes, parce qu'ils le concernent : la carte de l'antenne, les plugins activés, le blanc à l'antenne, le texte public, la langue du service.
Un arrêt de la diffusion n'est pas un incident du stream.

Ces valeurs se règlent dans la fiche de la destination.
Quand le relais refuse en 403, MachinCast vérifie sur l'URL de sortie si le point est déjà occupé par une autre source, et le dit.
Si la base est injoignable à ce moment, les tentatives continuent de même, et l'incident est noté à la première tentative en échec après son retour.
Pendant ce temps, l'antenne continue : le stream n'est jamais attendu.

Le bandeau orange de l'interface, au-dessus des onglets, montre l'échec de chaque destination qui coche **Alerter les échecs dans l'interface** : « Connexion au serveur de streaming pour principal refusé : 401 Unauthorized. Reconnexion dans 0:07 », « Tentative de connexion au serveur de streaming pour principal », puis « Impossible de se connecter au serveur de streaming pour principal : … ».
Il disparaît quand la connexion revient ; sans nouvelle de MachinCast depuis 90 secondes, il ne montre rien.
