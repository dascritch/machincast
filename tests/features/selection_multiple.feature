# language: fr
Fonctionnalité: Sélection multiple dans les listes des sonores et des banques
	En tant que programmateur musical,
	je veux sélectionner plusieurs sonores ou plusieurs banques à la fois,
	afin de changer en une fois leur état, leurs banques, leur masquage ou de demander leur audit complet.

	https://github.com/dascritch/machincast/issues/114, spec § 8.2. Ctrl et Maj sélectionnent plusieurs lignes des listes
	Sonores et Banques ; le clic droit propose les actions sur la sélection. Chaque action demande confirmation, écrit
	en base, relit la liste et l'annonce dans la barre d'état. Un sonore en aperçu garde son état. Un audit complet
	demandé est fait par la prochaine indexation, même rapide (audit_requested.feature).

	Contexte:
		Étant donné le poste à l'heure de Paris
		Et l'horloge de l'interface au « 2026-10-21 09:00:00 »
		Et les sonores :
			| artist      | title         | type   | state    | duration | location                    |
			| Les Gaufres | Café à minuit | file   | active   | 214      | /srv/musique/cafe.flac      |
			| Les Gaufres | Gaufre royale | file   | disabled | 180      | /srv/musique/royale.flac    |
			| Les Gaufres | Nouveauté     | file   | preview  |          | /srv/musique/nouveaute.flac |
			|             | Jingle        | file   | active   | 5        | /srv/habillage/jingle.flac  |
			|             | Direct        | stream | active   |          | https://flux.exemple/direct |
		Et la banque « Titres », aléatoire, sans nom public, avec « Café à minuit », « Gaufre royale »
		Et la banque « Habillage », séquentielle, sans nom public, avec « Jingle »
		Et la banque « Nuit », aléatoire, sans nom public, avec « Gaufre royale »
		Et les événements :
			| name        | public_name | priority               | starts_at | ends_at | days |
			| Fil de jour |             | background_programming |           |         |      |

	# ─── Sonores ───────────────────────────────────────────────

	Scénario: Plusieurs sonores se sélectionnent, et le clic droit propose les actions sur la sélection
		# La pré-écoute, en tête, ne vaut que pour la ligne cliquée (https://github.com/dascritch/machincast/issues/226).
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre l'onglet « Sonores »
		Et je sélectionne les lignes « Café à minuit », « Gaufre royale » de la liste
		Alors le clic droit sur la sélection propose « Pré-écoute… », « Activer maintenant », « Désactiver », « ➕ Ajouter à des banques… », « ➖ Retirer de banques… », « Demander un audit complet »

	Scénario: Désactiver plusieurs sonores, après confirmation
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre l'onglet « Sonores »
		Et je sélectionne les lignes « Café à minuit », « Jingle », « Nouveauté » de la liste
		Et je choisis « Désactiver » au clic droit sur la sélection
		Alors la dernière question, intitulée « Désactiver », a dit « Désactiver 3 sonores ? Un sonore en aperçu reste en aperçu. »
		Et les sonores « Café à minuit », « Jingle » sont à l'état « disabled » en base
		Et le sonore « Nouveauté » est à l'état « preview » en base
		Et la barre d'état annonce « 2 sonores désactivés. »
		Et la liste montre les titres « Café à minuit », « Gaufre royale », « Nouveauté », « Direct », « Jingle »
		Et la liste montre l'état « désactivé » pour « Café à minuit » et « Jingle »

	Scénario: Activer plusieurs sonores
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre l'onglet « Sonores »
		Et je sélectionne les lignes « Café à minuit », « Gaufre royale » de la liste
		Et je choisis « Activer maintenant » au clic droit sur la sélection
		Alors la dernière question, intitulée « Activer maintenant », a dit « Activer maintenant 2 sonores ? Un sonore en aperçu ou défectueux garde son état ; un sonore programmé commence aussitôt sa diffusion. »
		Et les sonores « Café à minuit », « Gaufre royale » sont à l'état « active » en base
		Et la barre d'état annonce « 1 sonore activé. »

	Plan du scénario: Activer maintenant laisse de côté un sonore défectueux, même au milieu d'une sélection, et le dit
		https://github.com/dascritch/machincast/issues/1018 : seul l'indexeur rend jouable un sonore qu'il a
		écarté, quand son fichier est redevenu sain.

		Étant donné le sonore « Jingle » écarté par l'indexeur, à l'état « <défaut> »
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre l'onglet « Sonores »
		Et je sélectionne les lignes « Jingle », « Gaufre royale » de la liste
		Et je choisis « Activer maintenant » au clic droit sur la sélection
		Alors le sonore « Jingle » est à l'état « <défaut> » en base
		Et le sonore « Gaufre royale » est à l'état « active » en base
		Et la barre d'état annonce « 1 sonore activé. 1 sonore défectueux laissé de côté : seule une vérification complète réussie de son fichier le rend actif. »

		Exemples:
			| défaut      |
			| corrupt     |
			| unsupported |
			| missing     |

	Scénario: Un sonore défectueux programmé pour plus tard ne fait poser aucune question
		https://github.com/dascritch/machincast/issues/1018

		Étant donné le sonore « Jingle » écarté par l'indexeur, à l'état « corrupt »
		Et le sonore « Jingle » n'est diffusable qu'à partir du « 2026-11-02 08:00 »
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre l'onglet « Sonores »
		Et je sélectionne les lignes « Jingle », « Gaufre royale » de la liste
		Et je choisis « Activer maintenant » au clic droit sur la sélection
		Alors la question sur les dates de début n'a pas été posée
		Et la diffusion des sonores « Jingle » commence au « 2026-11-02 08:00 » en base

	Scénario: Un sonore défectueux se désactive toujours
		https://github.com/dascritch/machincast/issues/1018

		Étant donné le sonore « Jingle » écarté par l'indexeur, à l'état « corrupt »
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre l'onglet « Sonores »
		Et je sélectionne les lignes « Jingle », « Gaufre royale » de la liste
		Et je choisis « Désactiver » au clic droit sur la sélection
		Alors le sonore « Jingle » est à l'état « disabled » en base
		Et aucune vérification n'est demandée

	Scénario: Réactiver des fichiers désactivés ou expirés demande leur vérification, pas celle d'un stream ni d'un sonore actif
		https://github.com/dascritch/machincast/issues/1018

		Étant donné le sonore « Jingle » est expiré
		Et le sonore « Direct » est expiré
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre l'onglet « Sonores »
		Et je sélectionne les lignes « Café à minuit », « Gaufre royale », « Jingle », « Direct » de la liste
		Et je choisis « Activer maintenant » au clic droit sur la sélection
		Alors les sonores « Gaufre royale », « Jingle », « Direct » sont à l'état « active » en base
		Et la vérification des sonores « Gaufre royale », « Jingle » est demandée

	Scénario: Un fichier désactivé, laissé en attente de sa date de début, se vérifie aussi
		https://github.com/dascritch/machincast/issues/1018

		Étant donné le sonore « Gaufre royale » n'est diffusable qu'à partir du « 2026-11-02 08:00 »
		Et je réponds « Laisser en attente » à la question sur les dates de début
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre l'onglet « Sonores »
		Et je sélectionne les lignes « Café à minuit », « Gaufre royale » de la liste
		Et je choisis « Activer maintenant » au clic droit sur la sélection
		Alors le sonore « Gaufre royale » est à l'état « scheduled » en base
		Et la vérification du sonore « Gaufre royale » est demandée

	Plan du scénario: Réactivé, un fichier est relu aussitôt, même si son dernier audit le croyait sain
		https://github.com/dascritch/machincast/issues/1018 : la demande d'audit d'un fichier introuvable reste, pour son
		retour.

		Étant donné le fichier du sonore « Gaufre royale », déjà audité, est <fichier>
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre l'onglet « Sonores »
		Et je sélectionne les lignes « Gaufre royale » de la liste
		Et je choisis « Activer maintenant » au clic droit sur la sélection
		Et la vérification des sonores réactivés se termine
		Alors le sonore « Gaufre royale » est à l'état « <état> » en base
		Et la barre d'état annonce « Vérification terminée : <annonce>. »
		Et la liste montre l'état « <montre> » pour « Gaufre royale »

		Exemples:
			| fichier     | état    | montre                      | annonce                                  |
			| sain        | active  | actif                       | Les Gaufres – Gaufre royale, actif       |
			| endommagé   | corrupt | erroné                      | Les Gaufres – Gaufre royale, erroné      |
			| introuvable | missing | introuvable, audit demandé | Les Gaufres – Gaufre royale, introuvable |

	Scénario: La vérification d'un fichier réactivé est complète, et le laisse programmé jusqu'à sa date de début
		https://github.com/dascritch/machincast/issues/1018

		Étant donné le fichier du sonore « Gaufre royale », déjà audité, est sain
		Et le sonore « Gaufre royale » n'est diffusable qu'à partir du « 2026-11-02 08:00 »
		Et je réponds « Laisser en attente » à la question sur les dates de début
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre l'onglet « Sonores »
		Et je sélectionne les lignes « Café à minuit », « Gaufre royale » de la liste
		Et je choisis « Activer maintenant » au clic droit sur la sélection
		Et la vérification des sonores réactivés se termine
		Alors le sonore « Gaufre royale » est à l'état « scheduled » en base
		Et l'audit de « Gaufre royale » est fait, ses silences mesurés

	Scénario: Activer maintenant des sonores programmés commence aussitôt leur diffusion
		https://github.com/dascritch/machincast/issues/962 : un sonore en aperçu ne s'active pas, il n'y a donc rien à demander.

		Étant donné le sonore « Gaufre royale » est programmé au « 2026-11-02 08:00 »
		Et le sonore « Jingle » est programmé au « 2026-10-21 09:01 »
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre l'onglet « Sonores »
		Et je sélectionne les lignes « Gaufre royale », « Jingle », « Nouveauté » de la liste
		Et je choisis « Activer maintenant » au clic droit sur la sélection
		Alors la question sur les dates de début n'a pas été posée
		Et les sonores « Gaufre royale », « Jingle » sont à l'état « active » en base
		Et la diffusion des sonores « Gaufre royale », « Jingle » commence au « 2026-10-21 09:00 » en base
		Et le sonore « Nouveauté » est à l'état « preview » en base
		Et la barre d'état annonce « 2 sonores activés. »

	Plan du scénario: Des sonores programmés au milieu d'autres : une seule question, les activer dès maintenant ou à leur date
		https://github.com/dascritch/machincast/issues/962

		Étant donné le sonore « Jingle » est programmé au « 2026-11-02 08:00 »
		Et je réponds « <reponse> » à la question sur les dates de début
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre l'onglet « Sonores »
		Et je sélectionne les lignes « Gaufre royale », « Jingle » de la liste
		Et je choisis « Activer maintenant » au clic droit sur la sélection
		Alors la question sur les dates de début a été la seule posée
		Et le sonore « Gaufre royale » est à l'état « active » en base
		Et le sonore « Jingle » est à l'état « <etat> » en base
		Et la diffusion des sonores « Jingle » commence au « <debut> » en base
		Et la barre d'état annonce « <annonce> »

		Exemples:
			| reponse                | etat      | debut            | annonce            |
			| Activer dès maintenant | active    | 2026-10-21 09:00 | 2 sonores activés. |
			| Laisser en attente     | scheduled | 2026-11-02 08:00 | 1 sonore activé.   |

	Scénario: Annuler l'activation à la question sur les dates de début ne change rien
		Étant donné le sonore « Jingle » est programmé au « 2026-11-02 08:00 »
		Et je réponds « Annuler l'activation » à la question sur les dates de début
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre l'onglet « Sonores »
		Et je sélectionne les lignes « Gaufre royale », « Jingle » de la liste
		Et je choisis « Activer maintenant » au clic droit sur la sélection
		Alors la question sur les dates de début a été la seule posée
		Et le sonore « Gaufre royale » est à l'état « disabled » en base
		Et le sonore « Jingle » est à l'état « scheduled » en base
		Et la diffusion des sonores « Jingle » commence au « 2026-11-02 08:00 » en base
		Et la barre d'état n'a rien annoncé

	Scénario: Un sonore désactivé, laissé en attente de sa date de début, devient programmé
		Étant donné le sonore « Gaufre royale » n'est diffusable qu'à partir du « 2026-11-02 08:00 »
		Et je réponds « Laisser en attente » à la question sur les dates de début
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre l'onglet « Sonores »
		Et je sélectionne les lignes « Café à minuit », « Gaufre royale » de la liste
		Et je choisis « Activer maintenant » au clic droit sur la sélection
		Alors la question sur les dates de début a été la seule posée
		Et le sonore « Café à minuit » est à l'état « active » en base
		Et le sonore « Gaufre royale » est à l'état « scheduled » en base
		Et la diffusion des sonores « Gaufre royale » commence au « 2026-11-02 08:00 » en base

	Plan du scénario: Un sonore dont la date de début est venue la garde, et ne fait pas poser la question
		Étant donné le sonore « Gaufre royale » n'est diffusable qu'à partir du « <debut> »
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre l'onglet « Sonores »
		Et je sélectionne les lignes « Café à minuit », « Gaufre royale » de la liste
		Et je choisis « Activer maintenant » au clic droit sur la sélection
		Alors la question sur les dates de début n'a pas été posée
		Et le sonore « Gaufre royale » est à l'état « active » en base
		Et la diffusion des sonores « Gaufre royale » commence au « <debut> » en base

		Exemples:
			| debut            |
			| 2026-10-01 00:00 |
			| 2026-10-21 09:00 |

	Plan du scénario: Une confirmation refusée ne change rien
		Étant donné les confirmations d'action refusées
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre l'onglet « Sonores »
		Et je sélectionne les lignes « Café à minuit », « Gaufre royale » de la liste
		Et je choisis « <action> » au clic droit sur la sélection
		Alors le sonore « Café à minuit » est à l'état « active » en base
		Et le sonore « Gaufre royale » est à l'état « disabled » en base
		Et la barre d'état n'a rien annoncé

		Exemples:
			| action             |
			| Activer maintenant |
			| Désactiver         |

	# ─── Annuler une activation (https://github.com/dascritch/machincast/issues/962) ───

	Plan du scénario: Un sonore activé avec d'autres : annuler toute l'activation, ou seulement la sienne
		« Café à minuit », déjà actif, ne fait pas partie de l'activation.

		Étant donné le sonore « Jingle » est programmé au « 2026-11-02 08:00 »
		Et je réponds « <reponse> » à la question sur l'annulation
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre l'onglet « Sonores »
		Et je sélectionne les lignes « Café à minuit », « Gaufre royale », « Jingle » de la liste
		Et je choisis « Activer maintenant » au clic droit sur la sélection
		Et je choisis « Annuler l'activation » au clic droit sur la ligne « Jingle »
		Alors la question sur l'annulation a nommé « Jingle », 2 sonores et le « 21/10/2026 à 09:00 »
		Et le sonore « Gaufre royale » est à l'état « <royale> » en base
		Et le sonore « Jingle » est à l'état « <jingle> » en base
		Et la diffusion des sonores « Jingle » commence au « <debut> » en base
		Et le sonore « Café à minuit » est à l'état « active » en base
		Et la barre d'état annonce « <annonce> »

		Exemples:
			| reponse                    | royale   | jingle    | debut            | annonce                 |
			| Annuler toute l'activation | disabled | scheduled | 2026-11-02 08:00 | 2 activations annulées. |
			| Seulement ce sonore        | active   | scheduled | 2026-11-02 08:00 | 1 activation annulée.   |
			| Garder l'activation        | active   | active    | 2026-10-21 09:00 | 2 sonores activés.      |

	Plan du scénario: Un sonore laissé en attente fait partie de l'activation qui s'annule
		« Gaufre royale », désactivé, devient programmé ; « Jingle », déjà programmé, ne change pas, et n'en fait pas partie.

		Étant donné le sonore « Gaufre royale » n'est diffusable qu'à partir du « 2026-11-02 08:00 »
		Et le sonore « Jingle » est programmé au « 2026-11-02 08:00 »
		Et le sonore « Café à minuit » est expiré
		Et je réponds « Laisser en attente » à la question sur les dates de début
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre l'onglet « Sonores »
		Et je sélectionne les lignes « Café à minuit », « Gaufre royale », « Jingle » de la liste
		Et je choisis « Activer maintenant » au clic droit sur la sélection
		Alors le sonore « Gaufre royale » est à l'état « scheduled » en base
		Et le clic droit sur la ligne « Jingle » ne propose pas « Annuler l'activation »
		Quand je choisis « Annuler l'activation » au clic droit sur la ligne « <ligne> »
		Alors la question sur l'annulation a nommé « <ligne> », 2 sonores et le « 21/10/2026 à 09:00 »
		Et le sonore « Café à minuit » est à l'état « expired » en base
		Et le sonore « Gaufre royale » est à l'état « disabled » en base
		Et la diffusion des sonores « Gaufre royale », « Jingle » commence au « 2026-11-02 08:00 » en base
		Et le sonore « Jingle » est à l'état « scheduled » en base
		Et la barre d'état annonce « 2 activations annulées. »

		Exemples:
			| ligne         |
			| Café à minuit |
			| Gaufre royale |

	Scénario: Un sonore activé seul retrouve son état et sa date de début, après confirmation
		Étant donné le sonore « Jingle » est programmé au « 2026-11-02 08:00 »
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre l'onglet « Sonores »
		Et je choisis « Activer maintenant » au clic droit sur la ligne « Jingle »
		Et je choisis « Annuler l'activation » au clic droit sur la ligne « Jingle »
		Alors la question sur l'annulation a nommé « Jingle », 1 sonore et le « 21/10/2026 à 09:00 »
		Et le sonore « Jingle » est à l'état « scheduled » en base
		Et la diffusion des sonores « Jingle » commence au « 2026-11-02 08:00 » en base
		Et la barre d'état annonce « 1 activation annulée. »
		Et le clic droit sur la ligne « Jingle » ne propose pas « Annuler l'activation »
		Et le sonore « Jingle » ne garde rien de cette activation en base

	Scénario: Un sonore qui expire pendant la question sur l'annulation garde son nouvel état
		Étant donné le sonore « Jingle » est programmé au « 2026-11-02 08:00 »
		Et le sonore « Gaufre royale » expire pendant la question sur l'annulation
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre l'onglet « Sonores »
		Et je sélectionne les lignes « Gaufre royale », « Jingle » de la liste
		Et je choisis « Activer maintenant » au clic droit sur la sélection
		Et je choisis « Annuler l'activation » au clic droit sur la ligne « Jingle »
		Alors la question sur l'annulation a nommé « Jingle », 2 sonores et le « 21/10/2026 à 09:00 »
		Et le sonore « Gaufre royale » est à l'état « expired » en base
		Et le sonore « Jingle » est à l'état « scheduled » en base
		Et la barre d'état annonce « 1 activation annulée. »

	Scénario: Une annulation refusée garde l'activation
		Étant donné le sonore « Jingle » est programmé au « 2026-11-02 08:00 »
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre l'onglet « Sonores »
		Et je choisis « Activer maintenant » au clic droit sur la ligne « Jingle »
		Étant donné je réponds « Garder l'activation » à la question sur l'annulation
		Quand je choisis « Annuler l'activation » au clic droit sur la ligne « Jingle »
		Alors le sonore « Jingle » est à l'état « active » en base
		Et le clic droit sur la ligne « Jingle » propose « Annuler l'activation »

	Scénario: Deux activations ne s'annulent pas l'une avec l'autre
		Étant donné le sonore « Jingle » est programmé au « 2026-11-02 08:00 »
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre l'onglet « Sonores »
		Et je choisis « Activer maintenant » au clic droit sur la ligne « Gaufre royale »
		Et l'horloge de l'interface avance de 5 minutes
		Et je choisis « Activer maintenant » au clic droit sur la ligne « Jingle »
		Et je choisis « Annuler l'activation » au clic droit sur la ligne « Gaufre royale »
		Alors la question sur l'annulation a nommé « Gaufre royale », 1 sonore et le « 21/10/2026 à 09:00 »
		Et le sonore « Gaufre royale » est à l'état « disabled » en base
		Et les sonores « Gaufre royale » n'ont pas de date de début en base
		Et le sonore « Jingle » est à l'état « active » en base

	Scénario: Une activation ne s'annule que pour les sonores activés ainsi, et toujours actifs
		Étant donné le sonore « Jingle » est programmé au « 2026-11-02 08:00 »
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre l'onglet « Sonores »
		Alors le clic droit sur la ligne « Café à minuit » ne propose pas « Annuler l'activation »
		Quand je sélectionne les lignes « Gaufre royale », « Jingle » de la liste
		Et je choisis « Activer maintenant » au clic droit sur la sélection
		Alors le clic droit sur la ligne « Gaufre royale » propose « Annuler l'activation »
		Quand je choisis « Désactiver » au clic droit sur la ligne « Gaufre royale »
		Alors le clic droit sur la ligne « Gaufre royale » ne propose pas « Annuler l'activation »
		Quand je choisis « Annuler l'activation » au clic droit sur la ligne « Jingle »
		Alors la question sur l'annulation a nommé « Jingle », 1 sonore et le « 21/10/2026 à 09:00 »

	Scénario: Un sonore laissé en attente dans la fiche d'une banque retrouve aussi son état
		Étant donné le sonore « Gaufre royale » n'est diffusable qu'à partir du « 2026-11-02 08:00 »
		Et je réponds « Laisser en attente » à la question sur les dates de début
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre la fiche de la banque « Titres »
		Et je sélectionne les sonores « Les Gaufres – Café à minuit », « Les Gaufres – Gaufre royale » de la fiche
		Et je choisis « Activer maintenant » au clic droit sur les sonores choisis de la fiche
		Et j'enregistre la fiche
		Alors le sonore « Gaufre royale » est à l'état « scheduled » en base
		Quand j'ouvre l'onglet « Sonores »
		Et je choisis « Annuler l'activation » au clic droit sur la ligne « Gaufre royale »
		Alors le sonore « Gaufre royale » est à l'état « disabled » en base

	Scénario: Une activation enregistrée dans la fiche d'une banque s'annule depuis la liste des sonores
		Étant donné le sonore « Gaufre royale » n'est diffusable qu'à partir du « 2026-11-02 08:00 »
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre la fiche de la banque « Titres »
		Et je choisis « Activer maintenant » au clic droit sur le sonore « Les Gaufres – Gaufre royale » de la fiche
		Et j'enregistre la fiche
		Alors le sonore « Gaufre royale » est à l'état « active » en base
		Quand j'ouvre l'onglet « Sonores »
		Et je choisis « Annuler l'activation » au clic droit sur la ligne « Gaufre royale »
		Alors le sonore « Gaufre royale » est à l'état « disabled » en base
		Et la diffusion des sonores « Gaufre royale » commence au « 2026-11-02 08:00 » en base

	Plan du scénario: Changer l'état de nombreux sonores dans la fiche d'une banque montre la progression de l'enregistrement
		https://github.com/dascritch/machincast/issues/780
		Étant donné la banque « Tubes », séquentielle, sans nom public, avec « Café à minuit », « Gaufre royale », « Jingle »
		Et l'état des sonores s'écrit par 1 sonore à la fois, en 0,6 seconde
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre la fiche de la banque « Tubes »
		Et je sélectionne les sonores « Les Gaufres – Café à minuit », « Les Gaufres – Gaufre royale », « Jingle » de la fiche
		Et je choisis « <action> » au clic droit sur les sonores choisis de la fiche
		Et j'enregistre la fiche
		Alors la barre de progression a montré, au milieu de la fiche :
			| traitement                            | part  |
			| Enregistrement de l'état des sonores… | 66 %  |
			| Vérification de la fiche…             | 100 % |
			| Relecture de la fiche…                | 100 % |
		Et les sonores « Café à minuit », « Gaufre royale », « Jingle » sont à l'état « <état> » en base

		Exemples:
			| action             | état     |
			| Désactiver         | disabled |
			| Activer maintenant | active   |

	Scénario: Le clic droit hors de la sélection agit sur la seule ligne cliquée
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre l'onglet « Sonores »
		Et je sélectionne les lignes « Café à minuit », « Jingle » de la liste
		Et je choisis « Désactiver » au clic droit sur la ligne « Gaufre royale »
		Alors la dernière question, intitulée « Désactiver », a dit « Désactiver 1 sonore ? Un sonore en aperçu reste en aperçu. »
		Et les sonores « Café à minuit », « Jingle » sont à l'état « active » en base

	Scénario: Ajouter plusieurs sonores à des banques, à la fin de leur liste, sans doublon
		Étant donné les banques choisies « Titres », « Habillage »
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre l'onglet « Sonores »
		Et je sélectionne les lignes « Gaufre royale », « Jingle » de la liste
		Et je choisis « ➕ Ajouter à des banques… » au clic droit sur la sélection
		Alors la dernière question, intitulée « Ajouter à des banques », a dit « Ajouter 2 sonores aux banques « Titres », « Habillage » ? Un sonore déjà dans une banque n'y est pas ajouté une seconde fois. »
		Et son bouton était « ➕ Ajouter à des banques »
		Et les sonores de la banque « Titres » sont, dans l'ordre, « Café à minuit », « Gaufre royale », « Jingle »
		Et les sonores de la banque « Habillage » sont, dans l'ordre, « Jingle », « Gaufre royale »
		Et la barre d'état annonce « 2 sonores ajoutés à 2 banques. »

	Scénario: Ajouter des centaines de sonores à une banque ne coûte pas une requête par sonore
		https://github.com/dascritch/machincast/issues/780
		Étant donné les banques choisies « Titres »
		Et 300 sonores sans artiste ni titre, de /srv/grande/1.flac à /srv/grande/300.flac
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre l'onglet « Sonores »
		Et je sélectionne toutes les lignes de la liste
		Et je compte les écritures dans les listes de sonores des banques
		Et je choisis « ➕ Ajouter à des banques… » au clic droit sur la sélection
		Alors 1 requête a écrit dans les listes de sonores des banques

	Scénario: Retirer plusieurs sonores des banques choisies parmi les leurs
		Étant donné les banques choisies « Titres », « Nuit »
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre l'onglet « Sonores »
		Et je sélectionne les lignes « Café à minuit », « Gaufre royale » de la liste
		Et je choisis « ➖ Retirer de banques… » au clic droit sur la sélection
		Alors le choix des banques a proposé « Nuit », « Titres »
		Et la dernière question, intitulée « Retirer de banques », a dit « Retirer 2 sonores des banques « Titres », « Nuit » ? Un sonore dont le fichier est dans un répertoire d'une banque y reviendra à la prochaine indexation. »
		Et son bouton était « ➖ Retirer de banques »
		Et les sonores de la banque « Titres » sont, dans l'ordre, aucun
		Et les sonores de la banque « Nuit » sont, dans l'ordre, aucun
		Et les sonores de la banque « Habillage » sont, dans l'ordre, « Jingle »
		Et la barre d'état annonce « 2 sonores retirés de 2 banques. »

	Scénario: Abandonner le choix des banques ne change rien
		Étant donné les banques choisies aucune
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre l'onglet « Sonores »
		Et je sélectionne les lignes « Café à minuit » de la liste
		Et je choisis « ➕ Ajouter à des banques… » au clic droit sur la sélection
		Alors aucune question n'a été posée
		Et la barre d'état n'a rien annoncé

	Scénario: Demander l'audit complet de plusieurs sonores, jamais d'un stream
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre l'onglet « Sonores »
		Et je sélectionne les lignes « Café à minuit », « Gaufre royale », « Direct » de la liste
		Et je choisis « Demander un audit complet » au clic droit sur la sélection
		Alors la dernière question, intitulée « Demander un audit complet », a dit « Demander l'audit complet de 3 sonores ? La prochaine indexation, même rapide, les revérifiera en entier. »
		Et l'audit complet est demandé pour les sonores « Café à minuit », « Gaufre royale », et pas pour « Jingle »
		Et la liste montre l'état « actif, audit demandé » pour « Café à minuit »
		Et la barre d'état annonce « Audit complet demandé pour 2 sonores, à la prochaine indexation. »

	Scénario: Demander l'audit complet d'un seul sonore
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre l'onglet « Sonores »
		Et je choisis « Demander un audit complet » au clic droit sur la ligne « Jingle »
		Alors la dernière question, intitulée « Demander un audit complet », a dit « Demander l'audit complet de 1 sonore ? La prochaine indexation, même rapide, le revérifiera en entier. »
		Et la barre d'état annonce « Audit complet demandé pour 1 sonore, à la prochaine indexation. »

	Plan du scénario: Seules les banques qui changent comptent dans l'annonce, et une seule banque se dit au singulier
		Étant donné les banques choisies <banques>
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre l'onglet « Sonores »
		Et je choisis « <action> » au clic droit sur la ligne « Café à minuit »
		Alors la dernière question, intitulée « <titre> », a dit « <question> »
		Et la barre d'état annonce « <annonce> »

		Exemples:
			| banques                   | action                   | titre                 | question                                                                                                                                        | annonce                      |
			| « Titres », « Habillage » | ➕ Ajouter à des banques… | Ajouter à des banques | Ajouter 1 sonore aux banques « Titres », « Habillage » ? Un sonore déjà dans une banque n'y est pas ajouté une seconde fois.                    | 1 sonore ajouté à 1 banque.  |
			| « Nuit »                  | ➕ Ajouter à des banques… | Ajouter à des banques | Ajouter 1 sonore à la banque « Nuit » ? Un sonore déjà dans une banque n'y est pas ajouté une seconde fois.                                     | 1 sonore ajouté à 1 banque.  |
			| « Titres »                | ➖ Retirer de banques…    | Retirer de banques    | Retirer 1 sonore de la banque « Titres » ? Un sonore dont le fichier est dans un répertoire d'une banque y reviendra à la prochaine indexation. | 1 sonore retiré de 1 banque. |

	# ─── Banques ───────────────────────────────────────────────

	Scénario: Plusieurs banques se sélectionnent ; « Dupliquer » ne vaut que pour une seule
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre l'onglet « Banques »
		Et je sélectionne les lignes « Titres », « Nuit » de la liste
		Alors le clic droit sur la sélection propose « Demander l'audit complet de leurs sonores », « Masquer l'artiste et le titre », « Afficher l'artiste et le titre », « Artiste et titre hérités du sonore »
		Quand je sélectionne les lignes « Titres » de la liste
		Alors le clic droit sur la sélection propose « Dupliquer », « Demander l'audit complet de leurs sonores », « Masquer l'artiste et le titre », « Afficher l'artiste et le titre », « Artiste et titre hérités du sonore »

	Scénario: Demander l'audit complet des sonores de plusieurs banques
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre l'onglet « Banques »
		Et je sélectionne les lignes « Titres », « Nuit » de la liste
		Et je choisis « Demander l'audit complet de leurs sonores » au clic droit sur la sélection
		Alors la dernière question, intitulée « Demander l'audit complet de leurs sonores », a dit « Demander l'audit complet des sonores de 2 banques ? La prochaine indexation, même rapide, les revérifiera en entier. »
		Et l'audit complet est demandé pour les sonores « Café à minuit », « Gaufre royale », et pas pour « Jingle »
		Et la barre d'état annonce « Audit complet demandé pour 2 sonores, à la prochaine indexation. »

	Plan du scénario: Masquer, afficher, ou laisser au sonore l'artiste et le titre de plusieurs banques
		Étant donné le masquage « masqués » de la banque « Titres » et « affichés » de la banque « Nuit »
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre l'onglet « Banques »
		Et je sélectionne les lignes « Titres », « Nuit » de la liste
		Et je choisis « <action> » au clic droit sur la sélection
		Alors la dernière question, intitulée « <action> », a dit « <question> »
		Et le masquage des banques « Titres », « Nuit » est « <masquage> » en base, et celui de « Habillage » « hérité »
		Et la barre d'état annonce « <annonce> »

		Exemples:
			| action                              | question                                                              | masquage | annonce                                           |
			| Masquer l'artiste et le titre       | Masquer l'artiste et le titre des sonores de 2 banques ?              | masqués  | Artiste et titre masqués pour 2 banques.          |
			| Afficher l'artiste et le titre      | Afficher l'artiste et le titre des sonores de 2 banques ?             | affichés | Artiste et titre affichés pour 2 banques.         |
			| Artiste et titre hérités du sonore  | Laisser au sonore le masquage de l'artiste et du titre de 2 banques ? | hérité   | Artiste et titre hérités du sonore pour 2 banques. |

	Scénario: Une base injoignable empêche l'action, et la barre d'état le dit
		https://github.com/dascritch/machincast/issues/1159
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre l'onglet « Banques »
		Et je sélectionne les lignes « Titres », « Nuit » de la liste
		Et la base devient injoignable pour l'interface
		Et je choisis « Masquer l'artiste et le titre » au clic droit sur la sélection
		Alors la barre d'état annonce « Masquer l'artiste et le titre : impossible : the connection is closed »

	# ─── Fiche d'une banque ────────────────────────────────────

	Scénario: Dans la fiche d'une banque, l'état choisi pour plusieurs sonores s'écrit à l'enregistrement
		Étant donné la banque « Nouveautés », aléatoire, sans nom public, avec « Café à minuit », « Nouveauté », « Gaufre royale »
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre la fiche de la banque « Nouveautés »
		Alors les sonores de la fiche sont, avec leur état, « Les Gaufres – Café à minuit » actif, « Les Gaufres – Nouveauté » aperçu, « Les Gaufres – Gaufre royale » désactivé
		Quand je sélectionne les sonores « Les Gaufres – Café à minuit », « Les Gaufres – Nouveauté » de la fiche
		Et je choisis « Désactiver » au clic droit sur les sonores choisis de la fiche
		Alors les sonores de la fiche sont, avec leur état, « Les Gaufres – Café à minuit » désactivé, « Les Gaufres – Nouveauté » aperçu, « Les Gaufres – Gaufre royale » désactivé
		Et les boutons « Enregistrer » et « Annuler » de la fiche sont actifs
		Et le sonore « Café à minuit » est à l'état « active » en base
		Quand j'enregistre la fiche, puis je la rouvre
		Alors le sonore « Café à minuit » est à l'état « disabled » en base
		Et le sonore « Nouveauté » est à l'état « preview » en base
		Et les sonores de la fiche sont, avec leur état, « Les Gaufres – Café à minuit » désactivé, « Les Gaufres – Nouveauté » aperçu, « Les Gaufres – Gaufre royale » désactivé

	Scénario: Dans la fiche d'une banque, activer laisse de côté un sonore défectueux, et l'enregistrement demande la vérification des autres
		https://github.com/dascritch/machincast/issues/1018

		Étant donné le sonore « Café à minuit » écarté par l'indexeur, à l'état « corrupt »
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre la fiche de la banque « Titres »
		Et je sélectionne les sonores « Les Gaufres – Café à minuit », « Les Gaufres – Gaufre royale » de la fiche
		Et je choisis « Activer maintenant » au clic droit sur les sonores choisis de la fiche
		Alors les sonores de la fiche sont, avec leur état, « Les Gaufres – Café à minuit » erroné, « Les Gaufres – Gaufre royale » actif
		Et la fiche signale « 1 sonore défectueux laissé de côté : seule une vérification complète réussie de son fichier le rend actif. »
		Et aucune vérification n'est demandée
		Quand j'enregistre la fiche
		Alors le sonore « Café à minuit » est à l'état « corrupt » en base
		Et le sonore « Gaufre royale » est à l'état « active » en base
		Et la vérification du sonore « Gaufre royale » est demandée

	Scénario: Un sonore que l'indexeur écarte avant l'enregistrement de la fiche d'une banque reste écarté
		https://github.com/dascritch/machincast/issues/1018

		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre la fiche de la banque « Titres »
		Et je sélectionne les sonores « Les Gaufres – Café à minuit » de la fiche
		Et je choisis « Activer maintenant » au clic droit sur les sonores choisis de la fiche
		Et l'indexeur écarte le sonore « Café à minuit », à l'état « missing »
		Et j'enregistre la fiche
		Alors le sonore « Café à minuit » est à l'état « missing » en base

	Scénario: Annuler oublie l'état choisi pour des sonores de la fiche
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre la fiche de la banque « Titres »
		Et je sélectionne les sonores « Les Gaufres – Café à minuit », « Les Gaufres – Gaufre royale » de la fiche
		Et je choisis « Activer maintenant » au clic droit sur les sonores choisis de la fiche
		Alors les sonores de la fiche sont, avec leur état, « Les Gaufres – Café à minuit » actif, « Les Gaufres – Gaufre royale » actif
		Quand j'annule les modifications de la fiche
		Alors les sonores de la fiche sont, avec leur état, « Les Gaufres – Café à minuit » actif, « Les Gaufres – Gaufre royale » désactivé
		Et le sonore « Gaufre royale » est à l'état « disabled » en base

	Plan du scénario: Dans la fiche d'une banque, la même question se pose, et sa réponse s'écrit à l'enregistrement
		https://github.com/dascritch/machincast/issues/962

		Étant donné le sonore « Gaufre royale » n'est diffusable qu'à partir du « 2026-11-02 08:00 »
		Et je réponds « <reponse> » à la question sur les dates de début
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre la fiche de la banque « Titres »
		Et je sélectionne les sonores « Les Gaufres – Café à minuit », « Les Gaufres – Gaufre royale » de la fiche
		Et je choisis « Activer maintenant » au clic droit sur les sonores choisis de la fiche
		Alors la question sur les dates de début a été la seule posée
		Et les sonores de la fiche sont, avec leur état, « Les Gaufres – Café à minuit » actif, « Les Gaufres – Gaufre royale » <montre>
		Et le sonore « Gaufre royale » est à l'état « disabled » en base
		Quand j'enregistre la fiche
		Alors le sonore « Gaufre royale » est à l'état « <etat> » en base
		Et la diffusion des sonores « Gaufre royale » commence au « <debut> » en base
		Et le sonore « Café à minuit » est à l'état « active » en base

		Exemples:
			| reponse                | montre    | etat      | debut            |
			| Activer dès maintenant | actif     | active    | 2026-10-21 09:00 |
			| Laisser en attente     | programmé | scheduled | 2026-11-02 08:00 |

	Plan du scénario: Dans la fiche d'une banque, un sonore en attente dont la date est venue, ou retirée, avant l'enregistrement est actif
		Étant donné le sonore « Gaufre royale » n'est diffusable qu'à partir du « 2026-10-21 09:03 »
		Et je réponds « Laisser en attente » à la question sur les dates de début
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre la fiche de la banque « Titres »
		Et je sélectionne les sonores « Les Gaufres – Café à minuit », « Les Gaufres – Gaufre royale » de la fiche
		Et je choisis « Activer maintenant » au clic droit sur les sonores choisis de la fiche
		Et <changement>
		Et j'enregistre la fiche
		Alors le sonore « Gaufre royale » est à l'état « <etat> » en base

		Exemples:
			| changement                                                       | etat      |
			| l'horloge de l'interface avance de 2 minutes                     | scheduled |
			| l'horloge de l'interface avance de 5 minutes                     | active    |
			| la date de début du sonore « Gaufre royale » est retirée en base | active    |

	Scénario: Dans la fiche d'une banque, annuler l'activation ne change rien
		Étant donné le sonore « Café à minuit » est programmé au « 2026-11-02 08:00 »
		Et je réponds « Annuler l'activation » à la question sur les dates de début
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre la fiche de la banque « Titres »
		Et je sélectionne les sonores « Les Gaufres – Café à minuit », « Les Gaufres – Gaufre royale » de la fiche
		Et je choisis « Activer maintenant » au clic droit sur les sonores choisis de la fiche
		Alors les sonores de la fiche sont, avec leur état, « Les Gaufres – Café à minuit » programmé, « Les Gaufres – Gaufre royale » désactivé
		Et les boutons « Enregistrer » et « Annuler » de la fiche sont inactifs

	Scénario: Dans la fiche d'une banque, un sonore programmé choisi seul s'active sans question
		Étant donné le sonore « Café à minuit » est programmé au « 2026-11-02 08:00 »
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre la fiche de la banque « Titres »
		Et je choisis « Activer maintenant » au clic droit sur le sonore « Les Gaufres – Café à minuit » de la fiche
		Et j'enregistre la fiche
		Alors aucune question n'a été posée
		Et le sonore « Café à minuit » est à l'état « active » en base
		Et la diffusion des sonores « Café à minuit » commence au « 2026-10-21 09:00 » en base

	Scénario: Un sonore repassé en aperçu entre-temps y reste, malgré l'état choisi dans la fiche
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre la fiche de la banque « Titres »
		Et je choisis « Désactiver » au clic droit sur le sonore « Les Gaufres – Café à minuit » de la fiche
		Et le sonore « Café à minuit » repasse en aperçu en base
		Et j'enregistre la fiche
		Alors le sonore « Café à minuit » est à l'état « preview » en base

	Scénario: Le clic droit hors des sonores choisis de la fiche n'agit que sur la ligne cliquée
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre la fiche de la banque « Titres »
		Et je sélectionne les sonores « Les Gaufres – Café à minuit » de la fiche
		Et je choisis « Désactiver » au clic droit sur le sonore « Les Gaufres – Gaufre royale » de la fiche
		Alors les sonores de la fiche sont, avec leur état, « Les Gaufres – Café à minuit » actif, « Les Gaufres – Gaufre royale » désactivé
		Et les boutons « Enregistrer » et « Annuler » de la fiche sont actifs

	Scénario: Plusieurs sonores de la fiche se retirent d'un coup ; « ↥ Monter » et « ↧ Descendre » ne servent qu'à un seul
		Étant donné la banque « Matin », séquentielle, sans nom public, avec « Café à minuit », « Gaufre royale », « Jingle »
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre la fiche de la banque « Matin »
		Et je sélectionne les sonores « Les Gaufres – Café à minuit », « Jingle » de la fiche
		Alors seul « ➖ Retirer le sonore » sert aux sonores choisis de la fiche
		Quand je clique sur « ➖ Retirer le sonore »
		Alors les sonores de la fiche sont, avec leur état, « Les Gaufres – Gaufre royale » désactivé
		Et aucune question n'a été posée
		Quand j'enregistre la fiche
		Alors les sonores de la banque « Matin » sont, dans l'ordre, « Gaufre royale »

	Plan du scénario: Retirer plusieurs sonores des répertoires de la banque les nomme tous, en un seul avertissement
		Étant donné la banque « Matin », séquentielle, sans nom public, avec « Café à minuit », « Gaufre royale », « Jingle »
		Et les répertoires « /srv/musique » de la banque « Matin »
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre la fiche de la banque « Matin »
		Et je réponds « <reponse> » à l'avertissement de réintégration
		Et je sélectionne les sonores « Les Gaufres – Café à minuit », « Les Gaufres – Gaufre royale », « Jingle » de la fiche
		Et je clique sur « ➖ Retirer le sonore »
		Alors l'avertissement de réintégration a dit « « Les Gaufres – Café à minuit », « Les Gaufres – Gaufre royale » sont des fichiers du répertoire /srv/musique, indexé par cette banque : la prochaine indexation les y remettra. Pour les écarter pour de bon, déplacez leurs fichiers hors de ces répertoires, en dehors de MachinCast. »
		Et les sonores de la fiche sont, avec leur état, <sonores>
		Et le navigateur de fichiers a ouvert <dossier>

		Exemples:
			| reponse              | sonores                                                                                            | dossier          |
			| ➖ Retirer quand même | aucun                                                                                              | aucun dossier    |
			| Annuler le retrait   | « Les Gaufres – Café à minuit » actif, « Les Gaufres – Gaufre royale » désactivé, « Jingle » actif | aucun dossier    |
			| Ouvrir le dossier    | « Les Gaufres – Café à minuit » actif, « Les Gaufres – Gaufre royale » désactivé, « Jingle » actif | « /srv/musique » |

	Scénario: Retirer un seul sonore d'un répertoire de la banque garde l'avertissement d'un sonore
		Étant donné la banque « Matin », séquentielle, sans nom public, avec « Café à minuit », « Jingle »
		Et les répertoires « /srv/musique » de la banque « Matin »
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre la fiche de la banque « Matin »
		Et je réponds « Annuler le retrait » à l'avertissement de réintégration
		Et je sélectionne les sonores « Les Gaufres – Café à minuit » de la fiche
		Et je clique sur « ➖ Retirer le sonore »
		Alors l'avertissement de réintégration a dit « « Les Gaufres – Café à minuit » est un fichier du répertoire /srv/musique, indexé par cette banque : la prochaine indexation l'y remettra. Pour l'écarter pour de bon, déplacez son fichier hors de ce répertoire, en dehors de MachinCast. »

	Scénario: Des sonores de plusieurs répertoires de la banque les nomment tous ; « Ouvrir le dossier » ouvre celui du premier
		Étant donné la banque « Matin », séquentielle, sans nom public, avec « Jingle », « Café à minuit »
		Et les répertoires « /srv/musique », « /srv/habillage » de la banque « Matin »
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre la fiche de la banque « Matin »
		Et je réponds « Ouvrir le dossier » à l'avertissement de réintégration
		Et je sélectionne les sonores « Jingle », « Les Gaufres – Café à minuit » de la fiche
		Et je clique sur « ➖ Retirer le sonore »
		Alors l'avertissement de réintégration a dit « « Jingle », « Les Gaufres – Café à minuit » sont des fichiers des répertoires /srv/habillage, /srv/musique, indexés par cette banque : la prochaine indexation les y remettra. Pour les écarter pour de bon, déplacez leurs fichiers hors de ces répertoires, en dehors de MachinCast. »
		Et le navigateur de fichiers a ouvert « /srv/habillage »

	# ─── Autres listes ─────────────────────────────────────────

	Scénario: Les autres listes ne sélectionnent qu'une ligne à la fois
		Quand la fenêtre de l'interface s'ouvre
		Et je choisis « Ouvrir l'onglet Sonores » dans le menu « Affichage »
		Et je choisis « Ouvrir l'onglet Feeds » dans le menu « Affichage »
		Alors les listes qui sélectionnent plusieurs lignes sont « Banques », « Sonores »
