# language: fr
Fonctionnalité: Interrompre l'antenne depuis l'interface
	En tant que responsable d'antenne,
	je veux que le menu « Diffusion » propose de sauter au sonore suivant, de sauter après la séquence en cours, ou de
	couper l'événement par le fil musical, afin de corriger l'antenne sans terminal.

	https://github.com/dascritch/machincast/issues/104 et https://github.com/dascritch/machincast/issues/228,
	spec § 8.11. Les entrées suivent l'état que Machin player
	publie sur sa socket d'état : chacune n'est active que si son élément est à l'antenne, et son infobulle le nomme.
	Elle envoie la demande sur la socket, aussitôt, sans question ; la barre d'état l'annonce.

	Contexte:
		Étant donné l'horloge de l'interface au « 2026-10-21 09:00:00 »
		Et la socket d'état de Machin player ouverte pour l'interface
		Et la base justifie de montrer les événements, les séquences et les banques

	Scénario: Pendant un sonore d'une séquence, les trois interruptions sont proposées, avec ce qu'elles interrompent
		Étant donné Machin player diffuse « Café à minuit », de la séquence « Pub », dans « Matinale »
		Quand la fenêtre de l'interface s'ouvre
		Et l'interface a reçu l'état de Machin player
		Alors les interruptions du menu « Diffusion » sont :
			| entrée                                | état   | infobulle         |
			| Recommencer › ce sonore | active | « Café à minuit » |
			| Recommencer › cette séquence | active | « Pub » |
			| Recommencer › cet événement | active | « Matinale » |
			| Sauter › au sonore suivant | active | « Café à minuit » |
			| Sauter › après cette séquence | active | « Pub » |
			| Couper › cet événement par un fil musical | active | « Matinale » |

	Scénario: Hors d'une séquence, seule l'interruption de la séquence est inactive
		Étant donné Machin player diffuse « Café à minuit », dans « Matinale »
		Quand la fenêtre de l'interface s'ouvre
		Et l'interface a reçu l'état de Machin player
		Alors les interruptions du menu « Diffusion » sont :
			| entrée                                | état     | infobulle                   |
			| Recommencer › ce sonore | active | « Café à minuit » |
			| Recommencer › cette séquence | inactive | Aucune séquence à l'antenne |
			| Recommencer › cet événement | active | « Matinale » |
			| Sauter › au sonore suivant | active | « Café à minuit » |
			| Sauter › après cette séquence | inactive | Aucune séquence à l'antenne |
			| Couper › cet événement par un fil musical | active | « Matinale » |

	Scénario: Dans le fil musical, couper l'événement par le fil musical est inactif
		Étant donné Machin player diffuse « Café à minuit », de la séquence « Pub », dans le fil musical « Continue »
		Quand la fenêtre de l'interface s'ouvre
		Et l'interface a reçu l'état de Machin player
		Alors les interruptions du menu « Diffusion » sont :
			| entrée                                | état     | infobulle                           |
			| Recommencer › ce sonore | active | « Café à minuit » |
			| Recommencer › cette séquence | active | « Pub » |
			| Recommencer › cet événement | active | « Continue » |
			| Sauter › au sonore suivant | active | « Café à minuit » |
			| Sauter › après cette séquence | active | « Pub » |
			| Couper › cet événement par un fil musical | inactive | Le fil musical est déjà à l'antenne |

	Scénario: Dans le fil musical joué au nom d'une émission, couper l'événement par le fil musical coupe l'émission
		https://github.com/dascritch/machincast/issues/399 : l'émission prête son nom au fil musical ; la couper met fin
		au prêt.

		Étant donné Machin player diffuse « Café à minuit », dans le fil musical « Continue », au nom de « Matinale »
		Quand la fenêtre de l'interface s'ouvre
		Et l'interface a reçu l'état de Machin player
		Alors les interruptions du menu « Diffusion » sont :
			| entrée                                | état     | infobulle                   |
			| Recommencer › ce sonore | active | « Café à minuit » |
			| Recommencer › cette séquence | inactive | Aucune séquence à l'antenne |
			| Recommencer › cet événement | active | « Matinale » |
			| Sauter › au sonore suivant | active | « Café à minuit » |
			| Sauter › après cette séquence | inactive | Aucune séquence à l'antenne |
			| Couper › cet événement par un fil musical | active | « Matinale » |

	Plan du scénario: Sans rien à l'antenne, aucune interruption n'est proposée
		Étant donné Machin player <situation>
		Quand la fenêtre de l'interface s'ouvre
		Et l'interface a reçu l'état de Machin player
		Alors les interruptions du menu « Diffusion » sont :
			| entrée                                | état     | infobulle        |
			| Recommencer › ce sonore | inactive | Rien à l'antenne |
			| Recommencer › cette séquence | inactive | Rien à l'antenne |
			| Recommencer › cet événement | inactive | Rien à l'antenne |
			| Sauter › au sonore suivant | inactive | Rien à l'antenne |
			| Sauter › après cette séquence | inactive | Rien à l'antenne |
			| Couper › cet événement par un fil musical | inactive | Rien à l'antenne |

		Exemples:
			| situation      |
			| laisse un blanc |
			| s'est arrêté   |

	Plan du scénario: Chaque interruption est envoyée à Machin player, et annoncée
		Étant donné Machin player diffuse « Café à minuit », de la séquence « Pub », dans « Matinale »
		Quand la fenêtre de l'interface s'ouvre
		Et l'interface a reçu l'état de Machin player
		Et je choisis « <entrée> » dans le menu « Diffusion »
		Alors Machin player a reçu la demande d'interrompre « <élément> »
		Et la barre d'état a annoncé « <annonce> »
		Et aucune question n'a été posée

		Exemples:
			| entrée                                | élément   | annonce                                             |
			| Recommencer › ce sonore | restart_sound | Retour au début du sonore demandé. |
			| Recommencer › cette séquence | restart_sequence | Retour au début de la séquence demandé. |
			| Recommencer › cet événement | restart_event | Retour au début de l'événement demandé. |
			| Sauter › au sonore suivant | sound | Saut au sonore suivant demandé. |
			| Sauter › après cette séquence | sequence | Saut après la séquence demandé. |
			| Couper › cet événement par un fil musical | event | Coupure de l'événement par le fil musical demandée. |

	Scénario: Sur un stream, revenir au début du sonore est inactif ; recommencer l'événement reste possible
		Étant donné Machin player diffuse le stream « Radio amie », dans « Matinale »
		Quand la fenêtre de l'interface s'ouvre
		Et l'interface a reçu l'état de Machin player
		Alors les interruptions du menu « Diffusion » sont :
			| entrée                                | état     | infobulle                  |
			| Recommencer › ce sonore | inactive | Un stream n'a pas de début |
			| Recommencer › cette séquence | inactive | Aucune séquence à l'antenne |
			| Recommencer › cet événement | active | « Matinale » |
			| Sauter › au sonore suivant | active | « Radio amie » |
			| Sauter › après cette séquence | inactive | Aucune séquence à l'antenne |
			| Couper › cet événement par un fil musical | active | « Matinale » |

	Scénario: Une demande que Machin player ne peut pas recevoir n'est pas annoncée comme envoyée
		Étant donné Machin player diffuse « Café à minuit », dans « Matinale »
		Quand la fenêtre de l'interface s'ouvre
		Et l'interface a reçu l'état de Machin player
		Et Machin player ferme sa socket d'état, juste avant que je choisisse « Sauter › au sonore suivant »
		Alors la barre d'état a annoncé « Interruption impossible : Machin player ne répond pas sur sa socket d'état. »

	Scénario: Les entrées suivent l'antenne
		Étant donné Machin player diffuse « Café à minuit », dans « Matinale »
		Quand la fenêtre de l'interface s'ouvre
		Et l'interface a reçu l'état de Machin player
		Et Machin player passe à un blanc
		Et l'interface a reçu l'état de Machin player
		Alors aucune interruption n'est active

	# ─── Clic droit sur le prochain sonore (https://github.com/dascritch/machincast/issues/257) ───
	# Le cadre « Prochain sonore » de l'onglet Antenne propose, au clic droit, sa pré-écoute, d'y sauter aussitôt, et
	# d'avancer l'événement suivant que Machin player annonce. La demande d'avance nomme cet événement : Machin
	# lecture l'ignore si un autre est devenu le suivant entre-temps.

	Scénario: Le clic droit sur le prochain sonore propose d'y sauter, et d'avancer l'événement suivant
		Étant donné Machin player diffuse « Café à minuit », dans « Matinale », avant « Spot », et annonce l'événement suivant « Journal », du « 2026-10-21T12:00:00 » au « 2026-10-21T12:30:00 »
		Quand la fenêtre de l'interface s'ouvre
		Et l'onglet Antenne a reçu l'état de Machin player
		Alors le clic droit sur le prochain sonore propose :
			| entrée                                                    | état   | infobulle                                                              |
			| Pré-écoute…                                               | active |                                                                        |
			| Sauter à ce sonore                                        | active | « Spot », aussitôt : « Café à minuit » s'arrête                        |
			| Recommencer | active | |
			| Sauter | active | |
			| Insérer après ce sonore | active | |
			| Couper | active | |
			| Avancer « Journal », prévu le mercredi 21 octobre à 12:00 | active | Il commence aussitôt, au-dessus de la grille, jusqu'à sa fin, à 12:30 |
			| Copier l'emplacement | active | |
			| Ouvrir le dossier | active | |

	Scénario: Sans événement suivant annoncé, l'avance est inactive
		Étant donné Machin player diffuse « Café à minuit », dans « Matinale », avant « Spot »
		Quand la fenêtre de l'interface s'ouvre
		Et l'onglet Antenne a reçu l'état de Machin player
		Alors le clic droit sur le prochain sonore propose :
			| entrée                       | état     | infobulle                                 |
			| Pré-écoute…                  | active   |                                           |
			| Sauter à ce sonore           | active   | « Spot », aussitôt : « Café à minuit » s'arrête |
			| Recommencer | active | |
			| Sauter | active | |
			| Insérer après ce sonore | active | |
			| Couper | active | |
			| Avancer l'événement suivant  | inactive | Aucun événement suivant dans les sept jours |
			| Copier l'emplacement | active | |
			| Ouvrir le dossier | active | |

	Scénario: Pendant un blanc, l'événement suivant s'avance quand même, mais il n'y a rien à sauter
		Étant donné Machin player laisse un blanc, et annonce l'événement suivant « Journal », du « 2026-10-21T12:00:00 » au « 2026-10-21T12:30:00 »
		Quand la fenêtre de l'interface s'ouvre
		Et l'onglet Antenne a reçu l'état de Machin player
		Alors le clic droit sur le prochain sonore propose :
			| entrée                                                    | état     | infobulle                                                              |
			| Sauter à ce sonore                                        | inactive | Aucun prochain sonore                                                  |
			| Recommencer | active | |
			| Sauter | active | |
			| Insérer après ce sonore | active | |
			| Couper | active | |
			| Avancer « Journal », prévu le mercredi 21 octobre à 12:00 | active   | Il commence aussitôt, au-dessus de la grille, jusqu'à sa fin, à 12:30 |

	Scénario: Machin player à l'arrêt, rien ne se demande depuis le prochain sonore
		Étant donné Machin player s'est arrêté
		Quand la fenêtre de l'interface s'ouvre
		Et l'onglet Antenne a reçu l'état de Machin player
		Alors le clic droit sur le prochain sonore propose :
			| entrée                      | état     | infobulle                     |
			| Sauter à ce sonore          | inactive | Machin player ne diffuse pas |
			| Recommencer | active | |
			| Sauter | active | |
			| Insérer après ce sonore | active | |
			| Couper | active | |
			| Avancer l'événement suivant | inactive | Machin player ne diffuse pas |

	Plan du scénario: Chaque entrée du clic droit sur le prochain sonore est envoyée à Machin player, et annoncée
		Étant donné Machin player diffuse « Café à minuit », dans « Matinale », avant « Spot », et annonce l'événement suivant « Journal », du « 2026-10-21T12:00:00 » au « 2026-10-21T12:30:00 »
		Quand la fenêtre de l'interface s'ouvre
		Et l'onglet Antenne a reçu l'état de Machin player
		Et je choisis « <entrée> » au clic droit sur le prochain sonore
		Alors Machin player a reçu la demande <demande>
		Et la barre d'état a annoncé « <annonce> »
		Et aucune question n'a été posée

		Exemples:
			| entrée                                                    | demande                                | annonce                                       |
			| Sauter à ce sonore                                        | d'interrompre « sound »                | Saut au sonore suivant demandé.               |
			| Avancer « Journal », prévu le mercredi 21 octobre à 12:00 | d'avancer l'événement n°7              | Avance de l'événement « Journal » demandée.   |

	# ─── Coupures par le secours et par un feed (https://github.com/dascritch/machincast/issues/323) ───
	# « Couper › par un secours » est dans le menu « Diffusion » et au clic droit sur le prochain sonore : inactive sans
	# événement de secours ; avec plusieurs, un sous-menu les nomme. Au clic droit sur un feed, la coupure par son
	# stream. Le secours, ou le stream, tient l'antenne jusqu'à la fin prévue de l'événement coupé ; sous le fil
	# musical, jusqu'à l'événement suivant.

	Scénario: Avec un seul secours, l'entrée du menu « Diffusion » coupe par lui, et l'annonce
		Étant donné les événements :
			| name           | public_name | priority | starts_at | ends_at | days |
			| Coupure studio |             | fallback |           |         |      |
		Et Machin player diffuse « Café à minuit », dans « Matinale »
		Quand la fenêtre de l'interface s'ouvre
		Et l'interface a reçu l'état de Machin player
		Et j'ouvre le menu « Diffusion »
		Alors la coupure par le secours du menu « Diffusion » est active, sans sous-menu, avec l'infobulle « « Coupure studio », joue jusqu'à la fin prévue de l'événement coupé ; sous le fil musical, jusqu'à l'événement suivant »
		Quand je choisis « Couper › par un secours » dans le menu « Diffusion »
		Alors Machin player a reçu la demande de couper l'antenne par le secours « Coupure studio »
		Et la barre d'état a annoncé « Coupure par le secours « Coupure studio » demandée. »
		Et aucune question n'a été posée

	Scénario: Avec plusieurs secours, un sous-menu les nomme
		Étant donné les événements :
			| name           | public_name | priority | starts_at | ends_at | days |
			| Coupure studio |             | fallback |           |         |      |
			| Attente        |             | fallback |           |         |      |
		Et Machin player diffuse « Café à minuit », dans le fil musical « Continue »
		Quand la fenêtre de l'interface s'ouvre
		Et l'interface a reçu l'état de Machin player
		Et j'ouvre le menu « Diffusion »
		Alors la coupure par le secours du menu « Diffusion » a le sous-menu « « Attente » », « « Coupure studio » »
		Quand je choisis « « Coupure studio » » dans le sous-menu de la coupure par le secours
		Alors Machin player a reçu la demande de couper l'antenne par le secours « Coupure studio »

	Scénario: Sans rien à l'antenne, la coupure par le secours est inactive
		Étant donné les événements :
			| name           | public_name | priority | starts_at | ends_at | days |
			| Coupure studio |             | fallback |           |         |      |
		Et Machin player laisse un blanc
		Quand la fenêtre de l'interface s'ouvre
		Et l'interface a reçu l'état de Machin player
		Et j'ouvre le menu « Diffusion »
		Alors la coupure par le secours du menu « Diffusion » est inactive, avec l'infobulle « Rien à l'antenne »

	Scénario: Le clic droit sur le prochain sonore coupe aussi par le secours, ou par le fil musical
		Étant donné les événements :
			| name           | public_name | priority | starts_at | ends_at | days |
			| Coupure studio |             | fallback |           |         |      |
		Et Machin player diffuse « Café à minuit », dans « Matinale », avant « Spot »
		Quand la fenêtre de l'interface s'ouvre
		Et l'onglet Antenne a reçu l'état de Machin player
		Et je choisis « Couper › par un secours » au clic droit sur le prochain sonore
		Alors Machin player a reçu la demande de couper l'antenne par le secours « Coupure studio »
		Quand je choisis « Couper › cet événement par un fil musical » au clic droit sur le prochain sonore
		Alors Machin player a reçu aussi la demande d'interrompre « event »
		Et la barre d'état a annoncé « Coupure de l'événement par le fil musical demandée. »

	Plan du scénario: Le clic droit sur un feed propose sa pré-écoute, et de couper l'antenne par lui
		Étant donné les feeds « Studio mobile », « https://flux.exemple/mobile »
		Et les sonores :
			| artist | title  | type   | state  | duration | location                    |
			|        | Relais | stream | <etat> |          | https://flux.exemple/mobile |
		Et le stream « Relais » suit le feed « Studio mobile »
		Et Machin player <antenne>
		Quand la fenêtre de l'interface s'ouvre
		Et l'interface a reçu l'état de Machin player
		Et je choisis « Ouvrir l'onglet Feeds » dans le menu « Affichage »
		Alors le clic droit sur le feed « Studio mobile » propose :
			| entrée      | état   | infobulle   |
			| Pré-écoute… | active |             |
			| <coupure>   | <état> | <infobulle> |

		Exemples:
			| etat      | antenne                                                  | coupure                              | état     | infobulle                          |
			| active     | diffuse « Café à minuit », dans « Matinale »             | Couper l'événement par ce feed     | active   | Le stream du feed passe jusqu'à la fin prévue de l'événement coupé ; sous le fil musical, jusqu'à l'événement suivant. S'il tombe, le fil musical prend le relais |
			| active     | diffuse « Café à minuit », dans le fil musical « Continue » | Couper le fil musical par ce feed | active   | Le stream du feed passe jusqu'à la fin prévue de l'événement coupé ; sous le fil musical, jusqu'à l'événement suivant. S'il tombe, le fil musical prend le relais |
			| disabled | diffuse « Café à minuit », dans « Matinale »             | Couper l'événement par ce feed     | inactive | Aucun stream actif ne suit ce feed |
			| active     | laisse un blanc                                          | Couper l'événement par ce feed     | inactive | Rien à l'antenne                   |

	Scénario: Couper l'antenne par un feed est envoyé à Machin player, et annoncé
		Étant donné les feeds « Studio mobile », « https://flux.exemple/mobile »
		Et les sonores :
			| artist | title  | type   | state  | duration | location                    |
			|        | Relais | stream | active |          | https://flux.exemple/mobile |
		Et le stream « Relais » suit le feed « Studio mobile »
		Et Machin player diffuse « Café à minuit », dans « Matinale »
		Quand la fenêtre de l'interface s'ouvre
		Et l'interface a reçu l'état de Machin player
		Et je choisis « Ouvrir l'onglet Feeds » dans le menu « Affichage »
		Et je choisis « Couper l'événement par ce feed » au clic droit sur le feed « Studio mobile »
		Alors Machin player a reçu la demande de couper l'antenne par le feed « Studio mobile »
		Et la barre d'état a annoncé « Coupure par le feed « Studio mobile » demandée. »

	Scénario: Un plugin ajoute son entrée au sous-menu « Couper », qui fait relire la grille et l'annonce
		https://github.com/dascritch/machincast/issues/473 : le point « interface.cut_menu », demandé à chaque construction
		du sous-menu « Couper », du menu « Diffusion » comme du clic droit sur un sonore de l'onglet Antenne, avec
		modified_grid, qui fait relire la grille à Machin player, announce, qui l'écrit dans la barre d'état, et preview,
		qui ouvre la pré-écoute d'un sonore.

		Étant donné un plugin qui ajoute « vers un feed… » au sous-menu « Couper », qui fait relire la grille et annonce « Imprévu à l'antenne. »
		Et Machin player diffuse « Café à minuit », dans « Matinale », avant « Spot »
		Quand la fenêtre de l'interface s'ouvre
		Et l'interface a reçu l'état de Machin player
		Et je choisis « Couper › vers un feed… » dans le menu « Diffusion »
		Alors Machin player a reçu la demande de relire la grille
		Et la barre d'état a annoncé « Imprévu à l'antenne. »
		Et le plugin peut ouvrir la pré-écoute d'un sonore
		Quand la barre d'état est effacée
		Et je choisis « Couper › vers un feed… » au clic droit sur le prochain sonore
		Alors la barre d'état a annoncé « Imprévu à l'antenne. »

	Scénario: Des entrées du menu « Diffusion » détruites hors de l'interface se recréent à l'état suivant, et le journal dit d'où
		https://github.com/dascritch/machincast/issues/658 : sur un poste, Qt détruisait ces entrées sans que l'interface
		le demande, et chaque état de Machin player levait une erreur. Elles se recréent, sans erreur, et le journal
		consigne, une fois, la pile des appels de leur destruction, pour en trouver la cause.

		Étant donné Machin player diffuse « Café à minuit », de la séquence « Pub », dans « Matinale »
		Quand la fenêtre de l'interface s'ouvre
		Et l'interface a reçu l'état de Machin player
		Et les entrées du menu « Diffusion » sont détruites, hors de l'interface
		Et Machin player s'arrête
		Et l'interface a reçu l'état de Machin player
		Alors les entrées du menu « Diffusion » sont recréées, dans leurs sous-menus
		Et le journal de l'interface a consigné leur destruction, avec la pile des appels

	Scénario: Des menus de la fenêtre détruits hors de l'interface sont laissés de côté, sans erreur, et le journal dit d'où
		https://github.com/dascritch/machincast/issues/658 : sur un poste, Qt détruisait aussi des menus entiers, ou une
		entrée de « Maintenance », et chaque état de Machin player, chaque ouverture de menu, levait une RuntimeError.

		Étant donné Machin player diffuse « Café à minuit », de la séquence « Pub », dans « Matinale »
		Quand la fenêtre de l'interface s'ouvre
		Et l'interface a reçu l'état de Machin player
		Et les menus « Diffusion » et « Plugins », et l'entrée de « Maintenance » qui donne la lecture des sonores, sont détruits, hors de l'interface
		Et Machin player s'arrête
		Et l'interface a reçu deux fois l'état de Machin player, sans menu « Diffusion »
		Et les menus « Plugins » et « Maintenance » s'ouvrent deux fois
		Alors le journal de l'interface a consigné, une fois chacun, la destruction de « Broadcast », « Plugins » et « Maintenance > Donner les droits de lecture des fichiers sonores au service de diffusion… »

	# ─── Insérer depuis la recherche (https://github.com/dascritch/machincast/issues/675) ───

	Plan du scénario: Un résultat de la recherche s'insère après le sonore en cours, comme depuis le menu « Diffusion »
		Étant donné les sonores :
			| artist | title  | type | state  | duration | location            |
			|        | Jingle | file | active | 5        | /srv/jingles/a.flac |
		Et la banque « Jingles », séquentielle, sans nom public, avec « Jingle »
		Et la séquence « Jingle pub », sans nom public, avec 1 fois le sonore « Jingle »
		Et Machin player diffuse « Café à minuit », dans « Matinale »
		Quand la fenêtre de l'interface s'ouvre
		Et l'interface a reçu l'état de Machin player
		Et je cherche « jingle »
		Et je choisis « Insérer après le sonore en cours » au clic droit sur le résultat « <résultat> »
		Alors Machin player a reçu la demande d'insérer <demande>
		Et la barre d'état a annoncé « <annonce> »

		Exemples:
			| résultat   | demande                  | annonce                                                                       |
			| Jingle pub | la séquence « Jingle pub » | Insertion de la séquence « Jingle pub » après ce sonore demandée.            |
			| Jingles    | la banque « Jingles »    | Insertion d'un sonore de la banque « Jingles » après ce sonore demandée.      |
			| Jingle     | le sonore « Jingle »     | Insertion du sonore « Jingle » après ce sonore demandée.                      |

	Scénario: Sans sonore à l'antenne, insérer depuis la recherche est inactif ; un événement ne s'insère pas
		Étant donné les sonores :
			| artist | title  | type | state  | duration | location            |
			|        | Jingle | file | active | 5        | /srv/jingles/a.flac |
		Et les événements :
			| name           | public_name | priority | starts_at | ends_at | days |
			| Jingle du soir |             | fallback |           |         |      |
		Et Machin player s'est arrêté
		Quand la fenêtre de l'interface s'ouvre
		Et l'interface a reçu l'état de Machin player
		Et je cherche « jingle »
		Alors le clic droit sur le résultat « Jingle » propose « Insérer après le sonore en cours », inactive, avec l'infobulle « Rien à l'antenne »
		Et le clic droit sur le résultat « Jingle du soir » ne propose pas d'insérer
