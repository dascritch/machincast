# language: fr
Fonctionnalité: Le plugin « php_implant » : pousser vers un script PHP posé sur un site (https://github.com/dascritch/machincast/issues/1138)
	En tant que responsable du site de la station,
	je veux que « push » dépose ses documents à côté d'un petit script PHP,
	afin de publier l'antenne sans compte FTP ni service à installer.

	Le plugin répond au point « push.transports » de « push » : les étapes de la fenêtre, des publications et des envois sont
	celles de « push ».

	Contexte:
		Étant donné la clé des secrets « une-cle-de-chiffrement-de-32-caracteres »
		Et le plugin « php_implant » est chargé avec « push »

	Scénario: Le plugin ne s'ajoute qu'aux modes d'envoi de « push »
		Alors il s'abonne seulement à « push.transports »
		Et le manifest du plugin « php_implant » demande « push »

	Scénario: L'implant PHP ne montre que les champs dont il se sert
		Quand la fenêtre du plugin s'ouvre
		Et je crée la destination « site »
		Et je règle la destination :
			| champ        | valeur      |
			| Mode d'envoi | Implant PHP |
		Alors la destination montre les champs « Mode d'envoi, Adresse, Générer l'implant PHP…, Tentatives, Attente entre les tentatives »

	Scénario: La fenêtre génère l'implant PHP d'une destination, et garde sa clé privée et son jeton chiffrés
		https://github.com/dascritch/machincast/issues/665 : un script PHP d'un seul fichier, au nom
		implant_machincast_XXXX.php, qui embarque la clé publique de la destination et son jeton.

		Quand la fenêtre du plugin s'ouvre
		Et je crée la destination « site », envoyée par l'implant PHP
		Et je génère l'implant PHP de la destination dans un répertoire
		Alors le répertoire a un script « implant_machincast_XXXX.php », XXXX de 4 caractères \w
		Et la destination « site » est enregistrée, envoyée par l'implant PHP, avec sa clé publique et le nom du script
		Et la destination « site » a, chiffrés, une clé privée et un jeton de 8 caractères \w, que le script ne contient pas
		Et le script embarque la clé publique de la destination et son jeton

	Scénario: Le plugin désactivé dans les paramètres, la fenêtre de « push » le dit aussitôt, sans relancer l'interface
		Quand la fenêtre du plugin s'ouvre
		Et je crée la destination « site », envoyée par l'implant PHP
		Et je génère l'implant PHP de la destination dans un répertoire
		Et le plugin « php_implant » est désactivé
		Et la fenêtre du plugin s'ouvre
		Et je choisis la destination « site »
		Alors le mode d'envoi montré est « implant (plugin non activé) »
		Et le plugin signale « site : le plugin du mode d'envoi « implant » n'est pas activé » dans le menu « Plugins »

	Scénario: Sans destination, l'implant ne se génère pas
		Quand la fenêtre du plugin s'ouvre
		Alors le bouton « Générer l'implant PHP… » est inactif

	Scénario: La clé des secrets que ./install.sh écrit après l'ouverture de la fenêtre sert aussitôt à générer l'implant
		Étant donné un machincast.toml sans clé des secrets, que la fenêtre lit à son ouverture
		Quand la fenêtre du plugin s'ouvre
		Et ./install.sh écrit dans ce machincast.toml la clé des secrets « une-cle-de-chiffrement-de-32-caracteres »
		Et je crée la destination « site », envoyée par l'implant PHP
		Et je génère l'implant PHP de la destination dans un répertoire
		Alors le répertoire a un script « implant_machincast_XXXX.php », XXXX de 4 caractères \w
		Et le résultat dit « Implant PHP écrit »

	Scénario: Un implant reçoit tous les documents d'une publication d'un coup, et ceux d'une autre publication
		Étant donné la destination « site » envoyée par un implant PHP, servi par PHP
		Et la publication « emission », vers « site », avec les documents :
			| fichier       | template                     |
			| emission.xml  | <e>{{ event(0).name }}</e>   |
			| emission.html | <p>{{ event(0).name }}</p>   |
		Et la publication « grille », vers « site », avec le document « grille.ics » : « BEGIN:VCALENDAR »
		Et l'antenne :
			| quoi  | rang | nom         | début | fin |
			| event | 0    | La matinale |       |     |
		Quand Machin cast annonce un nouvel événement
		Alors le répertoire de l'implant contient bientôt « emission.xml » : « <e>La matinale</e> »
		Et le répertoire de l'implant contient bientôt « emission.html » : « <p>La matinale</p> »
		Et le répertoire de l'implant contient bientôt « grille.ics » : « BEGIN:VCALENDAR »

	Scénario: « Tester la destination » fait déposer le document d'essai par l'implant
		Étant donné la destination « site » envoyée par un implant PHP, servi par PHP
		Quand la fenêtre du plugin s'ouvre
		Et je choisis la destination « site »
		Et je clique sur « Tester la destination »
		Alors le résultat dit bientôt « “site”: Envoyé : HTTP 200 »
		Et le résultat dit « implant PHP version 2 »
		Et le répertoire de l'implant contient bientôt le document d'essai « machincast_test.json »

	# ─── Version de l'implant (https://github.com/dascritch/machincast/issues/781) ───

	Scénario: L'implant donne sa version à un envoi authentifié réussi, et à lui seul
		https://github.com/dascritch/machincast/issues/781 : dans l'en-tête X-MachinCast-Implant-Version de sa réponse ;
		un envoi refusé n'apprend rien de l'implant.
		Étant donné la destination « site » envoyée par un implant PHP, servi par PHP
		Quand l'implant reçoit un envoi tel que sa destination l'envoie
		Alors l'implant répond 200, et donne sa version, 2
		Quand l'implant reçoit un envoi signé d'une autre clé
		Alors l'implant répond 403, sans donner sa version

	Scénario: « Tester la destination » dit de remplacer un implant posé d'une version ancienne
		Un implant d'avant https://github.com/dascritch/machincast/issues/781 ne donne pas sa version : il est de la
		version 1.
		Étant donné la destination « site » envoyée par un implant PHP de la version 1, servi par PHP
		Quand la fenêtre du plugin s'ouvre
		Et je choisis la destination « site »
		Et je clique sur « Tester la destination »
		Alors le résultat dit bientôt « “site”: Envoyé : HTTP 200 »
		Et le résultat dit « L'implant PHP posé sur le serveur est de la version 1, et le plugin en est à la version 2 : regénérez-le, puis remplacez-le sur le serveur web. »

	Scénario: Une destination à l'implant généré d'une version ancienne le signale, dans sa fenêtre et dans le menu « Plugins », jusqu'à le regénérer
		Une destination enregistrée avant https://github.com/dascritch/machincast/issues/781 ne garde pas la version de
		son implant : il est de la version 1.
		Étant donné la destination « site » envoyée par un implant PHP, généré avant que l'implant ne donne sa version
		Alors le plugin signale « implant PHP à regénérer : site » dans le menu « Plugins »
		Quand la fenêtre du plugin s'ouvre
		Et je choisis la destination « site »
		Alors la fenêtre dit « Cet implant est de la version 1, et le plugin en est à la version 2 : regénérez-le, puis remplacez-le sur le serveur web. »
		Et la fenêtre dit « Version 2 : l'implant donne sa version, pour que MachinCast sache quand le remplacer. »
		Et le bouton « Regénérer l'implant PHP… » est proposé
		Quand je génère l'implant PHP de la destination dans un répertoire
		Alors la destination « site » est enregistrée, avec un implant de la version 2
		Et le bouton « Générer l'implant PHP… » est proposé
		Et le plugin ne signale rien dans le menu « Plugins »

	Scénario: Le script de l'implant ne change pas sans changer de version
		https://github.com/dascritch/machincast/issues/781 : changer le modèle du script, implant.PHP, c'est augmenter
		implant.VERSION, dire pourquoi dans implant.CHANGES, et noter ici l'empreinte du nouveau modèle.
		Alors le modèle du script de l'implant a l'empreinte SHA-256 de sa version :
			| version | empreinte                                                        |
			| 2       | 80cd5f48134d6ce96b35deece006f6bab4cbf197bf343c91cc37b4ae8120e329 |

	Scénario: Un implant tout juste généré est à jour, et le plugin ne signale rien
		Quand la fenêtre du plugin s'ouvre
		Et je crée la destination « site », envoyée par l'implant PHP
		Et je génère l'implant PHP de la destination dans un répertoire
		Alors la destination « site » est enregistrée, avec un implant de la version 2
		Et le script embarque sa version, 2
		Et le plugin ne signale rien dans le menu « Plugins »

	Scénario: Le nom du script de l'implant se copie, pour le coller dans l'adresse
		Quand la fenêtre du plugin s'ouvre
		Et je crée la destination « site », envoyée par l'implant PHP
		Et je génère l'implant PHP de la destination dans un répertoire
		Alors le nom du script se sélectionne dans la fenêtre
		Quand je clique sur « Copier le nom du script »
		Alors le presse-papiers contient le nom du script

	Scénario: Une adresse d'implant sans le nom du script répond 404, et la fenêtre dit de l'y ajouter
		Étant donné la destination « site » envoyée par un implant PHP, servi par PHP, à l'adresse de son répertoire
		Quand la fenêtre du plugin s'ouvre
		Et je choisis la destination « site »
		Et je clique sur « Tester la destination »
		Alors le résultat dit bientôt « “site”: Non envoyé : HTTP 404 »
		Et le résultat dit « L'adresse doit finir par le nom du script »
		Et le résultat dit le nom du script

	Plan du scénario: L'implant refuse ce qui ne vient pas de sa destination, et n'écrit rien
		Étant donné la destination « site » envoyée par un implant PHP, servi par PHP
		Quand l'implant reçoit un envoi <écart>
		Alors l'implant répond <code>
		Et le répertoire de l'implant ne contient que son script

		Exemples:
			| écart                                  | code |
			| en GET                                 | 405  |
			| sans jeton                             | 403  |
			| avec un autre jeton                    | 403  |
			| avec un second argument                | 403  |
			| signé d'une autre clé                  | 403  |
			| signé il y a 10 minutes                | 403  |
			| au fichier « ../dehors.xml »           | 400  |
			| au fichier « implant.php »             | 400  |
			| au fichier « abc.xml »                 | 400  |
			| sans fichier                           | 400  |

	Scénario: La fenêtre refuse un document au nom que l'implant d'une destination cochée refuserait
		Quand la fenêtre du plugin s'ouvre
		Et je crée la destination « site »
		Et je règle la destination :
			| champ        | valeur      |
			| Mode d'envoi | Implant PHP |
		Et j'enregistre la destination
		Et je crée la publication « emission »
		Et je coche la destination « site »
		Et j'ajoute le document « a.php », au template « x »
		Et j'enregistre la publication
		Alors le résultat dit « a.php »
		Et la portée « push_publication » n'a aucun paramètre
