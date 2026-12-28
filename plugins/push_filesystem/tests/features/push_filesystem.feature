# language: fr
Fonctionnalité: Publier les documents de Push dans un répertoire (https://github.com/dascritch/machincast/issues/681)
	En tant que technicien radio,
	je veux que « push » dépose ses documents dans un répertoire du poste, ou d'un partage NFS qui y est monté,
	afin que nos partenaires les trouvent là où ils les attendent.

	# ─── Le mode d'envoi, sur des répertoires en mémoire ───────

	Contexte:
		Étant donné les répertoires du poste, en mémoire : « /srv/antenne »

	Scénario: Les documents vont dans le répertoire choisi
		Étant donné la destination « site », dans le répertoire « /srv/antenne »
		Et la publication « emission », vers « site », avec les documents :
			| fichier       | template                     |
			| emission.xml  | <e>{{ event(0).name }}</e>   |
			| emission.json | {"e": "{{ event(0).name }}"} |
		Et l'antenne :
			| quoi  | rang | nom         | début | fin |
			| event | 0    | La matinale |       |     |
		Quand Machin cast annonce un nouvel événement
		Alors « /srv/antenne/emission.xml » contient bientôt « <e>La matinale</e> »
		Et « /srv/antenne/emission.json » contient bientôt « {"e": "La matinale"} »

	Scénario: Sans répertoire choisi, les documents s'écrivent dans /tmp, pour les regarder
		Une destination « test local » d'avant ce plugin n'a pas de répertoire : elle reste valable.
		Étant donné la destination « essai », sans répertoire
		Quand la destination reçoit « onair.xml »
		Alors l'envoi réussit, en disant « écrit dans /tmp/machincast-push- »
		Et « onair.xml » est dans le répertoire d'essai de « essai »

	Plan du scénario: Un répertoire où rien ne peut s'écrire se dit
		Étant donné la destination « site », dans le répertoire « <répertoire> »
		Et le répertoire « /srv/interdit » est interdit au compte
		Quand la destination reçoit « onair.xml »
		Alors l'envoi échoue, en disant « <raison> »

		Exemples:
			| répertoire      | raison                                                          |
			| antenne         | pas un chemin absolu : antenne                                  |
			| /srv/ailleurs   | /srv/ailleurs : répertoire introuvable ; MachinCast ne le crée pas |
			| /srv/interdit   | /srv/interdit : le compte «                                     |

	Scénario: Un partage réseau qui n'est pas monté ne reçoit rien
		Sans lui, les documents s'écriraient sur le disque du poste, sous le point de montage.
		Étant donné la destination « site », dans le partage réseau « /srv/antenne »
		Quand la destination reçoit « onair.xml »
		Alors l'envoi échoue, en disant « le partage réseau n'est pas monté, rien n'est écrit »
		Quand le partage « /srv/antenne » est monté
		Et la destination reçoit « onair.xml »
		Alors l'envoi réussit, en disant « écrit dans /srv/antenne »

	Scénario: Un nom de fichier qui sortirait du répertoire est refusé
		Étant donné la destination « site », dans le répertoire « /srv/antenne »
		Quand la destination reçoit « ../dehors.xml »
		Alors l'envoi échoue, en disant « nom de fichier invalide : ../dehors.xml »

	Scénario: Une publication qui écrirait un fichier sonore ne s'enregistre pas
		Étant donné la destination « site », dans le répertoire « /srv/antenne »
		Quand la fenêtre du plugin s'ouvre
		Et je crée la publication « emission »
		Et je coche la destination « site »
		Et j'ajoute le document « jingle.mp3 », au template « x »
		Et j'enregistre la publication
		Alors le résultat dit « MachinCast n'écrit jamais un fichier sonore : jingle.mp3 »

	Scénario: La fenêtre règle le répertoire, et l'essai y écrit par Machin cast
		Quand la fenêtre du plugin s'ouvre
		Et je crée la destination « site »
		Et je règle la destination :
			| champ        | valeur              |
			| Mode d'envoi | Répertoire du poste |
			| Répertoire   | /srv/antenne        |
		Alors la destination montre les champs « Mode d'envoi, Répertoire, Choisir le répertoire…, Seulement si un partage réseau y est monté, Tentatives, Attente entre les tentatives »
		Quand je clique sur « Tester la destination »
		Alors le résultat dit bientôt « “site”: Envoyé : écrit dans /srv/antenne »
		Et « /srv/antenne/machincast_test.json » contient bientôt « "machincast": "test" »

	# ─── Le disque ─────────────────────────────────────────────

	Scénario: Un fichier publié se lit de tous, s'inscrit à la liste de MachinCast, et se remplace d'un coup
		Étant donné un vrai répertoire
		Et le compte crée ses fichiers pour son seul groupe
		Quand j'y publie « onair.xml » : « un »
		Et j'y publie « onair.xml » : « deux »
		Alors le répertoire ne contient que « onair.xml » : « deux », lisible de tous
		Et « onair.xml » est dans la liste des fichiers de MachinCast

	Scénario: Un fichier que MachinCast n'a pas créé n'est pas remplacé, et rien n'est écrit
		Étant donné un vrai répertoire
		Et il contient « index.html » : « la page de la radio »
		Quand j'y publie « onair.xml » et « index.html »
		Alors la publication est refusée, en disant « index.html »
		Et le répertoire ne contient que « index.html » : « la page de la radio »

	Scénario: Un fichier sonore n'est jamais écrit
		Étant donné un vrai répertoire
		Quand j'y publie « jingle.mp3 » : « bruit »
		Alors la publication est refusée, en disant « jingle.mp3 »
		Et le répertoire est vide

	Scénario: Un envoi interrompu ne laisse ni morceau, ni fichier temporaire
		Étant donné un vrai répertoire
		Et j'y publie « onair.xml » : « un »
		Et le disque se remplit
		Quand j'y publie « onair.xml » : « deux »
		Alors la publication est refusée, en disant « No space left »
		Et le répertoire ne contient que « onair.xml » : « un »

	Scénario: Un refus d'écrire n'inscrit rien à la liste : un fichier posé là ensuite n'est pas à MachinCast
		Étant donné un vrai répertoire
		Et le compte n'a pas le droit d'y écrire
		Quand j'y publie « index.html » : « l'antenne »
		Alors la publication est refusée, en disant « Permission denied »
		Et « index.html » n'est pas dans la liste des fichiers de MachinCast

	Plan du scénario: Un partage réseau se reconnaît à son montage
		Étant donné les montages :
			| point            | type   |
			| /                | ext4   |
			| /mnt/partage     | nfs4   |
			| /mnt/la\040radio | cifs   |
			| /mnt/partage/usb | vfat   |
		Alors « <répertoire> » est sur un partage réseau : <réponse>

		Exemples:
			| répertoire           | réponse |
			| /mnt/partage/antenne | oui     |
			| /mnt/partage         | oui     |
			| /mnt/la radio/site   | oui     |
			| /mnt/partage/usb/x   | non     |
			| /mnt/partages        | non     |
			| /srv/antenne         | non     |
