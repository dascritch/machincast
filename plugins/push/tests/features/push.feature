# language: fr
Fonctionnalité: Le plugin « push » : les informations de l'antenne, poussées vers les partenaires
	En tant que directeur d'antenne,
	je veux avoir les informations identifiant nos programmes sur le RDS en FM et en DAB+,
	afin que nos auditeurs sachent ce qu'ils viennent d'écouter.

	https://github.com/dascritch/machincast/issues/123. Une destination (portée « push_destination » de la table
	parameters) dit où et comment envoyer : son mode d'envoi, HTTP ou l'implant PHP, son adresse, son authentification,
	ses tentatives ; ses secrets, chiffrés. Une publication (portée « push_publication ») dit quoi et quand : son
	déclencheur, ses destinations, et ses documents, chacun un fichier rendu d'un template Jinja2, ou lu du poste. À
	chaque changement d'événement ou de titre, Machin cast rend les documents de chaque publication active, et envoie
	à chacune de ses destinations ceux qui ont changé. Les envois ne bloquent jamais l'antenne : chaque destination
	envoie dans son propre fil, avec ses tentatives ; une destination qui échoue le note au log, une fois par heure au
	plus.

	Les règles, les envois et la fenêtre se jouent sans base dans push_rules.feature
	(https://github.com/dascritch/machincast/issues/916).

	Contexte:
		Étant donné la base de test
		Et la clé des secrets « une-cle-de-chiffrement-de-32-caracteres »
		Et un serveur HTTP qui reçoit les envois

	Plan du scénario: Le plugin s'abonne aux points du binaire qui le charge
		Quand le plugin « push » s'enregistre dans « <binaire> »
		Alors il s'abonne seulement à <points>

		Exemples:
			| binaire          | points                                                                                          |
			| Machin_cast      | « cast.start », « cast.stop », « cast.air_start », « cast.air_back », « cast.air_stop », « cast.event_start », « cast.sound_start », « cast.grid_reread », « cast.order » |
			| Machin_player    |                                                                                                 |
			| Machin_interface | « interface.launched », « interface.plugin_window », « interface.plugin_notice »                                          |

	Scénario: Chargé dans Machin cast, le plugin envoie l'antenne de la base, et note au log une destination injoignable
		Étant donné l'émission « Matinale », au nom public « La matinale », de 07:00 à 09:00
		Et le passage en cours de « Les Gaufres – Café à minuit » dans « Matinale »
		Et la destination « site », en HTTP, à l'adresse « /site/{filename} », de jeton « secret »
		Et la destination « panne », en HTTP, injoignable
		Et la publication « antenne », vers « site », « panne », avec le document « titre.txt » : « {{ event(0).name }} : {{ title(0).name }} »
		Quand le plugin « push », chargé dans Machin cast, apprend un nouveau titre
		Alors le serveur a reçu « /site/titre.txt » : « La matinale : Les Gaufres – Café à minuit »
		Et le serveur a reçu l'en-tête « Authorization » valant « Bearer secret »
		Et le log a un incident « push failed » de « panne »

	Scénario: Machin cast prend l'antenne de la base et de l'état que publie Machin player, masquage appliqué
		Étant donné l'émission « Matinale », au nom public « La matinale », qui masque ses sonores, de 07:00 à 09:00
		Et l'émission « Journal », au nom public « Le journal », de 09:00 à 09:15
		Et le passage terminé de « Radio – Jingle » dans « Matinale »
		Et le passage en cours de « Les Gaufres – Café à minuit » dans « Matinale »
		Et l'état publié : en cours « Les Gaufres – Café à minuit » dans « Matinale », puis « Rita – Tango » dans « Journal », événement suivant « Journal »
		Quand l'antenne est lue par Machin cast
		Alors l'antenne est :
			| quoi  | rang | nom         |
			| event | 0    | La matinale |
			| event | -1   | Le journal  |
			| title | 1    | La matinale |
			| title | 0    | La matinale |
			| title | -1   | Rita – Tango |

	Scénario: La grille ne publie que les émissions et les spéciaux, sans les sessions annulées
		Étant donné un plugin qui ajoute le mode d'envoi « Tiroir »
		Et la destination « agenda », du mode « tiroir »
		Et la publication « grille », déclenchée par la grille, vers « agenda », avec le document « grille.txt » : « {% for show in grid() %}{{ show.name }} {{ show.start | date }}{{ "\n" }}{% endfor %} »
		Et dans la grille, l'émission « Matinale », au nom public « La matinale », chaque jour de 07:00 à 09:00, depuis le 2026-12-01
		Et dans la grille, l'émission « Matinale » a sa session du 2026-12-02 annulée
		Et dans la grille, le spécial « Concert », le 2026-12-03 de 20:00 à 22:00
		Et dans la grille, le fil musical « Nuit », chaque jour de 00:00 à 06:00
		Quand Machin cast lit la grille, le 2026-12-01 à 08:00
		Alors le tiroir de « agenda » contient bientôt « grille.txt » :
			"""
			La matinale 2026-12-01
			La matinale 2026-12-03
			Concert 2026-12-03
			La matinale 2026-12-04
			La matinale 2026-12-05
			La matinale 2026-12-06
			La matinale 2026-12-07
			La matinale 2026-12-08
			La matinale 2026-12-09
			La matinale 2026-12-10
			La matinale 2026-12-11
			La matinale 2026-12-12
			La matinale 2026-12-13
			La matinale 2026-12-14
			"""

	Scénario: La fenêtre, au rôle de l'interface, crée une destination, ses secrets enregistrés chiffrés, jamais réaffichés
		Quand la fenêtre du plugin s'ouvre
		Et je crée la destination « rds_fm »
		Et je règle la destination :
			| champ            | valeur                      |
			| Adresse          | https://rds.example/push    |
			| Authentification | Identifiant et mot de passe |
			| Identifiant      | radio                       |
			| Mot de passe     | secret                      |
		Et j'enregistre la destination
		Alors la destination « rds_fm » est enregistrée, à l'adresse « https://rds.example/push », avec le secret « password » = « secret »
		Quand la fenêtre du plugin s'ouvre
		Et je choisis la destination « rds_fm »
		Alors le champ « Mot de passe » est vide, et dit « enregistré, laisser vide pour le garder »

	Scénario: La fenêtre, au rôle de l'interface, crée puis supprime une publication et sa destination
		Quand la fenêtre du plugin s'ouvre
		Et je crée la destination « RDS »
		Et j'enregistre la destination
		Et je crée la publication « onair »
		Et je coche la destination « RDS »
		Et j'ajoute le document « titre.xml », au template « {{ title(0).name }} »
		Et j'enregistre la publication
		Alors la publication « onair » est enregistrée, vers « rds », avec les documents « onair.xml », « titre.xml »
		Quand je supprime la publication choisie, en confirmant
		Et je supprime la destination choisie, en confirmant
		Alors aucune publication n'est enregistrée
		Et la portée « push_destination » n'a aucun paramètre
