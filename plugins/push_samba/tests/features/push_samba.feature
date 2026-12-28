# language: fr
Fonctionnalité: Déposer les documents de Push sur un partage Windows ou Samba (https://github.com/dascritch/machincast/issues/680)
	En tant que technicien radio,
	je veux que « push » dépose ses envois sur un partage Samba,
	afin que nos informations d'antenne arrivent là où nos partenaires les attendent.

	Contexte:
		Étant donné un partage « antenne » du serveur « nas », au compte « radio » de mot de passe « secret »
		Et la clé des secrets « clé »

	Scénario: Les documents vont dans le répertoire du partage
		Étant donné la destination « site », à l'adresse « smb://nas/antenne/web »
		Et la publication « emission », vers « site », avec le document « onair.xml » : « {{ event(0).name }} »
		Et l'antenne :
			| quoi  | rang | nom         | début | fin |
			| event | 0    | La matinale |       |     |
		Quand Machin cast annonce un nouvel événement
		Alors le partage a bientôt « \\nas\antenne\web\onair.xml » : « La matinale »

	Plan du scénario: L'adresse s'écrit comme sous Linux, ou comme sous Windows
		Étant donné la destination « site », à l'adresse « <adresse> »
		Alors elle dépose sur le port <port>, dans « <chemin> »

		Exemples:
			| adresse                       | port | chemin                  |
			| smb://nas/antenne             | 445  | \\\\nas\\antenne          |
			| smb://nas:4450/antenne/a/b/   | 4450 | \\\\nas\\antenne\\a\\b      |
			| smb://nas/mon%20partage       | 445  | \\\\nas\\mon partage      |
			| \\\\nas\\antenne\\web            | 445  | \\\\nas\\antenne\\web      |

	Plan du scénario: Une adresse sans partage se dit
		Étant donné la destination « site », à l'adresse « <adresse> »
		Quand la destination reçoit « onair.xml »
		Alors l'envoi échoue, en disant « <raison> »

		Exemples:
			| adresse             | raison                                                                      |
			| smb://nas           | pas l'adresse d'un partage, smb://serveur/partage/antenne : smb://nas       |
			| https://nas/antenne | pas une adresse comme smb://serveur/partage/antenne : https://nas/antenne   |
			| /mnt/antenne        | pas une adresse comme smb://serveur/partage/antenne : /mnt/antenne          |

	Plan du scénario: Un nom qui sortirait du répertoire, ou d'un fichier sonore, est refusé
		Étant donné la destination « site », à l'adresse « smb://nas/antenne »
		Alors un document « <nom> » est refusé : « <raison> »

		Exemples:
			| nom        | raison                                                    |
			| ../dehors  | nom de fichier invalide : ../dehors                       |
			| jingle.mp3 | MachinCast n'écrit jamais un fichier sonore : jingle.mp3  |

	Scénario: La fenêtre règle le partage, et l'essai y dépose par Machin cast
		Quand la fenêtre du plugin s'ouvre
		Et je crée la destination « site »
		Et je règle la destination :
			| champ        | valeur                   |
			| Mode d'envoi | Partage Windows ou Samba |
			| Adresse      | smb://nas/antenne        |
			| Identifiant  | radio                    |
			| Mot de passe | faux                     |
		Alors la destination montre les champs « Mode d'envoi, Adresse, Identifiant, Mot de passe, Domaine, Tentatives, Attente entre les tentatives »
		Quand je clique sur « Tester la destination »
		Alors le résultat dit bientôt « “site”: Non envoyé : compte refusé »
		Quand je règle la destination :
			| champ        | valeur |
			| Mot de passe | secret |
		Et je clique sur « Tester la destination »
		Alors le résultat dit bientôt « “site”: Envoyé : déposé dans \\nas\antenne »
		Quand j'enregistre la destination
		Alors « secret » n'est enregistré que dans les secrets de « site »

	# ─── Le client SMB, sur un serveur Samba de ce poste, s'il y en a un ───

	Scénario: Un dépôt remplace le fichier, sans rien laisser à côté
		Étant donné un vrai serveur Samba, sur ce poste
		Quand j'y dépose « onair.xml » : « un »
		Et j'y dépose « onair.xml » : « deux »
		Alors son partage ne contient que « onair.xml » : « deux »

	Plan du scénario: Ce qui empêche un dépôt se dit
		Étant donné un vrai serveur Samba, sur ce poste
		Et <empêchement>
		Quand j'y dépose « onair.xml » : « un »
		Alors le dépôt est refusé, en disant « <raison> »

		Exemples:
			| empêchement                    | raison                                    |
			| un mauvais mot de passe        | le serveur refuse le compte « radio »     |
			| un répertoire qui n'existe pas | partage ou répertoire introuvable         |
			| un partage qui n'existe pas    | partage ou répertoire introuvable         |
			| un mauvais port                | Connection refused                        |
