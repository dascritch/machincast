# language: fr
Fonctionnalité: Fiche d'un événement
	En tant que programmateur de l'antenne,
	je veux créer et modifier un événement et sa liste de lecture,
	afin de construire la grille d'antenne.

	https://github.com/dascritch/machincast/issues/32, spec § 8.5. La fiche s'ouvre dans un onglet qui se ferme, depuis
	la liste des événements, comme celle d'une banque (bank_card.feature, qui vérifie aussi l'enregistrement,
	l'annulation et la fermeture, communs aux fiches). Sa liste de lecture se gère comme celle d'une séquence
	(sequence_card.feature), avec les séquences en plus. Les dates sont en heure de Paris ; le 19 octobre 2026 est un
	lundi. Un chemin qui commence par « …/ » est dans le répertoire temporaire du scénario.

	Contexte:
		Étant donné le poste à l'heure de Paris
		Et l'horloge de l'interface au « 2026-10-19 15:30:42 »
		Et les sonores :
			| artist      | title        | type | state  | duration | location                  |
			|             | Jingle début | file | active | 5        | /srv/habillage/debut.flac |
			|             | Jingle fin   | file | active | 4        | /srv/habillage/fin.flac   |
			| Les Gaufres | Spot         | file | active | 30       | /srv/pubs/spot.flac       |
		Et la banque « Publicité », aléatoire, sans nom public, marquée « ne pas répéter », avec « Spot »
		Et la banque « Habillage », séquentielle, sans nom public, avec « Jingle début »
		Et la séquence « Passage pub », sans nom public, avec le sonore « Jingle début », la banque « Publicité », le sonore « Jingle fin »
		Et les événements :
			| name     | public_name | priority               | starts_at        | ends_at          | days                                         |
			| Continue |             | background_programming |                  |                  |                                              |
			| Matinale | Le réveil   | show                   | 2026-10-19 07:00 | 2026-10-19 09:00 | monday, tuesday, wednesday, thursday, friday |
			| Journal  |             | show                   | 2026-10-21 09:00 | 2026-10-21 09:30 |                                              |
			| Panne    |             | fallback               |                  |                  |                                              |
		Et l'événement « Matinale » joue la banque « Habillage », la séquence « Passage pub », le sonore « Spot »
		Et l'événement « Continue » joue la banque « Habillage »

	# ─── Ouverture ─────────────────────────────────────────────

	Scénario: La fiche d'un événement s'ouvre dans un onglet, depuis la liste des événements
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre l'onglet « Événements »
		Et j'ouvre la ligne « Matinale »
		Alors l'onglet ouvert est « Événement : Matinale »
		Et l'écran de détail de événement « Matinale » est demandé
		Et la fiche de l'événement montre :
			| champ            | valeur                                   |
			| Nom interne      | Matinale                                 |
			| Nom public       | Le réveil                                |
			| Priorité         | émission                                 |
			| Artiste et titre | selon la séquence, la banque ou le sonore |
			| Début            | 07:00                                    |
			| Fin              | 09:00                                    |
			| Jours            | lundi, mardi, mercredi, jeudi, vendredi  |
		Et la fiche de l'événement montre les éléments :
			| Genre    | Élément            | Détail              |
			| banque   | Habillage          | ordre descendant du tableau des sonores |
			| séquence | Passage pub        | 3 éléments          |
			| sonore   | Les Gaufres – Spot | /srv/pubs/spot.flac |
		Et la fiche de l'événement n'avertit de rien
		Et la grille de la fiche de l'événement se saisit par « Début », « Fin », les jours

	Scénario: Un fil musical permanent n'a ni début, ni fin, ni jours
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre la fiche de l'événement « Continue »
		Alors la fiche de l'événement montre :
			| champ    | valeur      |
			| Priorité | fil musical |
			| Début    |             |
			| Fin      |             |
			| Jours    |             |
		Et la grille de la fiche de l'événement se saisit par « Début »

	Scénario: Un nouvel événement se crée depuis la liste des événements
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre l'onglet « Événements »
		Et je clique sur « Nouvel événement »
		Alors l'onglet ouvert est « Nouvel événement »
		Et la fiche de l'événement montre :
			| champ            | valeur                                    |
			| Nom interne      |                                           |
			| Priorité         | émission                                  |
			| Artiste et titre | selon la séquence, la banque ou le sonore |
			| Début            |                                           |
			| Jours            |                                           |
		Et la fiche de l'événement montre les éléments aucun
		Et la priorité se choisit parmi « secours », « fil musical », « émission », « spécial », de la plus basse à la plus haute
		Quand je coche « Début » dans la fiche de l'événement
		Alors la fiche de l'événement montre :
			| champ | valeur           |
			| Début | 19/10/2026 15:30 |
		Et les boutons « Enregistrer » et « Annuler » de la fiche sont actifs
		Quand je saisis le nom interne « Midi »
		Et je saisis dans la fiche de l'événement :
			| champ | valeur           |
			| Fin   | 19/10/2026 16:30 |
			| Jours | lundi, jeudi     |
		Et j'ajoute les banques « Habillage »
		Et j'enregistre la fiche, puis je la rouvre
		Alors l'événement « Midi » a en base :
			| champ           | valeur                    |
			| public_name     | None                      |
			| priority        | show                      |
			| hide_metadata   | None                      |
			| starts_at       | 2026-10-19 15:30:00+02:00 |
			| ends_at         | 2026-10-19 16:30:00+02:00 |
			| recurrence_days | ['monday', 'thursday']        |
		Et les éléments de l'événement « Midi » sont, dans l'ordre, la banque « Habillage »
		Et l'onglet ouvert est « Événement : Midi »
		Quand j'ouvre l'onglet « Événements »
		Alors la liste montre :
			| ⚠️ | Nom      | Nom public | Priorité    | Début            | Fin              | Récurrence                              | Prochaine diffusion | Anomalie       |
			| ⚠️ | Journal  |            | émission    | 2026-10-21 09:00 | 2026-10-21 09:30 |                                         | 2026-10-21 09:00 | événement vide |
			|    | Matinale | Le réveil  | émission    | 07:00            | 09:00            | lundi, mardi, mercredi, jeudi, vendredi | 2026-10-20 07:00 |                |
			|    | Midi     |            | émission    | 15:30            | 16:30            | lundi, jeudi                            | à l'antenne |                |
			|    | Continue |            | fil musical |                  |                  |                                         | 2026-10-19 16:30 |                |
			| ⚠️ | Panne    |            | secours     |                  |                  |                                         |  | événement vide |

	Scénario: Chaque liste propose de créer un élément
		Étant donné le stream « Flux » sur le feed « Relais », à une adresse factice
		Et la séquence « Générique », sans nom public, avec rien
		Quand la fenêtre de l'interface s'ouvre
		Et je choisis « Ouvrir l'onglet Sonores » dans le menu « Affichage »
		Et je choisis « Ouvrir l'onglet Feeds » dans le menu « Affichage »
		Et j'ouvre l'onglet « Événements »
		Et j'ouvre l'onglet « Séquences »
		Et j'ouvre l'onglet « Banques »
		Alors les listes qui proposent de créer un élément sont « Sonores : Nouveau stream », « Feeds : Nouveau feed », « Événements : Nouvel événement », « Séquences : Nouvelle séquence », « Banques : Nouvelle banque »

	# ─── Champs ────────────────────────────────────────────────

	Scénario: Le masquage dit ce qui remplace l'artiste et le titre
		https://github.com/dascritch/machincast/issues/328

		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre la fiche de l'événement « Matinale »
		Alors le choix du masquage de la fiche propose « Selon la séquence, la banque ou le sonore », « Masqué par le nom public de l'événement », « Affichés »

	Scénario: L'enregistrement d'un événement qui dure plus d'une seconde dit aussi ce qu'il fait
		https://github.com/dascritch/machincast/issues/780
		Étant donné un événement s'écrit en 1,5 seconde
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre la fiche de l'événement « Matinale »
		Et je saisis le nom public « Bonjour »
		Et j'enregistre la fiche
		Alors la barre de progression a montré, au milieu de la fiche :
			| traitement                | part  |
			| Vérification de la fiche… | 100 % |
			| Relecture de la fiche…    | 100 % |
		Et la barre de progression n'est plus là

	Scénario: Les champs modifiés partent en base à l'enregistrement
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre la fiche de l'événement « Matinale »
		Et je saisis le nom interne «  Matinale du week-end  »
		Et je saisis le nom public « Bonjour »
		Et je saisis dans la fiche de l'événement :
			| champ            | valeur           |
			| Priorité         | spécial          |
			| Artiste et titre | masqué par le nom public de l'événement |
			| Début            | 24/10/2026 08:00 |
			| Fin              | 24/10/2026 10:30 |
			| Jours            | samedi, dimanche |
		Et j'enregistre la fiche, puis je la rouvre
		Alors la fiche ne signale rien
		Et l'événement « Matinale du week-end » a en base :
			| champ           | valeur                    |
			| public_name     | Bonjour                   |
			| priority        | special                   |
			| hide_metadata   | True                      |
			| starts_at       | 2026-10-24 08:00:00+02:00 |
			| ends_at         | 2026-10-24 10:30:00+02:00 |
			| recurrence_days | ['saturday', 'sunday']    |
		Et l'onglet ouvert est « Événement : Matinale du week-end »

	Scénario: Un événement de secours n'a ni dates ni jours : il ne joue qu'à la place d'un stream tombé
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre la fiche de l'événement « Matinale »
		Et je saisis dans la fiche de l'événement :
			| champ    | valeur  |
			| Priorité | secours |
		Alors la fiche de l'événement montre :
			| champ | valeur |
			| Début |        |
			| Fin   |        |
			| Jours |        |
		Et la grille de la fiche de l'événement se saisit par rien
		Quand j'enregistre la fiche
		Alors l'événement « Matinale » a en base :
			| champ           | valeur   |
			| priority        | fallback |
			| starts_at       | None     |
			| ends_at         | None     |
			| recurrence_days | []       |

	Scénario: Sans début, un événement n'a ni fin ni jours
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre la fiche de l'événement « Matinale »
		Et je saisis dans la fiche de l'événement :
			| champ    | valeur      |
			| Priorité | fil musical |
			| Début    |             |
		Alors la fiche de l'événement montre :
			| champ | valeur |
			| Fin   |        |
			| Jours |        |
		Et la grille de la fiche de l'événement se saisit par « Début »
		Quand j'enregistre la fiche
		Alors l'événement « Matinale » a en base :
			| champ           | valeur                 |
			| priority        | background_programming |
			| starts_at       | None                   |
			| ends_at         | None                   |
			| recurrence_days | []                     |

	Scénario: Une fin cochée part d'une heure après le début
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre l'onglet « Événements »
		Et je clique sur « Nouvel événement »
		Et je saisis dans la fiche de l'événement :
			| champ | valeur           |
			| Début | 22/10/2026 18:00 |
		Et je coche « Fin » dans la fiche de l'événement
		Alors la fiche de l'événement montre :
			| champ | valeur           |
			| Fin   | 22/10/2026 19:00 |
		Et la grille de la fiche de l'événement se saisit par « Début », « Fin », les jours

	Scénario: Un événement vide s'enregistre, avec un avertissement
		https://github.com/dascritch/machincast/issues/140 : il se complétera plus tard ; la diffusion ne s'y bloque pas (deroule.feature), et la
		liste des événements le montre en anomalie (listes.feature).

		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre la fiche de l'événement « Matinale »
		Et je retire les éléments « Habillage », « Passage pub », « Les Gaufres – Spot »
		Alors la fiche avertit en haut « Événement vide : il ne joue rien, et l'événement de priorité inférieure prend le relais pendant sa plage. »
		Quand j'enregistre la fiche, puis je la rouvre
		Alors la fiche ne signale rien
		Et les éléments de l'événement « Matinale » sont, dans l'ordre, aucun
		Et la fiche avertit en haut « Événement vide : il ne joue rien, et l'événement de priorité inférieure prend le relais pendant sa plage. »
		Quand j'ajoute les sonores « Spot »
		Alors la fiche de l'événement n'avertit de rien

	Scénario: L'avertissement d'un événement vide dit ce que fait la diffusion, selon sa priorité
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre la fiche de l'événement « Panne »
		Alors la fiche avertit en haut « Événement vide : il ne joue rien, et l'événement de priorité inférieure remplace le stream tombé. »
		Quand je choisis la priorité « fil musical »
		Alors la fiche avertit en haut « Événement vide : il ne joue rien, et la diffusion se tait, avec une alerte, quand il est à l'antenne. »
		Quand je choisis la priorité « spécial »
		Alors la fiche avertit en haut « Événement vide : il ne joue rien, et l'événement de priorité inférieure prend le relais pendant sa plage. »

	Scénario: Un imprévu ne se choisit pas dans la fiche, qui le montre sans le laisser changer, ni répéter
		https://github.com/dascritch/machincast/issues/402 : un imprévu ne se programme pas à l'avance ; sa priorité,
		au-dessus de « spécial », ne se choisit pas, mais un imprévu en base s'ouvre et s'enregistre.

		Étant donné les événements :
			| name   | public_name | priority | starts_at        | ends_at          | days |
			| Alerte |             | breaking | 2026-10-20 10:00 | 2026-10-20 10:05 |      |
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre la fiche de l'événement « Alerte »
		Alors la fiche de l'événement montre :
			| champ    | valeur  |
			| Priorité | imprévu |
		Et le choix de la priorité est grisé, avec l'infobulle « Un imprévu ne se programme pas : sa priorité ne se choisit pas. »
		Et la fiche avertit en haut « Événement vide : il ne joue rien, et l'événement de priorité inférieure prend le relais pendant sa plage. »
		Quand je saisis dans la fiche de l'événement :
			| champ | valeur |
			| Jours | lundi  |
		Et j'enregistre la fiche
		Alors la fiche signale « Un imprévu ne se répète pas : aucun jour ne se coche. »
		Quand je saisis dans la fiche de l'événement :
			| champ | valeur |
			| Jours |        |
		Et je saisis le nom interne « Alerte crue »
		Et j'enregistre la fiche
		Alors l'événement « Alerte crue » a en base :
			| champ    | valeur   |
			| priority | breaking |
		Quand j'ouvre la fiche de l'événement « Journal »
		Alors la priorité se choisit parmi « secours », « fil musical », « émission », « spécial », de la plus basse à la plus haute

	# ─── Secours non local (https://github.com/dascritch/machincast/issues/403) ───
	# Un secours sert quand un flux tombe, souvent à une perte du réseau : un secours qui fait appel à un flux externe,
	# un stream, directement, par une banque ou par une séquence, tomberait avec lui.

	Plan du scénario: Un secours qui fait appel à un flux externe est signalé, même par une banque ou une séquence
		Étant donné les sonores :
			| artist | title       | type   | state  | duration | location                    |
			|        | Radio Thune | stream | active |          | https://flux.exemple/direct |
		Et la banque « Relais », séquentielle, sans nom public, avec « Radio Thune »
		Et la séquence « Direct », sans nom public, avec le sonore « Jingle début », la banque « Relais »
		Et l'événement « Panne » joue <éléments>
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre la fiche de l'événement « Panne »
		Alors la fiche avertit en haut « Un secours qui fait appel à un flux externe n'est pas recommandé : une perte du réseau le ferait taire, comme le flux qu'il secourt. »

		Exemples:
			| éléments                |
			| le sonore « Radio Thune » |
			| la banque « Relais »      |
			| la séquence « Direct »    |

	Scénario: L'avertissement du secours non local suit la liste et la priorité de la fiche
		Étant donné les sonores :
			| artist | title       | type   | state  | duration | location                    |
			|        | Radio Thune | stream | active |          | https://flux.exemple/direct |
		Et la banque « Relais », séquentielle, sans nom public, avec « Radio Thune »
		Et l'événement « Panne » joue la banque « Habillage »
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre la fiche de l'événement « Panne »
		Alors la fiche de l'événement n'avertit de rien
		Quand j'ajoute les banques « Relais »
		Alors la fiche avertit en haut « Un secours qui fait appel à un flux externe n'est pas recommandé : une perte du réseau le ferait taire, comme le flux qu'il secourt. »
		Quand je choisis la priorité « émission »
		Alors la fiche de l'événement n'avertit de rien

	Scénario: Un nouvel événement, vide, s'enregistre sans élément
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre l'onglet « Événements »
		Et je clique sur « Nouvel événement »
		Alors la fiche avertit en haut « Événement vide : il ne joue rien, et l'événement de priorité inférieure prend le relais pendant sa plage. »
		Quand je saisis le nom interne « Brouillon »
		Et je coche « Début » dans la fiche de l'événement
		Et j'enregistre la fiche, puis je la rouvre
		Alors la fiche ne signale rien
		Et les éléments de l'événement « Brouillon » sont, dans l'ordre, aucun

	Scénario: Une session sautée ne compte pas dans les chevauchements
		https://github.com/dascritch/machincast/issues/273 : une émission posée sur une session sautée la remplace, et
		l'événement récurrent se modifie encore.

		Étant donné la session du 2026-10-21 de l'événement « Matinale » est sautée
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre la fiche de l'événement « Matinale »
		Et je saisis la fin « 19/10/2026 09:15 » dans la fiche de l'événement
		Et j'enregistre la fiche, puis je la rouvre
		Alors la fiche ne signale rien

	Scénario: Un chevauchement dans la grille déjà diffusée ne bloque pas l'enregistrement
		https://github.com/dascritch/machincast/issues/271 : seuls comptent les chevauchements à partir de maintenant.
		L'émission « Ancienne » est passée le mercredi 14, que « Matinale », avancée au lundi 12, aurait chevauchée.

		Étant donné les événements :
			| name     | public_name | priority | starts_at        | ends_at          | days |
			| Ancienne |             | show     | 2026-10-14 07:30 | 2026-10-14 08:00 |      |
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre la fiche de l'événement « Matinale »
		Et je saisis dans la fiche de l'événement :
			| champ | valeur           |
			| Début | 12/10/2026 07:00 |
			| Fin   | 12/10/2026 09:00 |
		Et j'enregistre la fiche, puis je la rouvre
		Alors la fiche ne signale rien
		Et l'événement « Matinale » a en base :
			| champ     | valeur                    |
			| starts_at | 2026-10-12 07:00:00+02:00 |

	Scénario: Un chevauchement en cours compte à partir de maintenant
		https://github.com/dascritch/machincast/issues/271 : l'émission « Après-midi », commencée à 15:00, chevauche
		encore celle qu'on pose de 14:00 à 16:00 ; la fiche donne l'instant présent.

		Étant donné les événements :
			| name       | public_name | priority | starts_at        | ends_at          | days |
			| Après-midi |             | show     | 2026-10-19 15:00 | 2026-10-19 17:00 |      |
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre l'onglet « Événements »
		Et je clique sur « Nouvel événement »
		Et je saisis le nom interne « Goûter »
		Et je saisis dans la fiche de l'événement :
			| champ    | valeur           |
			| Priorité | émission         |
			| Début    | 19/10/2026 14:00 |
			| Fin      | 19/10/2026 16:00 |
		Et j'enregistre la fiche
		Alors la fiche signale « Chevauche l'événement « Après-midi », de même priorité, le 19/10/2026 à 15:30. »

	Scénario: Une erreur corrigée disparaît de la fiche, et ses champs ne sont plus signalés
		https://github.com/dascritch/machincast/issues/270 : l'erreur s'affiche en haut de la fiche, sur un liseré rouge
		de 4 pixels, et chaque champ en cause est précédé de ⚠️, jusqu'au prochain enregistrement ou à « Annuler ».

		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre la fiche de l'événement « Matinale »
		Et je saisis le nom interne «  »
		Et j'enregistre la fiche
		Alors les champs signalés par ⚠️ sont « Nom interne »
		Quand je saisis le nom interne « Réveil »
		Et j'enregistre la fiche, puis je la rouvre
		Alors la fiche ne signale rien
		Et aucun champ n'est signalé par ⚠️
		Et la fiche de l'événement montre :
			| champ       | valeur |
			| Nom interne | Réveil |

	Scénario: « Annuler » efface l'erreur et rend leur libellé aux champs
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre la fiche de l'événement « Matinale »
		Et je saisis la fin « 19/10/2026 07:00 » dans la fiche de l'événement
		Et j'enregistre la fiche
		Alors les champs signalés par ⚠️ sont « Début », « Fin »
		Quand j'annule les modifications de la fiche
		Alors la fiche ne signale rien
		Et aucun champ n'est signalé par ⚠️

	Plan du scénario: Un événement invalide n'est pas enregistré, et dit pourquoi
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre la fiche de l'événement « Matinale »
		Et <action>
		Et j'enregistre la fiche
		Alors la fiche signale « <message> »
		Et l'erreur est en haut de la fiche, sur un liseré rouge de 4 pixels
		Et les champs signalés par ⚠️ sont <champs>
		Et l'événement « Matinale » a en base :
			| champ    | valeur                    |
			| priority | show                      |
			| ends_at  | 2026-10-19 09:00:00+02:00 |
		Et les éléments de l'événement « Matinale » sont, dans l'ordre, la banque « Habillage », la séquence « Passage pub », le sonore « Spot »

		Exemples:
			| action                                                             | message                                                                     | champs                                       |
			| je saisis le nom interne «  »                                      | Le nom interne est obligatoire.                                             | « Nom interne »                              |
			| je saisis le nom interne « Continue »                              | Un autre événement s'appelle déjà « Continue ».                             | « Nom interne »                              |
			| je décoche « Début » dans la fiche de l'événement                  | Une émission ou un spécial a un début.                                      | « Priorité », « Début »                      |
			| je saisis la fin « 19/10/2026 07:00 » dans la fiche de l'événement | La fin doit suivre le début.                                                | « Début », « Fin »                           |
			| je saisis la fin « 19/10/2026 09:15 » dans la fiche de l'événement | Chevauche l'événement « Journal », de même priorité, le 21/10/2026 à 09:00. | « Priorité », « Début », « Fin »             |
			| je saisis la fin « 19/10/2026 06:00 » dans la fiche de l'événement | Chevauche l'événement « Journal », de même priorité, le 21/10/2026 à 09:00. | « Priorité », « Début », « Fin »             |

	Scénario: Un fil musical daté s'enregistre à côté du fil musical permanent, qui sert de fond
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre l'onglet « Événements »
		Et je clique sur « Nouvel événement »
		Et je saisis le nom interne « Nuit »
		Et je saisis dans la fiche de l'événement :
			| champ    | valeur                                                    |
			| Priorité | fil musical                                               |
			| Début    | 20/10/2026 00:00                                          |
			| Fin      | 20/10/2026 06:00                                          |
			| Jours    | lundi, mardi, mercredi, jeudi, vendredi, samedi, dimanche |
		Et j'ajoute les banques « Habillage »
		Et j'enregistre la fiche, puis je la rouvre
		Alors la fiche ne signale rien
		Et l'onglet ouvert est « Événement : Nuit »

	Scénario: Un événement de secours qu'un stream désigne garde sa priorité
		Étant donné les sonores :
			| artist | title       | type   | state  | duration | location                    |
			|        | Radio Thune | stream | active |          | https://flux.exemple/direct |
		Et le stream « Radio Thune » a pour événement de secours « Panne »
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre la fiche de l'événement « Panne »
		Et je saisis dans la fiche de l'événement :
			| champ    | valeur      |
			| Priorité | fil musical |
		Et j'ajoute les banques « Habillage »
		Et j'enregistre la fiche
		Alors la fiche signale « Des streams ont cet événement pour secours : « Radio Thune ». Il reste de priorité « Secours ». »
		Et l'événement « Panne » a en base :
			| champ    | valeur   |
			| priority | fallback |
		Quand je choisis la priorité « secours »
		Et je saisis le nom interne « Panne du direct »
		Et j'enregistre la fiche, puis je la rouvre
		Alors la fiche ne signale rien
		Et l'onglet ouvert est « Événement : Panne du direct »

	# ─── Fin de liste et secours (https://github.com/dascritch/machincast/issues/350) ───

	Scénario: Une émission qui a une fin choisit ce qui suit la fin de sa liste, et son secours
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre la fiche de l'événement « Journal »
		Alors la fiche de l'événement montre :
			| champ                     | valeur                                |
			| Fin de la liste           | rejouer la liste de lecture           |
			| Secours de fin de liste   | choisir un secours… (grisé)           |
			| Secours d'un stream tombé | celui de chaque stream (grisé)        |
		Quand je saisis dans la fiche de l'événement :
			| champ                   | valeur                   |
			| Fin de la liste         | basculer vers un secours |
		Et j'enregistre la fiche
		Alors la fiche signale « Choisir le secours qui suit la fin de la liste. »
		Quand je saisis dans la fiche de l'événement :
			| champ                   | valeur |
			| Secours de fin de liste | Panne  |
		Et j'enregistre la fiche, puis je la rouvre
		Alors la fiche ne signale rien
		Et l'événement « Journal » a en base :
			| champ        | valeur   |
			| end_of_list  | fallback |
			| end_fallback | Panne    |
		Quand je saisis dans la fiche de l'événement :
			| champ           | valeur                       |
			| Fin de la liste | basculer vers le fil musical |
		Et j'enregistre la fiche, puis je la rouvre
		Alors l'événement « Journal » a en base :
			| champ        | valeur                 |
			| end_of_list  | background_programming |
			| end_fallback | None                   |

	Scénario: Une émission qui a une fin peut prêter son nom au fil musical, même sans liste
		https://github.com/dascritch/machincast/issues/399 : sa liste vide n'est plus une anomalie. La fiche n'en avertit
		pas (https://github.com/dascritch/machincast/issues/669) : l'infobulle du choix dit ce que fait la diffusion.

		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre la fiche de l'événement « Matinale »
		Et je retire les éléments « Habillage », « Passage pub », « Les Gaufres – Spot »
		Et je saisis dans la fiche de l'événement :
			| champ           | valeur                        |
			| Fin de la liste | prêter son nom au fil musical |
		Alors la fiche n'avertit pas en haut
		Et le choix « prêter son nom au fil musical » de la fin de liste a pour infobulle « Liste vide : l'événement en dessous, le plus souvent le fil musical, joue sous son nom pendant sa plage. »
		Quand j'enregistre la fiche, puis je la rouvre
		Alors la fiche ne signale rien
		Et l'événement « Matinale » a en base :
			| champ       | valeur    |
			| end_of_list | lend_name |

	Plan du scénario: Sans fin, ou pour un fil musical ou un secours, la fin de liste est grisée : la liste se rejoue, ou se termine sans fin
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre la fiche de l'événement « <événement> »
		Et je saisis dans la fiche de l'événement :
			| champ | valeur |
			| Fin   | <fin>  |
		Alors la fiche de l'événement montre :
			| champ           | valeur                              |
			| Fin de la liste | rejouer la liste de lecture (grisé) |

		Exemples:
			| événement | fin |
			| Journal   |     |
			| Continue  |     |
			| Panne     |     |

	Scénario: Une émission qui ne la rejoue plus perd son choix de fin de liste avec sa fin
		Étant donné l'événement « Journal » passe, à la fin de sa liste, au fil musical
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre la fiche de l'événement « Journal »
		Et je saisis dans la fiche de l'événement :
			| champ | valeur |
			| Fin   |        |
		Et j'enregistre la fiche
		Alors l'événement « Journal » a en base :
			| champ       | valeur |
			| end_of_list | replay |

	Scénario: Le secours d'un stream tombé ne se choisit que pour une liste qui a un stream, et l'emporte sur celui du stream
		Étant donné les sonores :
			| artist | title       | type   | state  | duration | location                    |
			|        | Radio Thune | stream | active |          | https://flux.exemple/direct |
		Et l'événement « Journal » joue le sonore « Radio Thune »
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre la fiche de l'événement « Journal »
		Alors la fiche de l'événement montre :
			| champ                     | valeur                 |
			| Secours d'un stream tombé | celui de chaque stream |
		Quand je saisis dans la fiche de l'événement :
			| champ                     | valeur |
			| Secours d'un stream tombé | Panne  |
		Et j'enregistre la fiche, puis je la rouvre
		Alors l'événement « Journal » a en base :
			| champ           | valeur |
			| stream_fallback | Panne  |

	Scénario: Le secours d'un stream tombé se choisit aussi quand le stream n'est pas encore montré
		https://github.com/dascritch/machincast/issues/383

		Étant donné les sonores :
			| artist | title       | type   | state  | duration | location                    |
			|        | Radio Thune | stream | active |          | https://flux.exemple/direct |
		Et l'événement « Journal » joue le sonore « Spot », la banque « Habillage », le sonore « Radio Thune »
		Et les fiches chargent leurs tableaux par 2 lignes
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre la fiche de l'événement « Journal »
		Alors la fiche de l'événement montre les éléments « Les Gaufres – Spot », « Habillage »
		Et la fiche de l'événement montre :
			| champ                     | valeur                 |
			| Secours d'un stream tombé | celui de chaque stream |

	Scénario: Un événement de secours qu'un événement désigne garde sa priorité
		Étant donné l'événement « Journal » passe, à la fin de sa liste, au secours « Panne »
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre la fiche de l'événement « Panne »
		Et je saisis dans la fiche de l'événement :
			| champ    | valeur      |
			| Priorité | fil musical |
		Et j'ajoute les banques « Habillage »
		Et j'enregistre la fiche
		Alors la fiche signale « Des événements ont cet événement pour secours : « Journal ». Il reste de priorité « Secours ». »

	# ─── À l'antenne (https://github.com/dascritch/machincast/issues/266) ───
	# Un événement enregistré, supprimé ou restauré vaut aussitôt à l'antenne : la fenêtre demande à Machin player de
	# relire la grille, qui recalcule le sonore en cours et les sonores à venir si ce qui règle l'antenne a changé.

	Scénario: Enregistrer un événement demande à Machin player de relire la grille
		Étant donné la socket d'état de Machin player ouverte pour l'interface
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre la fiche de l'événement « Matinale »
		Et je saisis la fin « 19/10/2026 08:30 » dans la fiche de l'événement
		Et j'enregistre la fiche, puis je la rouvre
		Alors la fiche ne signale rien
		Et Machin player a reçu la demande de relire la grille

	Scénario: Supprimer un événement demande à Machin player de relire la grille
		Étant donné la socket d'état de Machin player ouverte pour l'interface
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre la fiche de l'événement « Journal »
		Et je supprime l'élément de la fiche, en répondant « ❌ Supprimer »
		Alors Machin player a reçu la demande de relire la grille

	Scénario: Restaurer un événement demande à Machin player de relire la grille
		Étant donné la socket d'état de Machin player ouverte pour l'interface
		Et l'événement « Journal » est supprimé depuis l'interface
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre depuis l'historique la fiche de l'événement « Journal »
		Et je clique sur « Restaurer »
		Alors Machin player a reçu la demande de relire la grille

	Scénario: Un nom public changé n'est pas un changement de ce qui règle l'antenne
		Quand la fenêtre de l'interface s'ouvre
		Et je note l'empreinte de la grille
		Et j'ouvre la fiche de l'événement « Matinale »
		Et je saisis le nom public « Le grand réveil »
		Et j'enregistre la fiche, puis je la rouvre
		Alors la fiche ne signale rien
		Et l'empreinte de la grille n'a pas changé
		Quand je saisis la fin « 19/10/2026 08:30 » dans la fiche de l'événement
		Et j'enregistre la fiche, puis je la rouvre
		Alors l'empreinte de la grille a changé

	Plan du scénario: Une fin de liste ou un secours changé change aussi l'empreinte de la grille
		https://github.com/dascritch/machincast/issues/564 : ils décident de ce qui passera, et Machin player recalcule
		les sonores à venir quand l'empreinte change.
		Quand je note l'empreinte de la grille
		Et la colonne <colonne> de l'événement « Matinale » change
		Alors l'empreinte de la grille a changé

		Exemples:
			| colonne                  |
			| end_of_list              |
			| end_fallback_event_id    |
			| stream_fallback_event_id |

	Scénario: Sans Machin player, un événement s'enregistre comme toujours
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre la fiche de l'événement « Matinale »
		Et je saisis la fin « 19/10/2026 08:30 » dans la fiche de l'événement
		Et j'enregistre la fiche, puis je la rouvre
		Alors la fiche ne signale rien

	# ─── Liste de lecture ──────────────────────────────────────

	Scénario: Les éléments se réordonnent, se retirent, et un même élément peut revenir
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre la fiche de l'événement « Matinale »
		Et je choisis l'élément « Les Gaufres – Spot » de l'événement
		Et je clique sur « ↥ Monter »
		Et j'ajoute les séquences « Passage pub »
		Et j'ajoute les sonores « Jingle fin »
		Et je choisis l'élément n° 1 de l'événement
		Et je clique sur « ➖ Retirer l'élément »
		Alors les choix ont précisé « Un sonore, une banque ou une séquence peut revenir plusieurs fois dans un événement. »
		Et la fiche de l'événement montre les éléments « Les Gaufres – Spot », « Passage pub », « Passage pub », « Jingle fin »
		Quand j'enregistre la fiche
		Alors les éléments de l'événement « Matinale » sont, dans l'ordre, le sonore « Spot », la séquence « Passage pub », la séquence « Passage pub », le sonore « Jingle fin »

	Scénario: Plusieurs éléments choisis montent et descendent ensemble, en gardant leur ordre
		# https://github.com/dascritch/machincast/issues/527
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre la fiche de l'événement « Matinale »
		Et j'ajoute les séquences « Passage pub »
		Et j'ajoute les sonores « Jingle fin »
		Et je choisis les éléments n° 2 à 3 de l'événement
		Et je clique sur « ↥ Monter »
		Alors la fiche de l'événement montre les éléments « Passage pub », « Les Gaufres – Spot », « Habillage », « Passage pub », « Jingle fin »
		Et les boutons de ligne actifs de l'événement sont « ➖ Retirer l'élément », « ↧ Descendre »
		Quand je clique sur « ↧ Descendre »
		Et je clique sur « ↧ Descendre »
		Et je clique sur « ↧ Descendre »
		Alors la fiche de l'événement montre les éléments « Habillage », « Passage pub », « Jingle fin », « Passage pub », « Les Gaufres – Spot »
		Et les boutons de ligne actifs de l'événement sont « ➖ Retirer l'élément », « ↥ Monter »
		Quand j'enregistre la fiche
		Alors les éléments de l'événement « Matinale » sont, dans l'ordre, la banque « Habillage », la séquence « Passage pub », le sonore « Jingle fin », la séquence « Passage pub », le sonore « Spot »

	Scénario: Une ligne restée dans la liste reste celle que désigne l'historique de diffusion, à sa nouvelle place
		# La diffusion reprend un fil musical après la ligne de son dernier passage (spec § 4.2) ; une ligne retirée
		# ne désigne plus rien.
		Étant donné « Spot » qui vient de passer dans l'événement « Matinale »
		Et « Habillage » qui vient de passer dans l'événement « Matinale »
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre la fiche de l'événement « Matinale »
		Et je choisis l'élément « Les Gaufres – Spot » de l'événement
		Et je clique sur « ↥ Monter »
		Et je clique sur « ↥ Monter »
		Et je choisis l'élément « Habillage » de l'événement
		Et je clique sur « ➖ Retirer l'élément »
		Et j'ajoute les banques « Habillage »
		Et j'enregistre la fiche
		Alors l'historique de diffusion désigne, dans l'événement « Matinale », la ligne n° 1 et aucune ligne

	Scénario: Des fichiers sonores déposés s'ajoutent, et un nouveau fichier devient un sonore à l'enregistrement
		Étant donné les fichiers « …/notes.txt » du scénario
		Et le fichier de test « sain.ogg » copié en « …/Annonce.ogg »
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre la fiche de l'événement « Continue »
		Et je dépose sur les éléments de l'événement « …/Annonce.ogg », « …/notes.txt »
		Alors le dépôt est accepté comme une copie
		Et la fiche de l'événement montre les éléments « Habillage », « Annonce.ogg »
		Et la fiche signale « Ignorés, ce ne sont pas des fichiers sonores : notes.txt. »
		Quand j'enregistre la fiche
		Alors les éléments de l'événement « Continue » sont, dans l'ordre, la banque « Habillage », le fichier « …/Annonce.ogg »
		Et le fichier « …/Annonce.ogg » est vérifié aussitôt, et devient actif
		Et la barre d'état annonce « Vérification terminée : Annonce.ogg, actif. »
		Et les fichiers déposés sont intacts

	Scénario: Un fichier déposé sur un événement peut passer à l'antenne dès qu'il est vérifié
		https://github.com/dascritch/machincast/issues/1146 : Machin player relit la grille à l'enregistrement, le
		sonore encore en aperçu, puis à la fin de sa vérification.
		Étant donné la socket d'état de Machin player ouverte pour l'interface
		Et le fichier de test « sain.ogg » copié en « …/Annonce.ogg »
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre la fiche de l'événement « Continue »
		Et je dépose sur les éléments de l'événement « …/Annonce.ogg »
		Et j'enregistre la fiche
		Alors le fichier « …/Annonce.ogg » est vérifié aussitôt, et devient actif
		Et Machin player a reçu 2 demandes de relire la grille

	Scénario: Un feed ajouté reprend le stream qui le suit, ou en crée un à l'enregistrement
		https://github.com/dascritch/machincast/issues/167 : pour retransmettre une émission en extérieur, le stream s'ajoute depuis son
		feed, sans passer par la liste des sonores. Le premier stream par titre qui suit le feed est repris ;
		sans stream qui le suive, un stream actif, titré du nom du feed, est créé à l'enregistrement.

		Étant donné les feeds « Studio B », « https://flux.exemple/studio-b », « Relais », « https://flux.exemple/relais »
		Et les sonores :
			| artist | title        | type   | state  | duration | location                      |
			|        | Studio B bis | stream | active |          | https://flux.exemple/studio-b |
			|        | Direct B     | stream | active |          | https://flux.exemple/studio-b |
		Et les streams « Studio B bis », « Direct B » suivent le feed « Studio B »
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre la fiche de l'événement « Journal »
		Et j'ajoute les feeds « Studio B », « Relais »
		Alors la fiche de l'événement montre les éléments :
			| Genre  | Élément  | Détail                                       |
			| sonore | Direct B | https://flux.exemple/studio-b                |
			| sonore | Relais   | https://flux.exemple/relais, nouveau stream |
		Et les boutons « Enregistrer » et « Annuler » de la fiche sont actifs
		Quand j'enregistre la fiche, puis je la rouvre
		Alors la fiche ne signale rien
		Et les éléments de l'événement « Journal » sont, dans l'ordre, le sonore « Direct B », le sonore « Relais »
		Et le stream « Relais » est en base, actif, et suit le feed « Relais »
		Et la fiche de l'événement montre les éléments « Direct B », « Relais »

	Scénario: Un même feed ajouté deux fois ne crée qu'un stream, et un feed effacé entre-temps est oublié
		Étant donné les feeds « Relais », « https://flux.exemple/relais », « Ancien », « https://flux.exemple/ancien »
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre la fiche de l'événement « Journal »
		Et j'ajoute les feeds « Relais », « Ancien », « Relais »
		Et le feed « Ancien » est effacé de la base
		Et j'enregistre la fiche, puis je la rouvre
		Alors la fiche ne signale rien
		Et les éléments de l'événement « Journal » sont, dans l'ordre, le sonore « Relais », le sonore « Relais »
		Et 1 stream suit le feed « Relais »

	Scénario: Un feed effacé pendant son choix est oublié, et les boutons de ligne suivent l'ajout
		Étant donné les feeds « Relais », « https://flux.exemple/relais », « Ancien », « https://flux.exemple/ancien »
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre la fiche de l'événement « Matinale »
		Et je choisis l'élément n° 3 de l'événement
		Alors les boutons de ligne actifs de l'événement sont « ➖ Retirer l'élément », « ↥ Monter »
		Quand j'ajoute les feeds « Ancien », « Relais », en effaçant « Ancien » de la base pendant le choix
		Alors la fiche de l'événement montre les éléments « Habillage », « Passage pub », « Les Gaufres – Spot », « Relais »
		Et les boutons de ligne actifs de l'événement sont « ➖ Retirer l'élément », « ↥ Monter », « ↧ Descendre »

	Scénario: Renoncer au choix des feeds ne change rien
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre la fiche de l'événement « Journal »
		Et j'ajoute les feeds aucun
		Alors la fiche de l'événement montre les éléments aucun
		Et les boutons « Enregistrer » et « Annuler » de la fiche sont inactifs

	Scénario: Un jour de récurrence coché, « Début » et « Fin » ne montrent que l'heure
		https://github.com/dascritch/machincast/issues/535 : la date ne compte que pour l'occurrence unique ; celle d'un
		événement qui revient reste en base, telle quelle.

		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre la fiche de l'événement « Matinale »
		Alors « Début » et « Fin » de la fiche de l'événement montrent « 07:00 » et « 09:00 »
		Quand je saisis dans la fiche de l'événement :
			| champ | valeur |
			| Jours |        |
		Alors « Début » et « Fin » de la fiche de l'événement montrent « 19/10/2026 07:00 » et « 19/10/2026 09:00 »
		Quand je coche « samedi » dans la fiche de l'événement
		Alors « Début » et « Fin » de la fiche de l'événement montrent « 07:00 » et « 09:00 »

	Plan du scénario: Un jour de récurrence coché place la première occurrence au premier jour coché de sa semaine, s'il n'est pas passé
		https://github.com/dascritch/machincast/issues/606 : un événement posé depuis la grille le jeudi 22, coché le
		mercredi, commence le mercredi 21, avant le créneau cliqué, s'il est encore à venir ; un jour coché déjà passé
		renvoie à la semaine suivante. La fin suit le début, et toutes les sessions avec lui. Nous sommes le lundi 19 à
		15:30.

		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre la fiche de l'événement « Journal »
		Et je saisis dans la fiche de l'événement :
			| champ | valeur      |
			| Début | <début>     |
			| Fin   | <fin>       |
		Et je coche « <jour> » dans la fiche de l'événement
		Et j'enregistre la fiche
		Alors l'événement « Journal » a en base :
			| champ           | valeur        |
			| starts_at       | <premier>     |
			| ends_at         | <première fin> |
			| recurrence_days | ['<day>']     |

		Exemples:
			| début            | fin              | jour     | day       | premier                   | première fin              |
			| 21/10/2026 09:00 | 21/10/2026 09:30 | vendredi | friday    | 2026-10-23 09:00:00+02:00 | 2026-10-23 09:30:00+02:00 |
			| 22/10/2026 09:00 | 22/10/2026 09:30 | mercredi | wednesday | 2026-10-21 09:00:00+02:00 | 2026-10-21 09:30:00+02:00 |
			| 21/10/2026 09:00 | 21/10/2026 09:30 | lundi    | monday    | 2026-10-26 09:00:00+01:00 | 2026-10-26 09:30:00+01:00 |
			| 21/10/2026 20:00 | 21/10/2026 21:00 | lundi    | monday    | 2026-10-19 20:00:00+02:00 | 2026-10-19 21:00:00+02:00 |

	Plan du scénario: Les cases des jours suivent l'ordre de la semaine, du premier jour réglé
		https://github.com/dascritch/machincast/issues/762

		Étant donné la semaine commence le <premier>
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre la fiche de l'événement « Journal »
		Alors la fiche de l'événement présente les jours dans l'ordre « <ordre> »

		Exemples:
			| premier  | ordre                                                   |
			| lundi    | lundi mardi mercredi jeudi vendredi samedi dimanche     |
			| dimanche | dimanche lundi mardi mercredi jeudi vendredi samedi     |

	Plan du scénario: Un début déjà passé va au premier jour coché de sa semaine, qui commence au premier jour réglé
		https://github.com/dascritch/machincast/issues/762 : le mercredi 14, coché le dimanche, va au dimanche 18 dans une
		semaine du lundi au dimanche, au dimanche 11 dans une semaine du dimanche au samedi. Nous sommes le lundi 19.

		Étant donné la semaine commence le <premier>
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre la fiche de l'événement « Journal »
		Et je saisis dans la fiche de l'événement :
			| champ | valeur           |
			| Début | 14/10/2026 09:00 |
			| Fin   | 14/10/2026 09:30 |
		Et je coche « dimanche » dans la fiche de l'événement
		Et j'enregistre la fiche
		Alors l'événement « Journal » a en base :
			| champ           | valeur        |
			| starts_at       | <premier jour> |
			| recurrence_days | ['sunday']    |

		Exemples:
			| premier  | premier jour              |
			| lundi    | 2026-10-18 09:00:00+02:00 |
			| dimanche | 2026-10-11 09:00:00+02:00 |

	Scénario: Un événement qui revient finit à « 00:00 le lendemain », et même plus tard, jusqu'à 24 heures après son début
		https://github.com/dascritch/machincast/issues/671 : « Fin » ne montre que l'heure ; une heure de fin qui ne suit
		pas celle du début est celle du lendemain, et la fiche le dit à côté.

		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre la fiche de l'événement « Journal »
		Et je saisis dans la fiche de l'événement :
			| champ | valeur           |
			| Début | 21/10/2026 22:00 |
			| Fin   | 21/10/2026 23:00 |
		Et je coche « mercredi » dans la fiche de l'événement
		Alors la fin de la fiche de l'événement n'est pas le lendemain
		Quand je règle l'heure de fin de la fiche de l'événement à « 00:00 »
		Alors « Début » et « Fin » de la fiche de l'événement montrent « 22:00 » et « 00:00 »
		Et la fin de la fiche de l'événement est « le lendemain »
		Quand j'enregistre la fiche
		Alors l'événement « Journal » a en base :
			| champ     | valeur                    |
			| starts_at | 2026-10-21 22:00:00+02:00 |
			| ends_at   | 2026-10-22 00:00:00+02:00 |
		Quand j'ouvre la fiche de l'événement « Journal »
		Alors la fin de la fiche de l'événement est « le lendemain »
		Quand je règle l'heure de fin de la fiche de l'événement à « 21:30 »
		Alors la fin de la fiche de l'événement est « le lendemain »
		Quand je règle l'heure de fin de la fiche de l'événement à « 23:30 »
		Alors la fin de la fiche de l'événement n'est pas le lendemain

	Scénario: Un jour de récurrence déjà celui de la première occurrence la laisse en place
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre la fiche de l'événement « Journal »
		Et je coche « mercredi » dans la fiche de l'événement
		Et je coche « vendredi » dans la fiche de l'événement
		Et j'enregistre la fiche
		Alors l'événement « Journal » a en base :
			| champ           | valeur                    |
			| starts_at       | 2026-10-21 09:00:00+02:00 |
			| recurrence_days | ['wednesday', 'friday']   |

	Scénario: Un événement qui revient ne bouge pas à son ouverture
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre la fiche de l'événement « Matinale »
		Alors les boutons « Enregistrer » et « Annuler » de la fiche sont inactifs

	Scénario: Une occurrence unique montre la date et l'heure de son début et de sa fin
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre la fiche de l'événement « Journal »
		Alors « Début » et « Fin » de la fiche de l'événement montrent « 21/10/2026 09:00 » et « 21/10/2026 09:30 »

	Plan du scénario: Toute modification rend « Enregistrer » et « Annuler » actifs
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre la fiche de l'événement « Matinale »
		Et <modification>
		Alors les boutons « Enregistrer » et « Annuler » de la fiche sont actifs

		Exemples:
			| modification                                                |
			| je saisis le nom interne « Autre »                          |
			| je saisis le nom public « Autre »                           |
			| je choisis le masquage « masqué par le nom public de l'événement » |
			| je choisis la priorité « spécial »                          |
			| je saisis la fin « 19/10/2026 10:00 » dans la fiche de l'événement |
			| je décoche « Fin » dans la fiche de l'événement             |
			| je décoche « mardi » dans la fiche de l'événement           |
			| j'ajoute les séquences « Passage pub »                      |
			| je retire les éléments « Habillage »                        |

	Scénario: Le détail d'une séquence donne son nombre d'éléments
		Étant donné la séquence « Générique », sans nom public, avec le sonore « Jingle fin »
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre la fiche de l'événement « Continue »
		Et j'ajoute les séquences « Générique », « Passage pub »
		Alors la fiche de l'événement montre les éléments :
			| Genre    | Élément     | Détail       |
			| banque   | Habillage   | ordre descendant du tableau des sonores |
			| séquence | Générique   | 1 élément    |
			| séquence | Passage pub | 3 éléments   |

	Scénario: Renoncer au choix des séquences ne change rien
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre la fiche de l'événement « Matinale »
		Et j'ajoute les séquences aucun
		Alors les boutons « Enregistrer » et « Annuler » de la fiche sont inactifs

	Scénario: Une séquence effacée de la base pendant la modification est oubliée à l'enregistrement
		Étant donné la séquence « Ouverture », sans nom public, avec le sonore « Jingle début »
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre la fiche de l'événement « Continue »
		Et j'ajoute les séquences « Ouverture »
		Et la séquence « Ouverture » est effacée de la base
		Et j'enregistre la fiche, puis je la rouvre
		Alors la fiche ne signale rien
		Et les éléments de l'événement « Continue » sont, dans l'ordre, la banque « Habillage »

	# ─── Boutons d'ajout (https://github.com/dascritch/machincast/issues/737) ───

	Scénario: Un bouton d'ajout ne se montre que s'il y a de quoi ajouter
		Sans feed en base, « Ajouter des feeds… » n'aurait rien à proposer : il est caché.
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre la fiche de l'événement « Matinale »
		Alors les boutons d'ajout de la fiche de l'événement sont « ➕ Ajouter des sonores… », « ➕ Ajouter des banques… », « ➕ Ajouter des séquences… »

	Scénario: Un bouton d'ajout caché revient dès qu'il y a de quoi ajouter
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre la fiche de l'événement « Matinale »
		Et un autre poste ajoute le feed « Studio mobile » « https://flux.exemple/direct »
		Et j'appuie sur « F5 »
		Alors les boutons d'ajout de la fiche de l'événement sont « ➕ Ajouter des sonores… », « ➕ Ajouter des banques… », « ➕ Ajouter des séquences… », « ➕ Ajouter des feeds… »

	Scénario: Un bouton d'ajout se cache quand il n'y a plus rien à ajouter
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre la fiche de l'événement « Continue »
		Et un autre poste supprime la séquence « Passage pub »
		Et j'appuie sur « F5 »
		Alors les boutons d'ajout de la fiche de l'événement sont « ➕ Ajouter des sonores… », « ➕ Ajouter des banques… »

	# ─── Banque « ne pas répéter » ─────────────────────────────

	Plan du scénario: Une banque « ne pas répéter » appelée juste après elle-même est signalée, en tenant compte de la boucle et des séquences
		Étant donné la séquence « Pub d'abord », sans nom public, avec la banque « Publicité », le sonore « Jingle fin »
		Et la séquence « Pub ensuite », sans nom public, avec le sonore « Jingle début », la banque « Publicité »
		Et les événements :
			| name  | public_name | priority | starts_at        | ends_at | days |
			| Essai |             | special  | 2026-11-02 10:00 | <fin>   |      |
		Et l'événement « Essai » joue <éléments>
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre la fiche de l'événement « Essai »
		Alors la fiche de l'événement avertit <avertissement>

		Exemples:
			| fin              | éléments                                                                 | avertissement |
			|                  | la banque « Publicité », la banque « Publicité »                          | « Ligne 2 : la banque « Publicité » vient de passer, et ne passe jamais deux fois de suite : cet appel sera sauté. » |
			| 2026-11-02 11:00 | la banque « Publicité », le sonore « Spot », la banque « Publicité »     | « Ligne 1 : la banque « Publicité » vient de passer, et ne passe jamais deux fois de suite : cet appel sera sauté. » |
			|                  | la banque « Publicité », le sonore « Spot », la banque « Publicité »     | de rien |
			| 2026-11-02 11:00 | la banque « Habillage », la banque « Habillage »                          | de rien |
			| 2026-11-02 11:00 | la banque « Publicité », la séquence « Pub d'abord »                      | « Ligne 2 : la séquence « Pub d'abord » commence par la banque « Publicité », qui vient de passer, et ne passe jamais deux fois de suite : cet appel sera sauté. » |
			| 2026-11-02 11:00 | la séquence « Pub ensuite », la banque « Publicité »                      | « Ligne 2 : la banque « Publicité » vient de passer, et ne passe jamais deux fois de suite : cet appel sera sauté. » |
			| 2026-11-02 11:00 | la séquence « Pub d'abord », la séquence « Pub d'abord »                  | de rien |
			| 2026-11-02 11:00 | la banque « Publicité », la séquence « Passage pub »                      | de rien |

	Scénario: L'avertissement suit la priorité et la fin, qui décident de la boucle, et n'empêche pas d'enregistrer
		Étant donné les événements :
			| name  | public_name | priority | starts_at        | ends_at          | days |
			| Essai |             | special  | 2026-11-02 10:00 | 2026-11-02 11:00 |      |
		Et l'événement « Essai » joue la banque « Publicité », le sonore « Spot », la banque « Publicité »
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre la fiche de l'événement « Essai »
		Et je décoche « Fin » dans la fiche de l'événement
		Alors la fiche de l'événement n'avertit de rien
		Quand je saisis dans la fiche de l'événement :
			| champ    | valeur      |
			| Priorité | fil musical |
		Alors la fiche de l'événement avertit « Ligne 1 : la banque « Publicité » vient de passer, et ne passe jamais deux fois de suite : cet appel sera sauté. »
		Quand j'enregistre la fiche, puis je la rouvre
		Alors la fiche ne signale rien
		Et l'événement « Essai » a en base :
			| champ    | valeur                 |
			| priority | background_programming |
			| ends_at  | None                   |

	Scénario: Une banque marquée « ne pas répéter » pendant la modification est signalée dès son ajout
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre la fiche de l'événement « Matinale »
		Et la banque « Habillage » est marquée « ne pas répéter » en base
		Et j'ajoute les banques « Habillage »
		Alors la fiche de l'événement avertit « Ligne 1 : la banque « Habillage » vient de passer, et ne passe jamais deux fois de suite : cet appel sera sauté. »

	# ─── Liens vers les autres fiches ──────────────────────────

	Scénario: Ouvrir un élément ouvre sa fiche
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre la fiche de l'événement « Matinale »
		Et j'ouvre l'élément « Passage pub » de l'événement
		Alors l'onglet ouvert est « Séquence : Passage pub »
		Quand j'ouvre l'onglet « Événement : Matinale »
		Et j'ouvre l'élément « Habillage » de l'événement
		Alors l'onglet ouvert est « Banque : Habillage »
		Quand j'ouvre l'onglet « Événement : Matinale »
		Et j'ouvre l'élément « Les Gaufres – Spot » de l'événement
		Alors l'onglet ouvert est « Sonore : Spot »
