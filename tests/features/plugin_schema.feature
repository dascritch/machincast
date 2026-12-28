# language: fr
Fonctionnalité: Le schéma SQL d'un plugin et son installation
	https://github.com/dascritch/machincast/issues/586, ticket enfant de
	https://github.com/dascritch/machincast/issues/348 : les migrations d'un plugin sont dans son migrations/, préfixées
	de son nom, comme ses tables, « horloge__ » ; python -m machincast.plugins.installation, que lance son install.sh,
	seul à créer ses tables, les applique ou les annule après une sauvegarde, sans toucher au cœur. La « base de production » de ces scénarios est la base de test.

	Contexte:
		Étant donné le plugin « horloge », pour « Machin_player », avec la migration « horloge.0001.sonneries » qui crée la table « horloge__sonneries », lisible par « machincast_player »

	Scénario: Installer un plugin applique ses migrations après une sauvegarde de la base, sans toucher au cœur
		Quand le plugin « horloge » est installé
		Alors l'installation réussit
		Et une sauvegarde de la base précède « plugin « horloge » : 1 migration appliquée »
		Et la table « horloge__sonneries » existe, et « machincast_player » peut la lire
		Et les migrations du cœur sont toutes appliquées
		Quand le plugin « horloge » est installé
		Alors l'installation réussit, et dit « plugin « horloge » : rien à faire », sans sauvegarde

	Scénario: Désinstaller un plugin annule ses migrations après une sauvegarde, et ne touche à rien d'autre
		Étant donné le plugin « horloge » installé, et un sonore en base
		Quand le plugin « horloge » est désinstallé
		Alors l'installation réussit
		Et une sauvegarde de la base précède « plugin « horloge » : 1 migration annulée »
		Et la table « horloge__sonneries » n'existe pas
		Et les migrations du cœur sont toutes appliquées, et le sonore est toujours en base

	Scénario: Avec --simulation, l'installation dit ce qu'elle ferait, sans rien faire
		Quand le plugin « horloge » est installé avec --simulation
		Alors l'installation réussit, et dit « plugin « horloge », simulation : sauvegarde, puis application de horloge.0001.sonneries », sans sauvegarde
		Et la table « horloge__sonneries » n'existe pas

	Scénario: Tant que ses tables ne sont pas créées, le plugin est écarté, et la raison dit comment l'installer
		Quand MachinCast vérifie si « horloge » peut être activé
		Alors il ne peut pas l'être, parce que « ses tables ne sont pas créées : activez-le dans les paramètres du service de Machin interface, qui l'installe, ou lancez {plugins}/horloge/install.sh »
		Quand le plugin « horloge » est installé
		Et MachinCast vérifie si « horloge » peut être activé
		Alors il peut l'être

	Scénario: Un binaire vérifie les tables d'un plugin sous son seul rôle, comme le service de diffusion
		https://github.com/dascritch/machincast/issues/759 : le compte du service de diffusion n'a d'autres droits que
		ceux de son rôle. Machin player vérifiait les migrations d'un plugin sous le compte qui le lance : sous le
		service, la lecture des migrations appliquées lui était refusée, et il écartait le plugin, comme les couleurs des
		émissions de la grille que pousse le plugin « push ».
		Étant donné le plugin « horloge » installé, et un sonore en base
		Quand MachinCast vérifie si « horloge » peut être activé
		Alors il peut l'être
		Quand le rôle « machincast_player » ne peut plus lire les migrations appliquées
		Et MachinCast vérifie si « horloge » peut être activé
		Alors il ne peut pas l'être, ses tables ne pouvant pas être vérifiées

	Scénario: L'onglet « Plugins », qui l'installe à sa validation, ne l'écarte pas pour ses tables à créer
		Quand l'onglet « Plugins » vérifie si « horloge » peut être activé
		Alors il peut l'être

	Scénario: Une table demandée qui manque dit comment l'installer
		Étant donné le plugin « horloge » installé, et un sonore en base
		Et le plugin « horloge » demande la table « horloge_reveils »
		Quand MachinCast vérifie si « horloge » peut être activé
		Alors il ne peut pas l'être, parce que « la table « horloge_reveils » manque : installez le plugin avec {plugins}/horloge/install.sh »

	Plan du scénario: Des migrations fautives refusent l'installation, sans rien faire
		Étant donné que le plugin « horloge » a <défaut>
		Quand le plugin « horloge » est installé
		Alors l'installation est refusée, code 2, parce que « <raison> », sans sauvegarde
		Et la table « horloge__sonneries » n'existe pas

		Exemples:
			| défaut                                       | raison                                                                                                        |
			| la migration « 0002.alarmes »                | migration 0002.alarmes.sql : son nom commence par « horloge. »                                                 |
			| la migration « horloge.0002.alarmes » sans son annulation | migration horloge.0002.alarmes.sql : son annulation horloge.0002.alarmes.rollback.sql manque     |
			| la migration « horloge.0002.alarmes » qui donne à « machincast_indexer » | migration horloge.0002.alarmes.sql : elle laisse à machincast_indexer, le rôle d'un binaire où il ne s'accroche pas, un droit qu'une migration suivante doit lui retirer (REVOKE) : SELECT ON sounds |
			| la migration « horloge.0002.alarmes » qui crée la table « alarmes » | migration horloge.0002.alarmes.sql : la table « alarmes » commence par « horloge__ » |
			| la migration « horloge.0002.alarmes » qui crée la vue « horloge_alarmes » | migration horloge.0002.alarmes.sql : la table « horloge_alarmes » commence par « horloge__ » |
			| des migrations, mais pas d'install.sh        | ses migrations n'ont pas de install.sh, qui crée ses tables                                                   |

	# ─── Un plugin change de binaires (https://github.com/dascritch/machincast/issues/1124, issues/1138) ───

	Scénario: Un plugin qui quitte un binaire retire ses droits à l'ancien rôle, sans quoi il est refusé
		La migration qui les lui donnait reste, déjà appliquée ; une migration suivante les retire.
		Étant donné le plugin « horloge » installé, et un sonore en base
		Et que le plugin « horloge » ne s'accroche plus qu'à « Machin_interface »
		Quand le plugin « horloge » est installé
		Alors l'installation est refusée, code 2, parce que « migration horloge.0001.sonneries.sql : elle laisse à machincast_player, le rôle d'un binaire où il ne s'accroche pas, un droit qu'une migration suivante doit lui retirer (REVOKE) : SELECT ON horloge__sonneries », sans sauvegarde
		Étant donné que la migration « horloge.0002.depart » du plugin dit :
			"""
			GRANT SELECT, INSERT ON horloge__sonneries TO machincast_interface;
			REVOKE SELECT ON horloge__sonneries FROM machincast_player;
			"""
		Quand le plugin « horloge » est installé
		Alors l'installation réussit
		Et les droits sur la table « horloge__sonneries » sont :
			| rôle                 | droits         |
			| machincast_interface | INSERT, SELECT |

	Scénario: Un plugin qui s'accroche à un binaire de plus donne ses droits au nouveau rôle, sans élargir ceux des autres
		Étant donné le plugin « horloge » installé, et un sonore en base
		Et que le plugin « horloge » ne s'accroche plus qu'à « Machin_player, Machin_interface »
		Et que la migration « horloge.0002.arrivee » du plugin dit :
			"""
			GRANT SELECT, INSERT, DELETE ON horloge__sonneries TO machincast_interface;
			"""
		Quand le plugin « horloge » est installé
		Alors l'installation réussit
		Et les droits sur la table « horloge__sonneries » sont :
			| rôle                 | droits                 |
			| machincast_interface | DELETE, INSERT, SELECT |
			| machincast_player    | SELECT                 |

	Plan du scénario: Un droit résiduel se reconnaît, droit par droit et table par table
		Quand les migrations d'un plugin disent « <migrations> »
		Alors il reste à « machincast_player » : <reste>

		Exemples:
			| migrations                                                                                                        | reste                               |
			| GRANT SELECT ON a TO machincast_player; REVOKE SELECT ON a FROM machincast_player;                                | rien                                |
			| GRANT SELECT, INSERT ON a TO machincast_player; REVOKE SELECT ON a FROM machincast_player;                        | insert a                            |
			| GRANT SELECT, INSERT ON a TO machincast_player; REVOKE ALL PRIVILEGES ON a FROM machincast_player CASCADE;        | rien                                |
			| GRANT SELECT ON a, b TO machincast_player; REVOKE SELECT ON b FROM machincast_player;                             | select a                            |
			| GRANT SELECT ON a TO machincast_player, machincast_interface; REVOKE SELECT ON a FROM machincast_interface;       | select a                            |
			| GRANT UPDATE (jour, heure) ON a TO machincast_player; REVOKE UPDATE (jour) ON a FROM machincast_player;           | update (jour, heure) a              |
			| GRANT UPDATE (jour) ON a TO machincast_player; REVOKE UPDATE (jour) ON a FROM machincast_player;                  | rien                                |
			| GRANT ALL ON a TO machincast_player; REVOKE SELECT, INSERT, UPDATE, DELETE, TRUNCATE ON a FROM machincast_player; | references a, trigger a, maintain a |
			| REVOKE SELECT ON a FROM machincast_player; GRANT SELECT ON a TO machincast_player WITH GRANT OPTION;              | select a                            |
			| GRANT SELECT ON TABLE public."a" TO "machincast_player"; REVOKE SELECT ON a FROM machincast_player;               | rien                                |
			| GRANT SELECT ON a TO machincast_player; REVOKE GRANT OPTION FOR SELECT ON a FROM machincast_player;               | select a                            |
			| GRANT machincast_interface TO machincast_player;                                                                  | machincast_interface                |
			| GRANT SELECT ON a TO machincast_interface;                                                                        | rien                                |

	Scénario: Machin maintenance-db ne crée pas les tables d'un plugin : seul son install.sh les crée
		Étant donné les plugins activés « horloge »
		Quand la maintenance met à jour le schéma de la base
		Alors la table « horloge__sonneries » n'existe pas

	Scénario: Le préfixe d'un plugin au nom composé change son tiret en « _ »
		Alors les tables du plugin « mini-horloge » commencent par « mini_horloge__ »
