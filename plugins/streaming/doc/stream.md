# La diffusion en stream

Le plugin « Diffusion en stream » envoie le son de l'antenne à un ou plusieurs relais Icecast, qui le diffusent aux auditeurs ([#386](https://github.com/dascritch/machincast/issues/386)).
Personne n'écoute la radio directement sur la machine de diffusion : le relais s'en charge, et supporte la charge.

## Ce qui part en stream

- Le son de l'antenne, tel que la carte de l'antenne le joue, capté sur son port de monitoring, comme le VU-mètre de l'onglet Antenne : sonores, fondus et streams compris.
	La pré-écoute ne part jamais en stream.
- Le titre du flux : le texte public de chaque sonore, comme sur la page publique, masquage compris ; un sonore masqué donne le nom public de son émission, de sa séquence ou de sa banque, sinon le texte public de la radio.
	En MP3 et en AAC, il passe par l'administration du relais ; en Ogg Vorbis, il est dans le flux lui-même : chaque sonore commence un nouveau flux chaîné, comme le font les autres sources Icecast.

L'antenne doit être sur une sortie PipeWire ou PulseAudio : la sortie ALSA n'a pas de port de monitoring, et le stream ne part pas.

## Régler les destinations

Menu **Plugins**, **Diffusion en stream**.

La fenêtre montre les destinations, une par ligne : nom, active ou non, adresse, format, débit et nom public.
Chaque destination se règle dans sa fiche ([#797](https://github.com/dascritch/machincast/issues/797)) : **➕ Ajouter une destination** en ouvre une nouvelle, **Modifier la destination** ou un double-clic sur sa ligne ouvre la sienne.

1. Remplir la fiche :
	- son **Nom**, des lettres sans accent, des chiffres, `-` et `_` : `principal`, `mobile` ;
	- **Active**, cochée pour que Machin player l'envoie ;
	- son **Adresse** : `http://` ou `https://`, le relais, son port, 8000 sans port, puis le point de montage ; le champ vide montre le format attendu, `https://relais.example:8000/radio.mp3` ;
	- le **Compte** de la source sur le relais, `source` le plus souvent, déjà proposé ;
	- son **Mot de passe** sur le relais ;
	- le **Format**, parmi ceux dont l'encodeur est installé sur le poste : **MP3**, **Ogg Vorbis**, **AAC** ;
	- le **Débit**, de 64 à 224 kb/s, toujours constant (CBR) ;
	- le **Nom public** du flux, que montre le relais ; vide, c'est le texte public de la radio, que le champ montre ;
	- en MP3 et en AAC, **Titres** : **En ISO-8859-1 (Latin-1)**, à cocher si les auditeurs voient `&#8211;` à la place d'un tiret (voir [Les titres en MP3 et en AAC](#les-titres-en-mp3-et-en-aac)).
2. **Tester la connexion** : MachinCast ouvre une source sur le relais, sans rien envoyer, puis la ferme ; la fiche dit si le relais l'accepte, sinon l'erreur et ce qu'elle veut dire le plus souvent : compte ou mot de passe faux (401), point de montage déjà pris (403), y compris par Machin player lui-même si la destination est active.
3. **Enregistrer** : une destination mal réglée est refusée, et la fiche dit pourquoi.
	Si la connexion n'a pas été testée depuis la dernière modification, la fiche propose de la tester d'abord.

Le mot de passe en base ne se montre pas : le champ vide, marqué « inchangé », le garde, même si la destination est renommée.
L'œil à côté du champ le révèle.
Le service de diffusion installé, une fenêtre explique d'abord qu'il faut taper le mot de passe de la session, celui qui ouvre le poste, et pas celui du stream ; polkit le demande ensuite.
Sans le service installé, sur un poste de développement, le mot de passe se révèle sans rien demander.
Il est chiffré en base par la clé `parameters.key` de `machincast.toml` ; sans clé, il ne s'enregistre pas.

Une destination changée est relue par Machin player en moins d'une minute, sans relancer la diffusion : elle repart avec ses nouveaux réglages.
**➖ Retirer la destination**, une fois confirmé, la retire de la base, et l'arrête.

Une destination réglée hors de la fiche, par Ansible dans `machincast.toml`, peut avoir un autre débit, ou un débit variable borné (VBR) en Ogg Vorbis : la fiche garde son débit, mais l'enregistre en débit constant.

Les destinations actives se montrent dans les **Paramètres du service**, page **Audio**, sous la carte de l'antenne, une ligne **Stream** chacune : « relais.example (MP3, CBR 128 kb/s) ».

## Les titres en MP3 et en AAC

MachinCast envoie le titre au relais en UTF-8 ([#813](https://github.com/dascritch/machincast/issues/813)).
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
Il n'est noté qu'une fois tant que la destination échoue ; Machin player réessaie toutes les 5 secondes, et l'envoi reprend dès que le relais l'accepte.
Pendant ce temps, l'antenne continue : le stream n'est jamais attendu.
