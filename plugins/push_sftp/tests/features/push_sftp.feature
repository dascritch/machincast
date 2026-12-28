# language: fr
Fonctionnalité: Déposer les documents de Push sur un serveur, par SFTP (https://github.com/dascritch/machincast/issues/679)
	En tant que technicien radio,
	je veux que « push » dépose ses envois sur un serveur par SFTP,
	afin que nos informations d'antenne arrivent là où nos partenaires les attendent.

	# ─── Le mode d'envoi, sur un serveur en mémoire ────────────

	Contexte:
		Étant donné un serveur « sftp.example », d'empreinte « SHA256:vraie », au compte « radio » de mot de passe « secret »
		Et la clé des secrets « clé »

	Scénario: Les documents vont dans le répertoire de l'adresse
		Étant donné la destination « rds », à l'adresse « sftp://sftp.example/depot », d'empreinte « SHA256:vraie »
		Et la publication « emission », vers « rds », avec le document « onair.xml » : « {{ event(0).name }} »
		Et l'antenne :
			| quoi  | rang | nom         | début | fin |
			| event | 0    | La matinale |       |     |
		Quand Machin cast annonce un nouvel événement
		Alors le serveur a bientôt « /depot/onair.xml » : « La matinale »

	Plan du scénario: L'adresse dit le port et le répertoire
		Étant donné la destination « rds », à l'adresse « <adresse> », d'empreinte « SHA256:vraie »
		Alors elle dépose sur le port <port>, dans « <répertoire> »

		Exemples:
			| adresse                             | port | répertoire   |
			| sftp://sftp.example/depot/antenne   | 22   | /depot/antenne |
			| sftp://sftp.example:2222/           | 2222 | /            |
			| sftp://sftp.example                 | 22   | .            |
			| sftp://sftp.example/~/antenne       | 22   | antenne      |
			| sftp://sftp.example/~               | 22   | .            |
			| sftp://sftp.example/mon%20depot     | 22   | /mon depot   |

	Scénario: Un serveur inconnu ne reçoit rien, pas même le mot de passe, et l'essai donne son empreinte
		Étant donné la destination « rds », à l'adresse « sftp://sftp.example/depot », sans empreinte
		Quand la fenêtre du plugin s'ouvre
		Et je clique sur « Tester la destination »
		Alors le résultat dit bientôt « “rds”: Non envoyé : sftp.example montre l'empreinte SHA256:vraie : la vérifier »
		Et le serveur n'a vu aucun mot de passe
		Quand je règle la destination :
			| champ                | valeur       |
			| Empreinte du serveur | SHA256:vraie |
		Et je clique sur « Tester la destination »
		Alors le résultat dit bientôt « “rds”: Envoyé : déposé dans /depot, sur sftp.example »

	Scénario: Un serveur dont l'empreinte a changé ne reçoit rien
		Étant donné la destination « rds », à l'adresse « sftp://sftp.example/depot », d'empreinte « SHA256:ancienne »
		Quand la destination reçoit « onair.xml »
		Alors l'envoi échoue, en disant « sftp.example montre une autre empreinte, SHA256:vraie : rien n'est envoyé »
		Et le serveur n'a vu aucun mot de passe

	Scénario: Une adresse qui n'est pas du SFTP se dit
		Étant donné la destination « rds », à l'adresse « https://sftp.example/depot », d'empreinte « SHA256:vraie »
		Quand la destination reçoit « onair.xml »
		Alors l'envoi échoue, en disant « pas une adresse comme sftp://sftp.partenaire.example/antenne : https://sftp.example/depot »

	Plan du scénario: Un nom qui sortirait du répertoire, ou d'un fichier sonore, est refusé
		Étant donné la destination « rds », à l'adresse « sftp://sftp.example/depot », d'empreinte « SHA256:vraie »
		Alors un document « <nom> » est refusé : « <raison> »

		Exemples:
			| nom          | raison                                              |
			| ../dehors    | nom de fichier invalide : ../dehors                 |
			| jingle.mp3   | MachinCast n'écrit jamais un fichier sonore : jingle.mp3 |

	Scénario: Une clé SSH générée s'enregistre chiffrée, et seule sa moitié publique se montre
		Quand la fenêtre du plugin s'ouvre
		Et je crée la destination « rds »
		Et je règle la destination :
			| champ        | valeur                    |
			| Mode d'envoi | SFTP                      |
			| Adresse      | sftp://sftp.example/depot |
			| Identifiant  | radio                     |
			| Mot de passe | sésame                    |
		Alors la destination montre les champs « Mode d'envoi, Adresse, Identifiant, Mot de passe, Empreinte du serveur, Générer une clé SSH, Tentatives, Attente entre les tentatives »
		Quand je clique sur « Générer une clé SSH »
		Alors la clé publique se montre, et se copie
		Quand j'enregistre la destination
		Alors la clé privée est dans les secrets de « rds », et va avec la clé publique montrée
		Et « sésame » n'est enregistré que dans les secrets de « rds »

	# ─── Le client SFTP, sur un serveur de ce poste ────────────

	Scénario: Un dépôt remplace le fichier, sans rien laisser à côté
		Étant donné un vrai serveur SFTP, sur ce poste
		Quand j'y dépose « onair.xml » : « un »
		Et j'y dépose « onair.xml » : « deux »
		Alors son répertoire ne contient que « onair.xml » : « deux »

	Scénario: Un serveur qui ne sait pas renommer sur un fichier le remplace quand même
		Étant donné un vrai serveur SFTP, sur ce poste, sans l'extension d'OpenSSH
		Quand j'y dépose « onair.xml » : « un »
		Et j'y dépose « onair.xml » : « deux »
		Alors son répertoire ne contient que « onair.xml » : « deux »

	Scénario: Une clé SSH suffit, sans mot de passe
		Étant donné un vrai serveur SFTP, sur ce poste, qui n'accepte qu'une clé générée
		Quand j'y dépose « onair.xml » : « un »
		Alors son répertoire ne contient que « onair.xml » : « un »

	Plan du scénario: Ce qui empêche un dépôt se dit
		Étant donné un vrai serveur SFTP, sur ce poste
		Et <empêchement>
		Quand j'y dépose « onair.xml » : « un »
		Alors le dépôt est refusé, en disant « <raison> »

		Exemples:
			| empêchement                     | raison                                                        |
			| un mauvais mot de passe         | le serveur refuse le compte « radio »                         |
			| un répertoire qui n'existe pas  | répertoire introuvable sur le serveur : ailleurs              |
			| un serveur arrêté               | Connect call failed                                           |
			| une clé privée illisible        | clé privée illisible                                          |
			| une empreinte inconnue          | SHA256:                                                       |
