# language: fr
Fonctionnalité: Pilotage de la diffusion depuis l'interface
	En tant que technicien d'antenne,
	je veux démarrer et arrêter la diffusion depuis l'interface,
	afin de ne pas avoir besoin d'un terminal.

	https://github.com/dascritch/machincast/issues/25, spec § 8.11. Le menu « Diffusion » appelle systemctl sur le
	service machincast.service, que la règle polkit d'install.sh --service autorise avec l'authentification d'un
	administrateur (https://github.com/dascritch/machincast/issues/22) : jamais sudo. Sans service, l'interface dit que
	l'installation n'est pas définitive, et comment la terminer ; le menu pilote alors une diffusion d'essai : Machin
	lecture lancé dans une fenêtre de terminal, qu'arrêter arrête par SIGTERM, comme Ctrl-C. Son processus
	est celui qui répond sur la socket d'état. Redémarrer n'est plus proposé (https://github.com/dascritch/machincast/issues/223) :
	arrêter puis démarrer fait de même. Ce n'est pas « Machin player --simulation », qui ne joue rien. Les commandes systemctl et konsole du scénario sont des imitations, en tête du PATH :
	elles notent leurs arguments, et répondent ce que dit le scénario ; systemctl
	change l'état du service qu'il imite.

	Contexte:
		Étant donné le poste à l'heure de Paris
		Et l'horloge de l'interface au « 2026-10-20 16:40:00 »
		Et les événements :
			| name     | public_name | priority               | starts_at | ends_at | days |
			| Continue |             | background_programming |           |         |      |

	# ─── Avec le service ───────────────────────────────────────

	Plan du scénario: Le menu « Diffusion » ne montre que l'entrée que permet l'état du service
		Étant donné le service de diffusion installé, <etat>
		Quand la fenêtre de l'interface s'ouvre
		Alors la barre de menus a les menus « Fichier », « Affichage », « Onglets », « Tableau », « Diffusion », « Plugins », « Maintenance », « Aide »
		Et le menu « Diffusion » a les entrées :
			| entrée                                | état       | raccourci | infobulle                                               |
			| Moniteur de l'antenne               | active     | Alt+P     | Écouter l'antenne sur la sortie de pré-écoute, aussitôt |
			| —                                     |            |           |                                                         |
			| <entree>                              | active     |           |                                                         |
			| —                                     |            |           |                                                         |
			| Recommencer                           | active   |           |                                                         |
			| Sauter                                | active   |           |                                                         |
			| Insérer après ce sonore               | active   |           |                                                         |
			| Couper                                | active   |           |                                                         |
			| — |  |  |  |
			| Régénérer les prochains titres | active |  |  |
		Et la barre d'état ne signale pas d'installation à terminer

		Exemples:
			| etat      | entree                |
			| arrêté    | Démarrer la diffusion |
			| en marche | Arrêter la diffusion  |
			| en échec  | Démarrer la diffusion |

	Plan du scénario: Chaque entrée appelle systemctl sur le service, sans sudo, et la barre d'état dit ce qu'il en est
		Étant donné le service de diffusion installé, <etat>
		Quand la fenêtre de l'interface s'ouvre
		Et je choisis « <entree> » dans le menu « Diffusion »
		Alors systemctl a reçu bientôt « <verbe> machincast.service »
		Et la barre d'état annonce bientôt « <annonce> »

		Exemples:
			| etat      | entree                  | verbe   | annonce               |
			| arrêté    | Démarrer la diffusion   | start   | Diffusion démarrée.   |
			| en marche | Arrêter la diffusion    | stop    | Diffusion arrêtée.    |

	Plan du scénario: Un service démarré dont Machin player s'arrête aussitôt : une alerte le dit, avec ce que veut dire son code et le journal du service
		https://github.com/dascritch/machincast/issues/376 : systemctl réussit dès que Machin player est lancé ; après une
		mise à jour, le service d'avant appelait « Machin lecture », que Machin refuse, avec le code 2.
		Étant donné le service de diffusion installé, arrêté
		Et Machin player qui s'arrête aussitôt lancé par le service, avec le code <code>, le service <état>
		Et le journal du service qui finit par « <ligne> »
		Quand la fenêtre de l'interface s'ouvre
		Et je choisis « Démarrer la diffusion » dans le menu « Diffusion »
		Alors une alerte dit bientôt « Diffusion non démarrée : Machin player s'est arrêté, code de sortie <code>. <sens> Machin logs, dans un terminal, en dit plus. »
		Et elle montre en détails les lignes du journal « Started machincast.service » et « <ligne> »
		Et la barre d'état annonce bientôt « Diffusion non démarrée : Machin player s'est arrêté, code de sortie <code>. <sens> »

		Exemples:
			| code | état                | ligne                         | sens                                                                                                                  |
			| 2    | en échec            | Machin: unknown binary: lecture | Sa configuration ou son appel est invalide : après une mise à jour de MachinCast, relancer ./install.sh, qui met le service à jour. |
			| 1    | relancé par systemd | base de données injoignable   | La base de données est injoignable, la sortie audio indisponible, ou un autre Machin player diffuse déjà.             |

	Scénario: Un service démarré dont Machin player tient ne fait pas d'alerte
		Étant donné le service de diffusion installé, arrêté
		Quand la fenêtre de l'interface s'ouvre
		Et je choisis « Démarrer la diffusion » dans le menu « Diffusion »
		Alors la barre d'état annonce bientôt « Diffusion démarrée. »
		Et aucune alerte ne dit que la diffusion n'a pas démarré

	Scénario: Une authentification refusée laisse la diffusion telle quelle, et la barre d'état le dit
		Étant donné le service de diffusion installé, arrêté
		Et systemctl refuse en disant « Access denied »
		Quand la fenêtre de l'interface s'ouvre
		Et je choisis « Démarrer la diffusion » dans le menu « Diffusion »
		Alors la barre d'état annonce bientôt « Diffusion non démarrée : Access denied »

	Scénario: Le menu suit l'état du service quand il s'ouvre
		Étant donné le service de diffusion installé, arrêté
		Quand la fenêtre de l'interface s'ouvre
		Et le service de diffusion passe en marche
		Et j'ouvre le menu « Diffusion »
		Alors le menu « Diffusion » a les entrées :
			| entrée                                | état     | raccourci | infobulle                                               |
			| Moniteur de l'antenne               | active   | Alt+P     | Écouter l'antenne sur la sortie de pré-écoute, aussitôt |
			| —                                     |          |           |                                                         |
			| Arrêter la diffusion | active |           |                                                         |
			| —                                     |          |           |                                                         |
			| Recommencer                           | active   |           |                                                         |
			| Sauter                                | active   |           |                                                         |
			| Insérer après ce sonore               | active   |           |                                                         |
			| Couper                                | active   |           |                                                         |
			| — |  |  |  |
			| Régénérer les prochains titres | active |  |  |

	Scénario: Après une commande, le menu suit le nouvel état du service
		Étant donné le service de diffusion installé, arrêté
		Quand la fenêtre de l'interface s'ouvre
		Et je choisis « Démarrer la diffusion » dans le menu « Diffusion »
		Alors la barre d'état annonce bientôt « Diffusion démarrée. »
		Et le menu « Diffusion » a les entrées :
			| entrée                                | état     | raccourci | infobulle                                               |
			| Moniteur de l'antenne               | active   | Alt+P     | Écouter l'antenne sur la sortie de pré-écoute, aussitôt |
			| —                                     |          |           |                                                         |
			| Arrêter la diffusion | active |           |                                                         |
			| —                                     |          |           |                                                         |
			| Recommencer                           | active   |           |                                                         |
			| Sauter                                | active   |           |                                                         |
			| Insérer après ce sonore               | active   |           |                                                         |
			| Couper                                | active   |           |                                                         |
			| — |  |  |  |
			| Régénérer les prochains titres | active |  |  |

	Scénario: Le service installé pendant que l'interface est ouverte se pilote dès l'ouverture du menu
		Étant donné le service de diffusion non installé
		Quand la fenêtre de l'interface s'ouvre
		Et le service de diffusion s'installe, arrêté
		Et j'ouvre le menu « Diffusion »
		Alors le menu « Diffusion » a les entrées :
			| entrée                                | état     | raccourci | infobulle                                               |
			| Moniteur de l'antenne               | active   | Alt+P     | Écouter l'antenne sur la sortie de pré-écoute, aussitôt |
			| —                                     |          |           |                                                         |
			| Démarrer la diffusion | active |           |                                                         |
			| —                                     |          |           |                                                         |
			| Recommencer                           | active   |           |                                                         |
			| Sauter                                | active   |           |                                                         |
			| Insérer après ce sonore               | active   |           |                                                         |
			| Couper                                | active   |           |                                                         |
			| — |  |  |  |
			| Régénérer les prochains titres | active |  |  |
		Et la barre d'état ne signale pas d'installation à terminer

	# ─── Sans le service ───────────────────────────────────────

	Scénario: Sans service, la barre d'état dit que l'installation n'est pas définitive, et le menu pilote une diffusion d'essai
		Étant donné le service de diffusion non installé
		Quand la fenêtre de l'interface s'ouvre
		Alors la barre d'état signale « Installation non définitive : diffusion sans service », avec l'infobulle « La diffusion ne démarre pas avec le poste, et ne redémarre pas seule après un plantage. Sur un ordinateur dédié à l'antenne, installer le service : ./install.sh --service (INSTALL.fr.md, Service de diffusion). »
		Et la barre de menus a les menus « Fichier », « Affichage », « Onglets », « Tableau », « Diffusion », « Plugins », « Maintenance », « Aide »
		Et le menu « Diffusion » a les entrées :
			| entrée                                | état     | raccourci | infobulle                                                  |
			| Moniteur de l'antenne               | active   | Alt+P     | Écouter l'antenne sur la sortie de pré-écoute, aussitôt    |
			| —                                     |          |           |                                                            |
			| Démarrer la diffusion d'essai | active |           | Sans service : Machin player dans une fenêtre de terminal |
			| —                                     |          |           |                                                            |
			| Recommencer                           | active   |           |                                                         |
			| Sauter                                | active   |           |                                                         |
			| Insérer après ce sonore               | active   |           |                                                         |
			| Couper                                | active   |           |                                                         |
			| — |  |  |  |
			| Régénérer les prochains titres | active |  |  |

	Scénario: Sans service, « Démarrer la diffusion d'essai » lance Machin player et Machin cast comme le service, dans une fenêtre de terminal
		Étant donné le service de diffusion non installé
		Et le terminal « konsole » du poste
		Et l'interface lancée sur la configuration du service
		Quand la fenêtre de l'interface s'ouvre
		Et je choisis « Démarrer la diffusion d'essai » dans le menu « Diffusion »
		Alors le terminal a lancé bientôt Machin player et Machin cast, comme le service
		Et la barre d'état annonce « Diffusion d'essai lancée dans un terminal : Ctrl-C l'y arrête. »
		Et systemctl n'a reçu que des demandes d'état

	Scénario: Une interface sur une autre configuration que le service lance quand même la diffusion d'essai comme lui, et le dit
		Étant donné le service de diffusion non installé
		Et le terminal « konsole » du poste
		Quand la fenêtre de l'interface s'ouvre
		Et je choisis « Démarrer la diffusion d'essai » dans le menu « Diffusion »
		Alors le terminal a lancé bientôt Machin player et Machin cast, comme le service
		Et la barre d'état annonce que la diffusion d'essai lit la configuration du service, et non celle de l'interface

	Scénario: Sans service, une diffusion d'essai qui tourne s'arrête, mais ne se relance pas
		Étant donné le service de diffusion non installé
		Et une diffusion d'essai qui tourne, lancée à la main
		Quand la fenêtre de l'interface s'ouvre
		Et l'état du binaire lecture est bientôt « En diffusion » sur l'onglet Antenne
		Et j'ouvre le menu « Diffusion »
		Alors le menu « Diffusion » a les entrées :
			| entrée                                | état     | raccourci | infobulle                                                             |
			| Moniteur de l'antenne               | active   | Alt+P     | Écouter l'antenne sur la sortie de pré-écoute, aussitôt               |
			| —                                     |          |           |                                                                       |
			| Arrêter la diffusion d'essai | active |           | Sans service : arrête le Machin player lancé à la main, comme Ctrl-C |
			| —                                     |          |           |                                                                       |
			| Recommencer                           | active   |           |                                                         |
			| Sauter                                | active   |           |                                                         |
			| Insérer après ce sonore               | active   |           |                                                         |
			| Couper                                | active   |           |                                                         |
			| — |  |  |  |
			| Régénérer les prochains titres | active |  |  |

	Scénario: Sans service, les plugins changent dans l'interface, et leur fenêtre dit que la diffusion garde les anciens
		https://github.com/dascritch/machincast/issues/1138 : seul le service redémarre de lui-même.
		Étant donné le service de diffusion non installé
		Et une diffusion d'essai qui tourne, lancée à la main
		Et les paramètres du service activeront le plugin « simulation »
		Quand la fenêtre de l'interface s'ouvre
		Et l'état du binaire lecture est bientôt « En diffusion » sur l'onglet Antenne
		Alors la fenêtre du plugin « simulation » n'avertit de rien
		Quand je choisis « Paramètres du service… » dans le menu « Fichier »
		Alors l'interface a chargé le plugin « simulation »
		Et la fenêtre du plugin « simulation » avertit « ⚠️ Machin player et Machin cast tournent encore avec les anciens paramètres du service, plugins compris : relancez-les. »
		Quand je choisis « Arrêter la diffusion d'essai » dans le menu « Diffusion »
		Alors la barre d'état annonce bientôt « Diffusion d'essai arrêtée. »
		Et la fenêtre du plugin « simulation » n'avertit de rien

	# ─── Machin demo (https://github.com/dascritch/machincast/issues/1171) ───

	Scénario: Avec Machin demo, des paramètres du service changés relancent la diffusion, comme avec le service
		Étant donné le service de diffusion non installé
		Et l'interface lancée par Machin demo
		Et une diffusion d'essai qui tourne, lancée à la main
		Et les paramètres du service activeront le plugin « simulation »
		Quand la fenêtre de l'interface s'ouvre
		Et l'état du binaire lecture est bientôt « En diffusion » sur l'onglet Antenne
		Et je choisis « Paramètres du service… » dans le menu « Fichier »
		Alors Machin demo est prévenu 1 fois
		Et la barre d'état annonce « Paramètres du service enregistrés : la diffusion redémarre pour les prendre… »
		Et la fenêtre du plugin « simulation » n'avertit de rien

	Scénario: Avec Machin demo, une diffusion arrêtée le reste, et la barre d'état ne dit pas qu'elle redémarre
		Machin demo ne relance pas un programme arrêté exprès ; prévenu, il relance Machin cast.
		Étant donné le service de diffusion non installé
		Et l'interface lancée par Machin demo
		Et les paramètres du service activeront le plugin « simulation »
		Quand la fenêtre de l'interface s'ouvre
		Et je choisis « Paramètres du service… » dans le menu « Fichier »
		Alors Machin demo est prévenu 1 fois
		Et la barre d'état annonce « Réglages enregistrés dans …/machincast.toml ; Machin player les prendra à son prochain démarrage. »

	Scénario: Avec Machin demo, une préférence de l'interface ne relance rien
		Étant donné le service de diffusion non installé
		Et l'interface lancée par Machin demo
		Et les préférences régleront seulement la pré-écoute « casque-usb »
		Quand la fenêtre de l'interface s'ouvre
		Et je choisis « Préférences de l'interface… » dans le menu « Fichier »
		Alors la barre d'état annonce « Réglages enregistrés dans …/machincast.toml. »
		Et Machin demo est prévenu 0 fois

	Scénario: Les programmes que lance l'interface n'héritent pas de son lien avec Machin demo
		Étant donné la variable d'environnement « MACHINCAST_DEMO », à « 1234 »
		Quand l'interface cherche le Machin demo qui l'a lancée
		Alors elle trouve le processus 1234
		Et la variable d'environnement « MACHINCAST_DEMO » n'existe plus

	Scénario: Machin demo tué, les paramètres du service s'enregistrent, et valent au prochain démarrage
		Étant donné le service de diffusion non installé
		Et l'interface lancée par Machin demo
		Et les paramètres du service activeront le plugin « simulation »
		Quand la fenêtre de l'interface s'ouvre
		Et Machin demo est tué
		Et je choisis « Paramètres du service… » dans le menu « Fichier »
		Alors la barre d'état annonce « Réglages enregistrés dans …/machincast.toml ; Machin player les prendra à son prochain démarrage. »

	Plan du scénario: La diffusion attend qu'un plugin ait créé ses tables pour redémarrer : elle le refuserait
		Étant donné le service de diffusion <service>
		Et l'interface lancée par Machin demo
		Et une diffusion d'essai qui tourne, lancée à la main
		Et les paramètres du service activeront le plugin « simulation »
		Et l'installation de ce plugin prend son temps
		Quand la fenêtre de l'interface s'ouvre
		Et l'état du binaire lecture est bientôt « En diffusion » sur l'onglet Antenne
		Et je choisis « Paramètres du service… » dans le menu « Fichier »
		Alors la barre d'état annonce « Installation des plugins : simulation… »
		Et systemctl n'a reçu que des demandes d'état
		Et Machin demo est prévenu 0 fois
		Quand l'installation du plugin se termine
		Alors la barre d'état annonce bientôt « plugin « simulation » installé. Paramètres du service enregistrés : la diffusion redémarre pour les prendre… »
		Et <redémarrage>

		Exemples:
			| service             | redémarrage                                         |
			| non installé        | Machin demo est prévenu 1 fois                      |
			| installé, en marche | systemctl a reçu bientôt « restart machincast.service » |

	Scénario: Sans service, « Arrêter la diffusion d'essai » arrête Machin player comme Ctrl-C
		Étant donné le service de diffusion non installé
		Et une diffusion d'essai qui tourne, lancée à la main
		Quand la fenêtre de l'interface s'ouvre
		Et l'état du binaire lecture est bientôt « En diffusion » sur l'onglet Antenne
		Et je choisis « Arrêter la diffusion d'essai » dans le menu « Diffusion »
		Alors la barre d'état annonce « Arrêt de la diffusion d'essai demandé… »
		Et la barre d'état annonce bientôt « Diffusion d'essai arrêtée. »
		Et la diffusion d'essai s'est arrêtée par SIGTERM
		Et systemctl n'a reçu que des demandes d'état

	Scénario: Sans terminal sur le poste, la barre d'état dit comment lancer la diffusion d'essai
		Étant donné le service de diffusion non installé
		Et aucun terminal sur le poste
		Quand la fenêtre de l'interface s'ouvre
		Et je choisis « Démarrer la diffusion d'essai » dans le menu « Diffusion »
		Alors la barre d'état annonce « Aucun terminal trouvé (konsole, x-terminal-emulator) : lancer Machin trial à la main. »

	# ─── Témoins de la diffusion (https://github.com/dascritch/machincast/issues/322) ───

	Scénario: Le titre de l'onglet Antenne porte 🟩 tant que le service n'est pas installé, 🟥 dès qu'il l'est
		Étant donné le service de diffusion non installé
		Quand la fenêtre de l'interface s'ouvre
		Alors le titre de l'onglet Antenne est « 🟩 Antenne »
		Quand le service de diffusion s'installe, arrêté
		Et j'ouvre le menu « Diffusion »
		Alors le titre de l'onglet Antenne est « 🟥 Antenne »

	Plan du scénario: Avec le service installé, le titre de l'onglet Antenne porte 🟥, que la diffusion tourne ou non
		Étant donné le service de diffusion installé, <etat>
		Quand la fenêtre de l'interface s'ouvre
		Alors le titre de l'onglet Antenne est « 🟥 Antenne »

		Exemples:
			| etat      |
			| arrêté    |
			| en marche |
			| en échec  |

	# ─── Statut coloré de la diffusion (https://github.com/dascritch/machincast/issues/495) ───

	Plan du scénario: « En diffusion » est sur fond rouge en service, vert en essai, et le titre de la fenêtre porte le témoin et la radio
		Étant donné le service de diffusion <service>
		Et une diffusion d'essai qui tourne, lancée à la main
		Quand la fenêtre de l'interface s'ouvre
		Et l'état du binaire lecture est bientôt « En diffusion » sur l'onglet Antenne
		Alors l'état de la diffusion est sur fond <fond>, en texte <texte>, avec un liseré <fond> de 2 px
		Et le titre de la fenêtre est « MachinCast <témoin> Radio de test »
		Et le cartouche montre le bouton du moniteur, aux couleurs des autres boutons, pas à celles de son fond

		Exemples:
			| service              | fond    | texte   | témoin |
			| non installé         | #2e7d32 | #ffffff | 🟩     |
			| installé, en marche  | #c62828 | #ffffff | 🟥     |

	Plan du scénario: Pendant un blanc à l'antenne, le titre de la fenêtre garde le témoin de couleur, et l'état son liseré sans fond
		Étant donné le service de diffusion <service>
		Et une diffusion d'essai qui laisse un blanc, lancée à la main
		Quand la fenêtre de l'interface s'ouvre
		Alors l'état de la diffusion devient bientôt « Blanc à l'antenne », sans fond coloré, avec un liseré <fond> de 2 px
		Et le titre de la fenêtre est « MachinCast <témoin> Radio de test »
		Et le cartouche montre le bouton du moniteur, aux couleurs des autres boutons, pas à celles de son fond

		Exemples:
			| service              | fond    | témoin |
			| non installé         | #2e7d32 | 🟩     |
			| installé, en marche  | #c62828 | 🟥     |

	Scénario: Hors diffusion, l'état garde son liseré sans fond coloré, et le titre de la fenêtre porte ⛶
		Étant donné le service de diffusion non installé
		Et une diffusion d'essai qui tourne, lancée à la main
		Quand la fenêtre de l'interface s'ouvre
		Et l'état du binaire lecture est bientôt « En diffusion » sur l'onglet Antenne
		Et je choisis « Arrêter la diffusion d'essai » dans le menu « Diffusion »
		Alors l'état de la diffusion devient bientôt « À l'arrêt », sans fond coloré, avec un liseré #2e7d32 de 2 px
		Et le titre de la fenêtre est « MachinCast ⛶ Radio de test »
		Et le cartouche ne montre pas le bouton du moniteur, inutile à l'arrêt

	Scénario: Le service installé, arrêté : liseré rouge, et ⛶ dans le titre de la fenêtre
		Étant donné le service de diffusion installé, arrêté
		Quand la fenêtre de l'interface s'ouvre
		Alors l'état de la diffusion devient bientôt « À l'arrêt », sans fond coloré, avec un liseré #c62828 de 2 px
		Et le titre de la fenêtre est « MachinCast ⛶ Radio de test »
		Et le cartouche ne montre pas le bouton du moniteur, inutile à l'arrêt

	Plan du scénario: Le texte prend, du blanc ou du noir, celui qui contraste le plus avec le fond
		Alors sur le fond <fond>, le texte de l'état de la diffusion est <texte>

		Exemples:
			| fond    | texte   |
			| #c62828 | #ffffff |
			| #2e7d32 | #ffffff |
			| #ffeb3b | #000000 |
			| #66bb6a | #000000 |

	Scénario: La dernière ligne de la fenêtre dit « 🔇 Diffusion arrêtée » tant que la diffusion ne tourne pas
		Étant donné le service de diffusion non installé
		Et une diffusion d'essai qui tourne, lancée à la main
		Quand la fenêtre de l'interface s'ouvre
		Et l'état du binaire lecture est bientôt « En diffusion » sur l'onglet Antenne
		Alors la dernière ligne de la fenêtre ne dit pas « 🔇 Diffusion arrêtée »
		Quand je choisis « Arrêter la diffusion d'essai » dans le menu « Diffusion »
		Alors la dernière ligne de la fenêtre dit bientôt « 🔇 Diffusion arrêtée »

	Scénario: Sans diffusion, la dernière ligne de la fenêtre dit « 🔇 Diffusion arrêtée » dès l'ouverture
		Étant donné le service de diffusion installé, arrêté
		Quand la fenêtre de l'interface s'ouvre
		Alors la dernière ligne de la fenêtre dit bientôt « 🔇 Diffusion arrêtée »

	# ─── Maintenance de la base de données (https://github.com/dascritch/machincast/issues/127) ───

	Scénario: « Maintenance de la base de données… » lance Machin maintenance-db dans un terminal, sur la configuration de l'interface
		Étant donné le service de diffusion non installé
		Et le terminal « konsole » du poste
		Quand la fenêtre de l'interface s'ouvre
		Et je choisis « Maintenance de la base de données… » dans le menu « Maintenance »
		Alors l'interface a demandé confirmation, avec l'emplacement des sauvegardes : le répertoire des sauvegardes de sa configuration
		Et le terminal a lancé bientôt Machin maintenance-db, sur la configuration de l'interface, avec les sauvegardes dans le répertoire des sauvegardes de sa configuration, le terminal restant ouvert
		Et la barre d'état annonce « Maintenance de la base de données lancée dans un terminal : sauvegarde, vérification du schéma, optimisation. »

	Scénario: Les sauvegardes vont à l'emplacement choisi dans la confirmation
		Étant donné le service de diffusion non installé
		Et le terminal « konsole » du poste
		Et l'emplacement « /media/cle/sauvegardes » choisi pour les sauvegardes de la maintenance
		Quand la fenêtre de l'interface s'ouvre
		Et je choisis « Maintenance de la base de données… » dans le menu « Maintenance »
		Alors le terminal a lancé bientôt Machin maintenance-db, sur la configuration de l'interface, avec les sauvegardes dans « /media/cle/sauvegardes », le terminal restant ouvert

	# ─── Export de la base (https://github.com/dascritch/machincast/issues/347) ───

	Scénario: « Exporter la base… » sauvegarde la base de l'interface dans son répertoire des sauvegardes, sans terminal
		Étant donné le service de diffusion non installé
		Et l'export de la base qui réussit
		Quand la fenêtre de l'interface s'ouvre
		Et je choisis « Exporter la base… » dans le menu « Maintenance »
		Alors l'entrée « Exporter la base… » du menu « Maintenance » est inactive
		Et la barre d'état annonce bientôt la base exportée dans le répertoire des sauvegardes de sa configuration
		Et l'export a lancé Machin backup-db sur la configuration de l'interface, dans le répertoire des sauvegardes de sa configuration
		Et l'entrée « Exporter la base… » du menu « Maintenance » est active

	Scénario: Un export impossible dit pourquoi, sans l'horodatage de la ligne
		Étant donné le service de diffusion non installé
		Et l'export de la base qui échoue avec « sauvegarde impossible : pg_dump introuvable, installer postgresql-client »
		Quand la fenêtre de l'interface s'ouvre
		Et je choisis « Exporter la base… » dans le menu « Maintenance »
		Alors la barre d'état annonce bientôt « Export de la base impossible : sauvegarde impossible : pg_dump introuvable, installer postgresql-client »

	# ─── Export du fichier de paramètres (https://github.com/dascritch/machincast/issues/853) ───

	Scénario: « Exporter le fichier de paramètres… » copie le machincast.toml dans le répertoire des sauvegardes, sous un nom horodaté
		Étant donné le service de diffusion non installé
		Et le répertoire des sauvegardes dans le répertoire du scénario
		Et l'heure du poste à « 2026-12-14 13:30:05 »
		Et la liste des fichiers de MachinCast qui suit la configuration de l'interface
		Quand la fenêtre de l'interface s'ouvre
		Et je choisis « Exporter le fichier de paramètres… » dans le menu « Maintenance »
		Alors le répertoire des sauvegardes du scénario contient « machincast-2026-12-14T13-30-05.toml », identique au fichier de configuration
		Et la barre d'état annonce le fichier de paramètres exporté sous « machincast-2026-12-14T13-30-05.toml »
		Et ce fichier exporté est inscrit dans la liste des fichiers de MachinCast
		Et ce fichier exporté n'est lisible que par son propriétaire

	Scénario: Un export des paramètres impossible dit pourquoi, sans rien écrire
		Étant donné le service de diffusion non installé
		Et un fichier à la place du répertoire des sauvegardes
		Quand la fenêtre de l'interface s'ouvre
		Et je choisis « Exporter le fichier de paramètres… » dans le menu « Maintenance »
		Alors la barre d'état annonce un export du fichier de paramètres impossible

	Scénario: Une maintenance de la base non confirmée n'est pas lancée
		Étant donné le service de diffusion non installé
		Et le terminal « konsole » du poste
		Et la maintenance de la base non confirmée
		Quand la fenêtre de l'interface s'ouvre
		Et je choisis « Maintenance de la base de données… » dans le menu « Maintenance »
		Alors la barre d'état annonce « Maintenance de la base de données abandonnée : rien n'a été lancé. »
		Et le terminal n'a rien lancé

	Scénario: Sans terminal, la barre d'état dit comment lancer la maintenance à la main
		Étant donné le service de diffusion non installé
		Et aucun terminal sur le poste
		Quand la fenêtre de l'interface s'ouvre
		Et je choisis « Maintenance de la base de données… » dans le menu « Maintenance »
		Alors la barre d'état annonce « Aucun terminal trouvé (konsole, x-terminal-emulator) : lancer Machin maintenance-db à la main. »

	# ─── Paramètres du service (https://github.com/dascritch/machincast/issues/389) ───
	# Les préférences de l'interface valent aussitôt ; les paramètres du service redémarrent la diffusion, et
	# reviennent si elle ne redémarre pas.

	Scénario: Des paramètres du service changés redémarrent le service de diffusion, qui les prend
		Étant donné le service de diffusion installé, en marche
		Et le fichier de configuration de l'interface noté tel qu'il est
		Et les préférences régleront l'antenne « carte-2 » et la pré-écoute « preecoute-factice »
		Quand la fenêtre de l'interface s'ouvre
		Et je choisis « Paramètres du service… » dans le menu « Fichier »
		Alors la fenêtre ouverte est celle des paramètres du service
		Et systemctl a reçu bientôt « restart machincast.service »
		Et la barre d'état annonce bientôt « Diffusion démarrée. »
		Et le fichier de configuration donne l'antenne « carte-2 »

	Scénario: Un redémarrage refusé ramène les paramètres du service précédents, dans le fichier et dans l'interface
		Étant donné le service de diffusion installé, en marche
		Et systemctl refuse en disant « Access denied »
		Et le fichier de configuration de l'interface noté tel qu'il est
		Et les préférences régleront l'antenne « carte-2 » et la pré-écoute « preecoute-factice »
		Quand la fenêtre de l'interface s'ouvre
		Et je choisis « Paramètres du service… » dans le menu « Fichier »
		Alors systemctl a reçu bientôt « restart machincast.service »
		Et la barre d'état annonce bientôt « Diffusion non redémarrée : les paramètres du service précédents sont revenus, dans le fichier de configuration et dans l'interface. »
		Et le fichier de configuration est revenu tel qu'il était
		Et l'interface n'a pas d'antenne réglée

	Scénario: Des paramètres du service changés, service arrêté, valent au prochain démarrage, sans redémarrage
		Étant donné le service de diffusion installé, arrêté
		Et les préférences régleront l'antenne « carte-2 » et la pré-écoute « preecoute-factice »
		Quand la fenêtre de l'interface s'ouvre
		Et je choisis « Paramètres du service… » dans le menu « Fichier »
		Alors systemctl n'a reçu que des demandes d'état
		Et le fichier de configuration donne l'antenne « carte-2 »

	Scénario: Les préférences de l'interface ne redémarrent jamais la diffusion
		Étant donné le service de diffusion installé, en marche
		Et les préférences régleront seulement la pré-écoute « casque-usb »
		Quand la fenêtre de l'interface s'ouvre
		Et je choisis « Préférences de l'interface… » dans le menu « Fichier »
		Alors la fenêtre ouverte est celle des préférences de l'interface
		Et systemctl n'a reçu que des demandes d'état
		Et le fichier de configuration donne la pré-écoute « casque-usb »
		Et la barre d'état annonce « Réglages enregistrés dans …/machincast.toml. »

	# ─── Serveur intranet (https://github.com/dascritch/machincast/issues/538) ───

	Scénario: Allumer l'intranet dans les paramètres du service redémarre son unité, et donne l'adresse à donner
		Étant donné le service de diffusion installé, arrêté
		Et l'unité du serveur intranet installée
		Et les paramètres du service allumeront l'intranet sur « 127.0.0.1 », port 9443
		Quand la fenêtre de l'interface s'ouvre
		Et je choisis « Paramètres du service… » dans le menu « Fichier »
		Alors systemctl a reçu bientôt « restart machincast-webserver.service »
		Et la barre d'état annonce bientôt « Serveur intranet allumé : https://127.0.0.1:9443/ »
		Et le fichier de configuration allume l'intranet, sur le port 9443

	Scénario: Éteindre l'intranet arrête son unité
		Étant donné le service de diffusion installé, arrêté
		Et l'unité du serveur intranet installée
		Et le fichier de configuration de l'interface allume l'intranet
		Et les paramètres du service éteindront l'intranet
		Quand la fenêtre de l'interface s'ouvre
		Et je choisis « Paramètres du service… » dans le menu « Fichier »
		Alors systemctl a reçu bientôt « stop machincast-webserver.service »
		Et la barre d'état annonce bientôt « Serveur intranet éteint. »

	Plan du scénario: Un serveur intranet dont l'unité s'arrête aussitôt n'est pas annoncé allumé, et la raison est dite
		https://github.com/dascritch/machincast/issues/544 : systemctl réussit dès que Machin webserver est lancé.
		Étant donné le service de diffusion installé, arrêté
		Et l'unité du serveur intranet installée
		Et Machin webserver qui s'arrête aussitôt lancé par son unité, avec le code <code>
		Et le journal de l'unité du serveur intranet qui finit par « <ligne> »
		Et les paramètres du service allumeront l'intranet sur « 127.0.0.1 », port 9443
		Quand la fenêtre de l'interface s'ouvre
		Et je choisis « Paramètres du service… » dans le menu « Fichier »
		Alors systemctl a reçu bientôt « restart machincast-webserver.service »
		Et la barre d'état annonce bientôt « Serveur intranet non démarré : Machin webserver s'est arrêté, code de sortie <code>. <suite> »

		Exemples:
			| code | ligne                                            | suite                                                                                                                                                       |
			| 1    | ModuleNotFoundError: No module named 'hypercorn' | ModuleNotFoundError: No module named 'hypercorn'                                                                                                            |
			| 4    | l'intranet est éteint                            | Il est éteint, ou son plugin « API » n'est pas activé, dans le machincast.toml du répertoire de MachinCast, que lit le service. l'intranet est éteint       |

	Plan du scénario: L'alerte ne promet pas que le serveur intranet démarrera avec le poste quand son réglage l'en empêche
		https://github.com/dascritch/machincast/issues/999
		Étant donné le service de diffusion installé, arrêté
		Et l'unité du serveur intranet installée
		Et Machin webserver qui s'arrête aussitôt lancé par son unité, avec le code <code>
		Et le journal de l'unité du serveur intranet qui finit par « <ligne> »
		Et les paramètres du service allumeront l'intranet sur « 127.0.0.1 », port 9443
		Quand la fenêtre de l'interface s'ouvre
		Et je choisis « Paramètres du service… » dans le menu « Fichier »
		Alors une alerte de l'intranet finit bientôt par « <fin> »

		Exemples:
			| code | ligne                                          | fin                                                                                  |
			| 1    | certificat illisible                           | Le réglage est enregistré : le serveur intranet démarrera avec le poste.             |
			| 4    | l'intranet ne démarre pas sans le plugin « api » | que lit le service. l'intranet ne démarre pas sans le plugin « api »               |

	# Machin webserver ne charge ses plugins qu'à son démarrage : décoché, un plugin y restait ouvert jusqu'au suivant
	# (https://github.com/dascritch/machincast/issues/999).

	Plan du scénario: Cocher ou décocher un plugin de Machin webserver, l'intranet allumé, redémarre son unité
		Étant donné le service de diffusion installé, arrêté
		Et l'unité du serveur intranet installée
		Et le fichier de configuration de l'interface allume l'intranet, et active les plugins <avant>
		Et les paramètres du service activeront les plugins <après>
		Quand la fenêtre de l'interface s'ouvre
		Et je choisis « Paramètres du service… » dans le menu « Fichier »
		Alors systemctl a reçu bientôt « restart machincast-webserver.service »

		Exemples:
			| avant                  | après                  |
			| « api »                | aucun                  |
			| « api », « web_space » | « api »                |
			| aucun                  | « api », « web_space » |

	Plan du scénario: Son unité ne redémarre ni pour un plugin que Machin webserver ne charge pas, ni l'intranet éteint
		Étant donné le service de diffusion installé, arrêté
		Et l'unité du serveur intranet installée
		Et le fichier de configuration de l'interface <réglage> l'intranet, et active les plugins « api »
		Et les paramètres du service activeront les plugins <après>
		Quand la fenêtre de l'interface s'ouvre
		Et je choisis « Paramètres du service… » dans le menu « Fichier »
		Alors systemctl n'a reçu que des demandes d'état

		Exemples:
			| réglage | après             |
			| allume  | « api », « feed » |
			| éteint  | aucun             |

	Scénario: Un serveur intranet dont nginx s'arrête aussitôt n'est pas annoncé allumé, et la raison est dite
		https://github.com/dascritch/machincast/issues/1183 : Machin webserver tourne, mais rien ne répond au réseau.
		Étant donné le service de diffusion installé, arrêté
		Et l'unité du serveur intranet installée
		Et nginx qui s'arrête aussitôt lancé par son unité, avec le code 1
		Et le journal de l'unité de nginx qui finit par « bind() to 0.0.0.0:9443 failed (98: Address already in use) »
		Et les paramètres du service allumeront l'intranet sur « 127.0.0.1 », port 9443
		Quand la fenêtre de l'interface s'ouvre
		Et je choisis « Paramètres du service… » dans le menu « Fichier »
		Alors systemctl a reçu bientôt « restart machincast-webserver.service »
		Et la barre d'état annonce bientôt « Serveur intranet non démarré : nginx s'est arrêté, code de sortie 1. bind() to 0.0.0.0:9443 failed (98: Address already in use) »

	Scénario: Un nginx du poste qui ne sert pas l'intranet est nommé dans l'alerte
		https://github.com/dascritch/machincast/issues/1183
		Étant donné le service de diffusion installé, arrêté
		Et l'unité du serveur intranet installée
		Et nginx qui s'arrête aussitôt lancé par son unité, avec le code 3
		Et les paramètres du service allumeront l'intranet sur « 127.0.0.1 », port 9443
		Quand la fenêtre de l'interface s'ouvre
		Et je choisis « Paramètres du service… » dans le menu « Fichier »
		Alors la barre d'état annonce bientôt « Serveur intranet non démarré : nginx s'est arrêté, code de sortie 3. Le nginx du poste ne sert pas l'intranet : il doit être en marche, et le port libre. »

	# ─── Sans le service (https://github.com/dascritch/machincast/issues/544) ───

	Scénario: Sans le service installé, l'intranet allumé se lance dans un terminal, sur la configuration de l'interface
		Étant donné le service de diffusion non installé
		Et l'unité du serveur intranet non installée
		Et le terminal « konsole » du poste
		Et les paramètres du service allumeront l'intranet sur « 127.0.0.1 », port 9443
		Quand la fenêtre de l'interface s'ouvre
		Et je choisis « Paramètres du service… » dans le menu « Fichier »
		Alors la barre d'état annonce bientôt « Machin webserver lancé dans un terminal, en mode test sous votre compte : http://localhost:9443/ »
		Et le terminal a lancé bientôt Machin webserver sur la configuration de l'interface, gardé ouvert sur une erreur
		Et systemctl n'a pas reçu « restart machincast-webserver.service »

	Scénario: Sans terminal sur le poste, l'intranet allumé se lance à la main
		Étant donné le service de diffusion non installé
		Et l'unité du serveur intranet non installée
		Et aucun terminal sur le poste
		Et les paramètres du service allumeront l'intranet sur « 127.0.0.1 », port 9443
		Quand la fenêtre de l'interface s'ouvre
		Et je choisis « Paramètres du service… » dans le menu « Fichier »
		Alors la barre d'état annonce bientôt « Aucun terminal trouvé (konsole, x-terminal-emulator) : lancez Machin webserver à la main. »

	Scénario: Sans le service installé, éteindre l'intranet arrête le Machin webserver lancé, comme Ctrl-C
		Étant donné le service de diffusion non installé
		Et l'unité du serveur intranet non installée
		Et le fichier de configuration de l'interface allume l'intranet
		Et un Machin webserver lancé sans le service
		Et les paramètres du service éteindront l'intranet
		Quand la fenêtre de l'interface s'ouvre
		Et je choisis « Paramètres du service… » dans le menu « Fichier »
		Alors la barre d'état annonce bientôt « Serveur intranet éteint. »
		Et le Machin webserver lancé sans le service a reçu SIGTERM, et ne tourne plus

	Scénario: Sans le service installé, un nouveau réglage arrête le Machin webserver lancé, puis le relance
		Étant donné le service de diffusion non installé
		Et l'unité du serveur intranet non installée
		Et le terminal « konsole » du poste
		Et le fichier de configuration de l'interface allume l'intranet
		Et un Machin webserver lancé sans le service
		Et les paramètres du service allumeront l'intranet sur « 127.0.0.1 », port 9444
		Quand la fenêtre de l'interface s'ouvre
		Et je choisis « Paramètres du service… » dans le menu « Fichier »
		Alors la barre d'état annonce bientôt « Machin webserver lancé dans un terminal, en mode test sous votre compte : http://localhost:9444/ »
		Et le Machin webserver lancé sans le service a reçu SIGTERM, et ne tourne plus
		Et le terminal a lancé bientôt Machin webserver sur la configuration de l'interface, gardé ouvert sur une erreur

	Scénario: Un PID resté d'un Machin webserver arrêté brutalement ne fait rien arrêter
		Étant donné le service de diffusion non installé
		Et l'unité du serveur intranet non installée
		Et le fichier de configuration de l'interface allume l'intranet
		Et un PID resté d'un Machin webserver arrêté brutalement
		Et les paramètres du service éteindront l'intranet
		Quand la fenêtre de l'interface s'ouvre
		Et je choisis « Paramètres du service… » dans le menu « Fichier »
		Alors la barre d'état annonce bientôt « Serveur intranet éteint. »

	Plan du scénario: Un PID resté, repris par un autre programme, ne le fait jamais arrêter
		https://github.com/dascritch/machincast/issues/550 : seul compte un processus lancé comme Machin webserver, élément
		par élément de ses arguments, et démarré avant l'écriture du fichier de son PID.
		Étant donné le service de diffusion non installé
		Et l'unité du serveur intranet non installée
		Et le fichier de configuration de l'interface allume l'intranet
		Et <programme>, dont le PID est resté dans le répertoire d'état de l'intranet
		Et les paramètres du service éteindront l'intranet
		Quand la fenêtre de l'interface s'ouvre
		Et je choisis « Paramètres du service… » dans le menu « Fichier »
		Alors la barre d'état annonce bientôt « Serveur intranet éteint. »
		Et ce programme tourne toujours

		Exemples:
			| programme                                                                        |
			| un éditeur ouvert sur « src/machincast/webserver/app.py »                          |
			| un Machin webserver démarré une heure après l'écriture du fichier de son PID      |

	Scénario: Un redémarrage refusé de l'intranet le dit, avec la réponse de systemctl, et une alerte
		https://github.com/dascritch/machincast/issues/558 : la barre d'état seule laisserait passer l'échec.
		Étant donné le service de diffusion installé, arrêté
		Et l'unité du serveur intranet installée
		Et systemctl refuse en disant « Access denied »
		Et les paramètres du service allumeront l'intranet sur « 127.0.0.1 », port 9443
		Quand la fenêtre de l'interface s'ouvre
		Et je choisis « Paramètres du service… » dans le menu « Fichier »
		Alors la barre d'état annonce bientôt « Serveur intranet inchangé : systemctl a dit « Access denied ». »
		Et une alerte de l'intranet dit bientôt « Serveur intranet inchangé : systemctl a dit « Access denied ». » et « Le réglage est enregistré : le serveur intranet démarrera avec le poste. »

	# ─── L'authentification (https://github.com/dascritch/machincast/issues/558) ───

	Scénario: systemctl est lancé dans une session à lui, sans terminal : le mot de passe se demande au bureau
		Étant donné le service de diffusion installé, arrêté
		Et l'unité du serveur intranet installée
		Et les paramètres du service allumeront l'intranet sur « 127.0.0.1 », port 9443
		Quand la fenêtre de l'interface s'ouvre
		Et je choisis « Paramètres du service… » dans le menu « Fichier »
		Alors systemctl a reçu bientôt « restart machincast-webserver.service »
		Et chaque systemctl a été lancé dans une session à lui, sans terminal

	Plan du scénario: Sans agent pour le mot de passe, il se demande dans une fenêtre de terminal, puis l'intranet est suivi
		Le message de systemctl dépend de sa version : celui de systemd 255, et celui des versions récentes, quand
		aucun agent polkit n'est là (https://github.com/dascritch/machincast/issues/558).
		Étant donné le service de diffusion installé, arrêté
		Et l'unité du serveur intranet installée
		Et le terminal « konsole » du poste
		Et systemctl refuse en disant « Failed to restart machincast-webserver.service: <réponse> »
		Et les paramètres du service allumeront l'intranet sur « 127.0.0.1 », port 9443
		Quand la fenêtre de l'interface s'ouvre
		Et je choisis « Paramètres du service… » dans le menu « Fichier »
		Alors la barre d'état annonce bientôt « Pas de fenêtre de mot de passe dans cette session : le mot de passe se demande dans une fenêtre de terminal. »
		Et le terminal a lancé bientôt « systemctl restart machincast-webserver.service »
		Quand le mot de passe est donné dans la fenêtre de terminal
		Alors la barre d'état annonce bientôt « Serveur intranet allumé : https://127.0.0.1:9443/ »
		Et aucune alerte de l'intranet

		Exemples:
			| réponse                                                                                                                                                       |
			| Interactive authentication required.                                                                                                                          |
			| Access denied as the requested operation requires interactive authentication. However, interactive authentication has not been enabled by the calling program. |

	Scénario: Sans réponse dans la fenêtre de terminal, une alerte le dit
		Étant donné le service de diffusion installé, arrêté
		Et l'unité du serveur intranet installée
		Et le terminal « konsole » du poste
		Et systemctl refuse en disant « Failed to restart machincast-webserver.service: Interactive authentication required. »
		Et les paramètres du service allumeront l'intranet sur « 127.0.0.1 », port 9443
		Quand la fenêtre de l'interface s'ouvre
		Et je choisis « Paramètres du service… » dans le menu « Fichier »
		Alors une alerte de l'intranet dit bientôt « Serveur intranet inchangé : aucune authentification dans la fenêtre de terminal. » et « Le réglage est enregistré : le serveur intranet démarrera avec le poste. »

	Scénario: Sans agent ni terminal, une alerte donne la commande à lancer
		Étant donné le service de diffusion installé, arrêté
		Et l'unité du serveur intranet installée
		Et aucun terminal sur le poste
		Et systemctl refuse en disant « Failed to restart machincast-webserver.service: Interactive authentication required. »
		Et les paramètres du service allumeront l'intranet sur « 127.0.0.1 », port 9443
		Quand la fenêtre de l'interface s'ouvre
		Et je choisis « Paramètres du service… » dans le menu « Fichier »
		Alors une alerte de l'intranet dit bientôt « Serveur intranet inchangé : impossible de demander le mot de passe dans cette session ; lancez « sudo systemctl restart machincast-webserver.service ». » et « Le réglage est enregistré : le serveur intranet démarrera avec le poste. »

	Scénario: Sans agent pour le mot de passe, démarrer la diffusion le demande aussi dans une fenêtre de terminal
		Étant donné le service de diffusion installé, arrêté
		Et le terminal « konsole » du poste
		Et systemctl refuse en disant « Failed to start machincast.service: Interactive authentication required. »
		Quand la fenêtre de l'interface s'ouvre
		Et je choisis « Démarrer la diffusion » dans le menu « Diffusion »
		Alors la barre d'état annonce bientôt « Pas de fenêtre de mot de passe dans cette session : le mot de passe se demande dans une fenêtre de terminal. »
		Et le terminal a lancé bientôt « systemctl start machincast.service »
		Quand le mot de passe est donné dans la fenêtre de terminal
		Alors la barre d'état annonce bientôt « Diffusion démarrée. »

	Scénario: « Régénérer les prochains titres » demande à Machin player de refaire le tirage des prochains sonores
		https://github.com/dascritch/machincast/issues/858 : l'entrée n'arrête rien et ne change pas la grille ; elle refait
		le tirage du prochain sonore et des sonores à venir, par une demande de la socket d'état.

		Étant donné le service de diffusion installé, en marche
		Et la socket d'état de Machin player ouverte pour l'interface
		Quand la fenêtre de l'interface s'ouvre
		Et je choisis « Régénérer les prochains titres » dans le menu « Diffusion »
		Alors Machin player a reçu la demande de régénérer les prochains titres
		Et la barre d'état annonce bientôt « Prochains titres régénérés. »
