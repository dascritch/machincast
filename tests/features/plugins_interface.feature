# language: fr
Fonctionnalité: Les plugins dans l'interface : l'onglet « Plugins » et le menu « Plugins »
	En tant que responsable du poste,
	je veux voir la liste des plugins et les activer depuis l'interface,
	afin de choisir les fonctions de ma radio sans éditer machincast.toml.

	https://github.com/dascritch/machincast/issues/587, ticket enfant de
	https://github.com/dascritch/machincast/issues/348. L'onglet « Plugins » des « Paramètres du service de
	diffusion… » liste chaque plugin du répertoire des plugins ; sa case l'active ou le désactive, dans [plugins]
	enabled. Le menu « Plugins » de la fenêtre principale ouvre la fenêtre de chaque plugin activé. Les plugins de ces
	scénarios sont créés dans un répertoire temporaire, désigné par [plugins] directory.

	Contexte:
		Étant donné le plugin « horloge » 1.2.0, pour « Machin_interface », décrit « Speaks the time » et en français « Dit l'heure »
		Et le plugin « cartes » 0.3, pour « Machin_webserver », décrit « Cards » et en français « Des cartes »
		Et le plugin « cartes » demande le plugin « absent » >=1
		Et le plugin « casse » dont le manifest a un JSON illisible

	Scénario: L'onglet « Plugins » déplie chaque plugin qui ne peut pas être activé, avec ses raisons
		Étant donné les plugins activés « horloge »
		Quand j'ouvre les paramètres du service
		Alors ils ont l'onglet « Plugins »
		Et l'onglet « Plugins » montre, un élément dépliable par plugin :
			| case      | plugin  | version | état          | déplié |
			| sans case | cartes  | 0.3     | pas activable | oui    |
			| sans case | casse   |         | pas activable | oui    |
			| cochée    | horloge | 1.2.0   | activable     | non    |
		Et le plugin « cartes », déplié, dit :
			| Des cartes                                              |
			| Il ne peut pas être activé :                            |
			| • il demande le plugin « absent », qui n'est pas activé |
		Et le plugin « casse », déplié, dit :
			| Il ne peut pas être activé : |
			| • manifest.json illisible    |
		Et le plugin « horloge », déplié, dit :
			| Dit l'heure |
		Et le plugin « cartes » se replie et se déplie
		Et l'onglet « Plugins » ne demande pas de relancer

	# ─── Illustrations et documentation (https://github.com/dascritch/machincast/issues/940) ───

	Scénario: Un plugin déplié montre, sous son texte et le lien vers son guide, la galerie de ses illustrations
		Son icône, puis ses captures d'écran, côte à côte, chacune de 100 pixels de haut au plus, et de toute sa largeur.
		Étant donné le plugin « horloge » a l'illustration « screen-fenêtre.png » de 400 × 200 pixels
		Et le plugin « horloge » a l'illustration « screen-bouton.png » de 60 × 30 pixels
		Et le plugin « horloge » a l'illustration « icon.svg »
		Et le plugin « horloge » a l'illustration « screen-illisible.png », qui n'est pas une image
		Et le plugin « horloge » a le guide « heure.md » et sa traduction « heure.en.md »
		Quand j'ouvre les paramètres du service
		Alors le plugin « horloge », déplié, montre des illustrations de :
			| 100 × 100 |
			| 60 × 30   |
			| 200 × 100 |
		Et ces illustrations sont sur une ligne, sous le texte et le lien vers le guide du plugin « horloge »
		Quand je suis le lien « Documentation du plugin » du plugin « horloge »
		Alors le navigateur ouvre le guide « heure.md » du plugin « horloge »

	Scénario: Une galerie plus large que l'onglet défile d'un bord à l'autre, sans rétrécir ses captures
		Étant donné le plugin « horloge » a l'illustration « screen-fenêtre.png » de 3000 × 200 pixels
		Quand j'ouvre les paramètres du service
		Alors le plugin « horloge », déplié, montre des illustrations de :
			| 1500 × 100 |
		Et la galerie du plugin « horloge » défile, et montre ses illustrations sur toute leur hauteur
		Et la molette, sur la galerie du plugin « horloge », fait défiler l'onglet

	Plan du scénario: Une capture traduite remplace la française pour un utilisateur en anglais
		Étant donné le plugin « horloge » a l'illustration « icon.svg »
		Et le plugin « horloge » a l'illustration « screen-fenêtre.png » de 400 × 200 pixels
		Et le plugin « horloge » a l'illustration « screen-fenêtre.en.png » de 600 × 200 pixels
		Alors le plugin « horloge » a, en <langue>, les illustrations <illustrations>

		Exemples:
			| langue   | illustrations                           |
			| français | « icon.svg », « screen-fenêtre.png »    |
			| anglais  | « icon.svg », « screen-fenêtre.en.png » |

	Scénario: Un plugin sans illustration ni guide n'en montre pas
		Quand j'ouvre les paramètres du service
		Alors le plugin « horloge », déplié, ne montre ni illustration, ni lien

	Scénario: Chaque plugin livré avec MachinCast a une illustration, et un guide dans la langue de la session
		Alors chaque plugin livré a une icône, la première de ses illustrations, toutes lisibles
		Et le guide de chaque plugin livré s'ouvre sur GitHub, en français et en anglais

	Scénario: Les préférences de l'interface n'ont pas d'onglet « Plugins »
		Quand j'ouvre les préférences de l'interface
		Alors elles n'ont pas l'onglet « Plugins »

	Scénario: Cocher un plugin l'active, et demande de relancer la diffusion, l'indexation et l'interface
		Quand j'ouvre les paramètres du service
		Et je coche le plugin « horloge »
		Alors les paramètres activent les plugins « horloge »
		Et l'onglet « Plugins » demande de relancer la diffusion, l'indexation et l'interface
		Et ce changement redémarre le service de diffusion

	Scénario: Décocher un plugin le désactive, même s'il ne peut plus être activé
		Étant donné les plugins activés « cartes », « horloge »
		Quand j'ouvre les paramètres du service
		Et je décoche le plugin « cartes »
		Alors les paramètres activent les plugins « horloge »

	Scénario: Un plugin activé qui n'est plus dans le répertoire se désactive
		Étant donné les plugins activés « horloge », « disparu »
		Quand j'ouvre les paramètres du service
		Alors le plugin « disparu », déplié, dit :
			| Il ne peut pas être activé :        |
			| • absent du répertoire des plugins |
		Quand je décoche le plugin « disparu »
		Alors les paramètres activent les plugins « horloge »

	# ─── Les plugins qu'un plugin demande (https://github.com/dascritch/machincast/issues/374) ───

	Scénario: Un plugin qui en demande un autre, activable, a sa case : le cocher coche aussi celui qu'il demande
		Étant donné le plugin « cadran » 1.0, pour « Machin_interface », décrit « A dial » et en français « Un cadran »
		Et le plugin « cadran » demande le plugin « horloge » >=1
		Quand j'ouvre les paramètres du service
		Alors le plugin « cadran » a une case décochée
		Quand je coche le plugin « cadran »
		Alors les paramètres activent les plugins « cadran », « horloge »
		Et le plugin « horloge » a une case cochée

	Scénario: Décocher un plugin décoche ceux qui le demandent
		Étant donné le plugin « cadran » 1.0, pour « Machin_interface », décrit « A dial » et en français « Un cadran »
		Et le plugin « cadran » demande le plugin « horloge » >=1
		Et les plugins activés « horloge », « cadran »
		Quand j'ouvre les paramètres du service
		Et je décoche le plugin « horloge »
		Alors les paramètres n'activent aucun plugin

	# ─── L'installation à la validation ──────────────────
	# Les tables d'un plugin ne sont créées que par son install.sh, qui lance machincast.plugins.installation : à la
	# validation des paramètres, chaque plugin qu'ils activent lance son install.sh ; ses tables sont créées après une
	# sauvegarde de la base.

	Scénario: Un plugin dont les tables sont à créer est activable, et l'onglet dit qu'elles le seront à la validation
		Étant donné le plugin « horloge » a la migration « horloge.0001.sonneries » qui crée la table « horloge__sonneries »
		Et le plugin « horloge » a l'install.sh du guide des plugins
		Et la base de production des scénarios est la base de test
		Quand j'ouvre les paramètres du service
		Alors le plugin « horloge », déplié, dit :
			| Dit l'heure                                                                                       |
			| Ses tables seront créées à la validation des paramètres, après une sauvegarde de la base. |
		Et l'onglet « Plugins » a « horloge » activable

	Scénario: Un plugin qui a des migrations, mais pas d'install.sh, ne peut pas être activé, et rien ne l'installe
		Étant donné le plugin « horloge » a la migration « horloge.0001.sonneries » qui crée la table « horloge__sonneries »
		Et le plugin « horloge » n'a pas d'install.sh
		Et la base de production des scénarios est la base de test
		Quand j'ouvre les paramètres du service
		Alors le plugin « horloge », déplié, dit :
			| Dit l'heure                                                  |
			| Il ne peut pas être activé :                                 |
			| • ses migrations n'ont pas de install.sh, qui crée ses tables |

	Scénario: À la validation, un plugin activé lance son install.sh, avec la sauvegarde et la configuration
		Étant donné le plugin « horloge » a un install.sh qui note ses arguments
		Quand je valide les paramètres en activant « horloge »
		Alors l'install.sh de « horloge » a reçu la sauvegarde et la configuration
		Et l'installation dit « plugin « horloge » installé »

	Scénario: À la validation, l'install.sh du plugin crée ses tables, après une sauvegarde de la base
		Étant donné le plugin « horloge » a la migration « horloge.0001.sonneries » qui crée la table « horloge__sonneries »
		Et le plugin « horloge » a l'install.sh du guide des plugins
		Et la base de production des scénarios est la base de test
		Quand je valide les paramètres en activant « horloge »
		Alors l'installation dit « plugin « horloge » installé »
		Et la table « horloge__sonneries » existe, après une sauvegarde de la base

	Scénario: Un install.sh en échec le dit, avec sa dernière ligne
		Étant donné le plugin « horloge » a un install.sh qui échoue en disant « paquet manquant »
		Quand je valide les paramètres en activant « horloge »
		Alors l'installation dit « installation du plugin « horloge » en échec, code 3 : paquet manquant »

	Scénario: Désactiver un plugin n'installe rien, et ne retire pas ses tables
		Étant donné les plugins activés « horloge »
		Quand j'ouvre les paramètres du service
		Et je décoche le plugin « horloge »
		Et je valide les paramètres
		Alors la validation n'installe aucun plugin

	Scénario: Les plugins activés s'écrivent dans [plugins] enabled, leurs réglages restent
		Étant donné un fichier de configuration avec « [plugins.horloge] » et « couleur = "rouge" # la couleur »
		Quand j'enregistre les plugins activés « horloge », « cartes »
		Alors le fichier active les plugins « horloge », « cartes »
		Et le fichier garde « couleur = "rouge" # la couleur »

	Scénario: Sans plugin activé, le fichier ne gagne pas de section [plugins]
		Étant donné un fichier de configuration sans section [plugins]
		Quand j'enregistre les plugins activés aucun
		Alors le fichier n'a pas de section [plugins]

	Scénario: Le menu « Plugins » a une entrée par plugin activé, qui ouvre sa fenêtre
		Étant donné les plugins activés « horloge »
		Et le plugin « horloge » apporte à sa fenêtre le réglage « Sonner les heures »
		Quand l'interface charge ses plugins
		Alors le menu « Plugins » propose « horloge… »
		Quand j'ouvre la fenêtre du plugin « horloge »
		Alors elle montre « horloge », « 1.2.0 », « Dit l'heure » et le réglage « Sonner les heures »
		Et elle a au moins la largeur de 70 caractères, pour que ses textes s'y lisent

	Scénario: Un plugin signale sur son entrée du menu « Plugins » ce qui demande d'y agir, et elle ouvre toujours sa fenêtre
		https://github.com/dascritch/machincast/issues/781 : au point « interface.plugin_notice », un plugin répond un court
		texte, à chaque ouverture du menu ; l'entrée le montre après son nom, avec l'icône d'avertissement.
		Étant donné les plugins activés « horloge »
		Et le plugin « horloge » signale « 2 sonneries à régler » dans le menu « Plugins »
		Quand l'interface charge ses plugins
		Alors le menu « Plugins » propose « horloge… — 2 sonneries à régler », avec l'icône d'avertissement
		Quand j'ouvre la fenêtre du plugin « horloge »
		Alors elle montre « horloge », « 1.2.0 », « Dit l'heure », et dit « Ce plugin n'apporte pas de réglages ici. »

	Scénario: Un plugin qui n'a rien à signaler garde son entrée du menu « Plugins » telle quelle
		Étant donné les plugins activés « horloge »
		Et le plugin « horloge » répond un texte vide au signalement du menu « Plugins »
		Quand l'interface charge ses plugins
		Alors le menu « Plugins » propose « horloge… »
		Et son entrée n'a pas d'icône

	Scénario: Un plugin sans réglages le dit dans sa fenêtre
		Étant donné les plugins activés « horloge »
		Quand l'interface charge ses plugins
		Et j'ouvre la fenêtre du plugin « horloge »
		Alors elle montre « horloge », « 1.2.0 », « Dit l'heure », et dit « Ce plugin n'apporte pas de réglages ici. »

	Scénario: La fenêtre d'un plugin n'a pas de bouton « Fermer », la croix et Échap la ferment
		https://github.com/dascritch/machincast/issues/959 : un plugin qui enregistre ferme sa fenêtre à la fin de son
		enregistrement, le bouton était de trop.
		Étant donné les plugins activés « horloge »
		Quand l'interface charge ses plugins
		Et j'ouvre la fenêtre du plugin « horloge »
		Alors elle n'a aucun bouton
		Et la touche Échap la ferme

	Scénario: Un plugin activé pendant que l'interface tourne se charge à l'ouverture de sa fenêtre, avec ses réglages
		Étant donné le plugin « horloge » apporte à sa fenêtre le réglage « Sonner les heures »
		Quand l'interface charge ses plugins
		Et j'active « horloge » pendant que l'interface tourne
		Et l'interface charge son menu « Plugins »
		Et j'ouvre la fenêtre du plugin « horloge »
		Alors l'interface a chargé « horloge »
		Et elle montre « horloge », « 1.2.0 », « Dit l'heure » et le réglage « Sonner les heures »

	Scénario: Un plugin désactivé pendant que l'interface tourne ne lui répond plus, jusqu'à ce qu'il soit réactivé
		https://github.com/dascritch/machincast/issues/1138 : la fenêtre de « push » dit aussitôt quel mode d'envoi manque.
		Étant donné le plugin « horloge » apporte à sa fenêtre le réglage « Sonner les heures »
		Et les plugins activés « horloge »
		Quand l'interface charge ses plugins
		Et je désactive « horloge » pendant que l'interface tourne
		Et l'interface suit la liste des plugins
		Alors l'interface n'a aucun plugin, et « horloge » ne lui répond plus
		Quand j'active « horloge » pendant que l'interface tourne
		Et l'interface suit la liste des plugins
		Alors l'interface a chargé « horloge »
		Et « horloge » lui répond

	Scénario: Un plugin de sortie virtuelle désactivé ne permet plus une antenne sans carte son
		https://github.com/dascritch/machincast/issues/822 : la page « Cartes son » lit cette liste.
		Étant donné le plugin « horloge » apporte à sa fenêtre le réglage « Sonner les heures »
		Et le plugin « horloge » déclare une sortie virtuelle
		Et les plugins activés « horloge »
		Quand l'interface charge ses plugins
		Alors les sorties virtuelles de l'interface sont « horloge »
		Quand je désactive « horloge » pendant que l'interface tourne
		Et l'interface suit la liste des plugins
		Alors l'interface n'a aucune sortie virtuelle

	Scénario: Deux plugins activés ensemble se chargent dans l'ordre, celui qui est demandé d'abord
		Étant donné le plugin « aiguilles » 1.0, pour « Machin_interface », décrit « Hands » et en français « Des aiguilles »
		Et le plugin « aiguilles » demande le plugin « horloge » >=1
		Quand l'interface charge ses plugins
		Et j'active « aiguilles » pendant que l'interface tourne
		Et j'active « horloge » pendant que l'interface tourne
		Et l'interface suit la liste des plugins
		Alors l'interface a chargé « horloge »
		Et l'interface a chargé « aiguilles »

	Scénario: Un plugin qui ne peut pas être chargé dit pourquoi dans sa fenêtre, à la place de ses réglages
		Étant donné les plugins activés « cartes »
		Et le plugin « cartes » s'accroche aussi à « Machin_interface »
		Quand l'interface charge ses plugins
		Et j'ouvre la fenêtre du plugin « cartes »
		Alors elle ne montre pas de réglages, et dit que le plugin n'est pas chargé, parce que « il demande le plugin « absent », qui n'est pas activé »

	Scénario: Sans plugin activé, le menu « Plugins » le dit
		Quand l'interface charge ses plugins
		Alors le menu « Plugins » propose seulement « Aucun plugin activé », grisé
