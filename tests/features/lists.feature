# language: fr
Fonctionnalité: Listes filtrables des sonores, des banques, des séquences et des événements
	En tant que programmateur de l'antenne,
	je veux une liste filtrable pour chaque type d'élément,
	afin que j'accède rapidement à l'écran de détail voulu.

	https://github.com/dascritch/machincast/issues/26, spec § 8.2. La fenêtre de l'interface a un onglet par écran :
	l'onglet Antenne, ouvert par défaut, puis une liste par type d'élément. Les listes se lisent dans la base de test,
	avec le rôle de l'interface ; la fenêtre s'affiche hors de l'écran du poste.

	Contexte:
		Étant donné le poste à l'heure de Paris
		Et l'horloge de l'interface au « 2026-10-16 20:00:30 »

	# ─── Onglets ───────────────────────────────────────────────

	Scénario: La fenêtre s'ouvre sur l'onglet Antenne, suivi d'un onglet par liste
		Étant donné la grille a un événement borné
		Quand la fenêtre de l'interface s'ouvre
		Alors la fenêtre a les onglets « Antenne », « Calendrier », « Événements », « Séquences », « Banques », « Incidents »
		Et l'onglet ouvert est « Antenne »
		Et l'onglet « Antenne » montre l'écran par défaut

	# ─── Contenu des listes ────────────────────────────────────

	Scénario: La liste des sonores
		Étant donné les sonores :
			| artist      | title         | type   | state    | duration | location                    |
			| Les Gaufres | Café à minuit | file   | active   | 214      | /srv/musique/cafe.flac      |
			|             | Jingle        | file   | preview  |          | /srv/habillage/jingle.flac  |
			| Aube        | Matin clair   | file   | disabled | 3725     | /srv/musique/matin.flac     |
			|             | Direct studio | stream | active   |          | https://flux.exemple/direct |
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre l'onglet « Sonores »
		Alors la liste montre :
			| ⚠️ | Artiste     | Titre         | Type    | État      | Durée    | Emplacement                 |
			|    | Aube        | Matin clair   | fichier | désactivé | 1:02:05  | /srv/musique/matin.flac     |
			|    | Les Gaufres | Café à minuit | fichier | actif     | 3:34     | /srv/musique/cafe.flac      |
			|    |             | Direct studio | stream  | actif     | inconnue | https://flux.exemple/direct |
			|    |             | Jingle        | fichier | aperçu    |          | /srv/habillage/jingle.flac  |
		Et le compte de la liste est « 4 sonores »

	Scénario: Un sonore hors des durées d'une banque n'est pas signalé dans la liste des sonores
		https://github.com/dascritch/machincast/issues/210 : les durées d'une banque ne concernent que ses sonores ; seule
		la fiche de la banque, et la fiche du sonore parmi ses relations, le signalent.

		Étant donné les sonores :
			| artist      | title         | type | state  | duration | location               |
			| Les Gaufres | Café à minuit | file | active | 214      | /srv/musique/cafe.flac |
			|             | Spot          | file | active | 30       | /srv/pubs/spot.flac    |
		Et la banque « Chansons », aléatoire, sans nom public, avec « Café à minuit », « Spot »
		Et la banque « Chansons » veut des sonores de 2:00 à 6:00
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre l'onglet « Sonores »
		Alors la liste montre :
			| ⚠️ | Artiste     | Titre         | Type    | État  | Durée | Emplacement            |
			|    | Les Gaufres | Café à minuit | fichier | actif | 3:34  | /srv/musique/cafe.flac |
			|    |             | Spot          | fichier | actif | 0:30  | /srv/pubs/spot.flac    |
		Et le compte de la liste est « 2 sonores »
		Et la liste marque en anomalie les lignes et infobulles :
			| ligne | infobulle |

	Scénario: La liste des banques
		Étant donné les sonores :
			| artist | title | type | state  | duration | location     |
			|        | j1    | file | active | 8        | /srv/j1.flac |
			|        | j2    | file | active | 8        | /srv/j2.flac |
		Et la banque « Jingles », séquentielle, de nom public « Radio Thune », marquée « ne pas répéter », avec « j1 », « j2 »
		Et la banque « Tubes », aléatoire, sans nom public, avec « j1 »
		Et les répertoires « /srv/jingles/hiver », « /srv/jingles/automne » de la banque « Jingles »
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre l'onglet « Banques »
		Alors la liste montre :
			| ⚠️ | Nom     | Nom public  | Mode         | Ne pas répéter | Répertoire           |
			|    | Jingles | Radio Thune | ordre descendant du tableau des sonores | oui            | /srv/jingles/automne |
			|    | Tubes   |             | aléatoire    | non            |                      |
		Et le compte de la liste est « 2 banques »

	Scénario: La liste des séquences
		Étant donné les sonores :
			| artist | title | type | state  | duration | location     |
			|        | j1    | file | active | 8        | /srv/j1.flac |
		Et la banque « Tubes », aléatoire, sans nom public, avec « j1 »
		Et la séquence « Passage pub », de nom public « Vous écoutez Radio Thune », avec le sonore « j1 », la banque « Tubes »
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre l'onglet « Séquences »
		Alors la liste montre :
			| ⚠️ | Nom         | Nom public               | Anomalie |
			|    | Passage pub | Vous écoutez Radio Thune |          |
		Et le compte de la liste est « 1 séquence »

	Scénario: Une séquence vide est signalée en anomalie dans la liste
		https://github.com/dascritch/machincast/issues/138 : une séquence vide s'enregistre, pour être complétée plus tard.

		Étant donné les sonores :
			| artist | title | type | state  | duration | location     |
			|        | j1    | file | active | 8        | /srv/j1.flac |
		Et la séquence « Passage pub », sans nom public, avec le sonore « j1 »
		Et la séquence « Brouillon », sans nom public, avec rien
		Et la séquence « Habillage », sans nom public, avec rien
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre l'onglet « Séquences »
		Alors la liste montre :
			| ⚠️ | Nom         | Nom public | Anomalie      |
			| ⚠️ | Brouillon   |            | séquence vide |
			| ⚠️ | Habillage   |            | séquence vide |
			|    | Passage pub |            |               |
		Et le compte de la liste est « 3 séquences, dont 2 en anomalie »
		Et la liste marque en anomalie les lignes « Brouillon », « Habillage », avec l'infobulle « Séquence vide : elle ne joue rien, et un événement qui l'appelle passe à son élément suivant. »
		Quand je tape « vide » dans le filtre de la liste
		Alors le compte de la liste est « 2 séquences sur 3, dont 2 en anomalie »
		Quand je tape « pub » dans le filtre de la liste
		Alors le compte de la liste est « 1 séquence sur 3 »
		Quand je tape « brouillon » dans le filtre de la liste
		Alors le compte de la liste est « 1 séquence sur 3, dont 1 en anomalie »

	Scénario: La liste des événements, du plus prioritaire au moins prioritaire
		Un événement récurrent n'a que l'heure de son début et de sa fin (https://github.com/dascritch/machincast/issues/668).
		Étant donné les événements :
			| name      | public_name     | priority               | starts_at        | ends_at          | days                      |
			| Continue  |                 | background_programming |                  |                  |                           |
			| Magazine  | Le magazine     | show                   | 2026-10-12 20:00 | 2026-10-12 21:00 | monday, wednesday, friday |
			| Élections | Soirée élection | special                | 2026-10-18 20:00 |                  |                           |
			| Secours   |                 | fallback               |                  |                  |                           |
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre l'onglet « Événements »
		Alors la liste montre :
			| ⚠️ | Nom       | Nom public      | Priorité    | Début            | Fin              | Récurrence                | Prochaine diffusion | Anomalie       |
			| ⚠️ | Élections | Soirée élection | spécial     | 2026-10-18 20:00 |                  |                           | 2026-10-18 20:00 | événement vide |
			| ⚠️ | Magazine  | Le magazine     | émission    | 20:00            | 21:00            | lundi, mercredi, vendredi | à l'antenne | événement vide |
			| ⚠️ | Continue  |                 | fil musical |                  |                  |                           | 2026-10-16 21:00 | événement vide |
			| ⚠️ | Secours   |                 | secours     |                  |                  |                           |  | événement vide |
		Et le compte de la liste est « 4 événements, dont 4 en anomalie »

	Plan du scénario: La récurrence d'un événement se lit dans l'ordre de la semaine, du premier jour réglé
		https://github.com/dascritch/machincast/issues/762

		Étant donné la semaine commence le <premier>
		Et les événements :
			| name     | public_name | priority | starts_at        | ends_at          | days           |
			| Week-end |             | show     | 2026-10-12 20:00 | 2026-10-12 21:00 | sunday, monday |
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre l'onglet « Événements »
		Alors la ligne « Week-end » de la liste montre « <récurrence> » dans la colonne « Récurrence »

		Exemples:
			| premier  | récurrence     |
			| lundi    | lundi, dimanche |
			| dimanche | dimanche, lundi |

	Scénario: Un événement vide est signalé en anomalie dans la liste, avec ce que fait la diffusion selon sa priorité
		https://github.com/dascritch/machincast/issues/140 : un événement vide s'enregistre, pour être complété plus tard.

		Étant donné les sonores :
			| artist | title | type | state  | duration | location     |
			|        | j1    | file | active | 8        | /srv/j1.flac |
		Et les événements :
			| name      | public_name | priority               | starts_at        | ends_at          | days |
			| Continue  |             | background_programming |                  |                  |      |
			| Nuit      |             | background_programming | 2026-10-12 00:00 | 2026-10-12 06:00 |      |
			| Magazine  |             | show                   | 2026-10-12 20:00 | 2026-10-12 21:00 |      |
			| Élections |             | special                | 2026-10-18 20:00 |                  |      |
			| Secours   |             | fallback               |                  |                  |      |
		Et l'événement « Continue » joue le sonore « j1 »
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre l'onglet « Événements »
		Alors le compte de la liste est « 5 événements, dont 4 en anomalie »
		Et la liste marque en anomalie les lignes et infobulles :
			| ligne     | infobulle |
			| Élections | Événement vide : il ne joue rien, et l'événement de priorité inférieure prend le relais pendant sa plage. |
			| Magazine  | Événement vide : il ne joue rien, et l'événement de priorité inférieure prend le relais pendant sa plage. |
			| Nuit      | Événement vide : il ne joue rien, et la diffusion se tait, avec une alerte, quand il est à l'antenne. |
			| Secours   | Événement vide : il ne joue rien, et l'événement de priorité inférieure remplace le stream tombé. |

	Scénario: Un secours qui fait appel à un flux externe est signalé en anomalie dans la liste
		https://github.com/dascritch/machincast/issues/403 : directement, par une banque ou par une séquence ; un
		autre événement peut jouer un stream.

		Étant donné les sonores :
			| artist | title       | type   | state  | duration | location                    |
			|        | j1          | file   | active | 8        | /srv/j1.flac                |
			|        | Radio Thune | stream | active |          | https://flux.exemple/direct |
		Et la banque « Relais », séquentielle, sans nom public, avec « Radio Thune »
		Et les événements :
			| name     | public_name | priority | starts_at        | ends_at          | days |
			| Continue |             | background_programming |                  |                  |      |
			| Direct   |             | show     | 2026-10-12 20:00 | 2026-10-12 21:00 |      |
			| Panne    |             | fallback |                  |                  |      |
			| Relève   |             | fallback |                  |                  |      |
			| Attente  |             | fallback |                  |                  |      |
		Et l'événement « Direct » joue le sonore « Radio Thune »
		Et l'événement « Panne » joue le sonore « Radio Thune »
		Et l'événement « Relève » joue la banque « Relais »
		Et l'événement « Attente » joue le sonore « j1 »
		Et l'événement « Continue » joue le sonore « j1 »
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre l'onglet « Événements »
		Alors le compte de la liste est « 5 événements, dont 2 en anomalie »
		Et la liste marque en anomalie les lignes et infobulles :
			| ligne  | infobulle |
			| Panne  | Un secours qui fait appel à un flux externe n'est pas recommandé : une perte du réseau le ferait taire, comme le flux qu'il secourt. |
			| Relève | Un secours qui fait appel à un flux externe n'est pas recommandé : une perte du réseau le ferait taire, comme le flux qu'il secourt. |

	Scénario: Une émission vide qui prête son nom au fil musical n'est pas en anomalie
		https://github.com/dascritch/machincast/issues/399 : sans liste, elle prête son nom pendant toute sa plage.

		Étant donné les sonores :
			| artist | title | type | state  | duration | location     |
			|        | j1    | file | active | 8        | /srv/j1.flac |
		Et les événements :
			| name     | public_name | priority               | starts_at        | ends_at          | days |
			| Continue |             | background_programming |                  |                  |      |
			| Magazine | Le magazine | show                   | 2026-10-12 20:00 | 2026-10-12 21:00 |      |
		Et l'événement « Continue » joue le sonore « j1 »
		Et l'événement « Magazine » prête, à la fin de sa liste, son nom au fil musical
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre l'onglet « Événements »
		Alors le compte de la liste est « 2 événements »

	# ─── Colonne d'anomalie (https://github.com/dascritch/machincast/issues/327) ───

	Plan du scénario: La liste des <onglet> a, tout à gauche, la colonne d'anomalie
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre l'onglet « <onglet> »
		Alors la première colonne de la liste est « ⚠️ », avec l'infobulle « Anomalie : la ligne a un problème, que dit son infobulle »

		Exemples:
			| onglet     |
			| Événements |
			| Séquences  |
			| Banques    |
			| Sonores    |

	Scénario: La liste des feeds n'a pas de colonne d'anomalie
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre l'onglet « Feeds »
		Alors la liste n'a pas de colonne « ⚠️ »

	Scénario: Une banque sans sonore actif, ou avec un sonore erroné ou non supporté, est signalée en anomalie dans la liste
		Étant donné les sonores :
			| artist | title | type | state       | duration | location     |
			|        | j1    | file | active      | 8        | /srv/j1.flac |
			|        | j2    | file | disabled    | 8        | /srv/j2.flac |
			|        | j3    | file | preview     | 8        | /srv/j3.flac |
			|        | j4    | file | corrupt     | 8        | /srv/j4.flac |
			|        | j5    | file | unsupported | 8        | /srv/j5.png  |
		Et la banque « Jingles », séquentielle, sans nom public, avec « j1 », « j2 »
		Et la banque « Archives », séquentielle, sans nom public, avec « j2 », « j3 »
		Et la banque « Nouveautés », aléatoire, sans nom public, avec rien
		Et la banque « Pubs », aléatoire, sans nom public, avec « j1 », « j4 »
		Et la banque « Spots », aléatoire, sans nom public, avec « j1 », « j4 », « j5 »
		Et la banque « Trous », aléatoire, sans nom public, avec « j4 »
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre l'onglet « Banques »
		Alors le compte de la liste est « 6 banques, dont 5 en anomalie »
		Et la liste marque en anomalie les lignes et infobulles :
			| ligne      | infobulle |
			| Archives   | Banque sans sonore actif : elle ne fournit rien, et l'élément qui l'appelle passe à son élément suivant. |
			| Nouveautés | Banque sans sonore actif : elle ne fournit rien, et l'élément qui l'appelle passe à son élément suivant. |
			| Pubs       | Banque avec 1 sonore erroné ou non supporté : la diffusion ne le joue pas. |
			| Spots      | Banque avec 2 sonores erronés ou non supportés : la diffusion ne les joue pas. |
			| Trous      | Banque sans sonore actif : elle ne fournit rien, et l'élément qui l'appelle passe à son élément suivant. |

	Scénario: Un sonore erroné ou non supporté est signalé en anomalie dans la liste ; désactivé, expiré ou en aperçu, non
		Étant donné les sonores :
			| artist | title     | type | state       | duration | location            |
			|        | Abîmé     | file | corrupt     | 8        | /srv/abime.flac     |
			|        | Actif     | file | active      | 8        | /srv/actif.flac     |
			|        | Aperçu    | file | preview     | 8        | /srv/apercu.flac    |
			|        | Désactivé | file | disabled    | 8        | /srv/desactive.flac |
			|        | Expiré    | file | expired     | 8        | /srv/expire.flac    |
			|        | Image     | file | unsupported | 8        | /srv/image.png      |
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre l'onglet « Sonores »
		Alors le compte de la liste est « 6 sonores, dont 2 en anomalie »
		Et la liste marque en anomalie les lignes et infobulles :
			| ligne | infobulle |
			| Abîmé | Sonore erroné : son fichier est illisible ou endommagé, et la diffusion ne le joue pas. |
			| Image | Sonore non supporté : son fichier n'est pas un son lisible, et la diffusion ne le joue pas. |

	Scénario: La colonne d'anomalie trie les lignes en anomalie ensemble
		Étant donné les sonores :
			| artist | title | type | state  | duration | location     |
			|        | j1    | file | active | 8        | /srv/j1.flac |
		Et la séquence « Passage pub », sans nom public, avec le sonore « j1 »
		Et la séquence « Brouillon », sans nom public, avec rien
		Et la séquence « Zapping », sans nom public, avec rien
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre l'onglet « Séquences »
		Et je clique sur le titre de la colonne « ⚠️ »
		Alors la colonne « Nom » de la liste montre « Passage pub », « Brouillon », « Zapping »
		Quand je clique sur le titre de la colonne « ⚠️ »
		Alors la colonne « Nom » de la liste montre « Brouillon », « Zapping », « Passage pub »

	Scénario: Une liste se relit chaque fois que son onglet s'ouvre
		Étant donné les sonores :
			| artist | title | type | state  | duration | location     |
			|        | j1    | file | active | 8        | /srv/j1.flac |
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre l'onglet « Sonores »
		Et le sonore « j2 » est ajouté en base
		Et j'ouvre l'onglet « Antenne »
		Et j'ouvre l'onglet « Sonores »
		Alors le compte de la liste est « 2 sonores »

	Scénario: Une liste vide le dit
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre l'onglet « Séquences »
		Alors le compte de la liste est « aucune séquence »

	# ─── Filtre ─────────────────────────────────────────────────

	Plan du scénario: Le filtre garde les lignes qui contiennent le texte, dans n'importe quelle colonne, sans tenir compte des majuscules ni des accents
		Étant donné les sonores :
			| artist      | title         | type   | state  | duration | location                    |
			| Les Gaufres | Café à minuit | file   | active | 214      | /srv/musique/minuit.flac    |
			| Zélie       | Été indien    | file   | active | 180      | /srv/musique/indien.flac    |
			|             | Direct studio | stream | active |          | https://flux.exemple/direct |
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre l'onglet « Sonores »
		Et je tape « <filtre> » dans le filtre de la liste
		Alors la liste montre les titres <titres>
		Et le compte de la liste est « <compte> »

		Exemples:
			| filtre  | titres                                     | compte          |
			| gauf    | « Café à minuit »                          | 1 sonore sur 3  |
			| CAFE    | « Café à minuit »                          | 1 sonore sur 3  |
			| ete     | « Été indien »                             | 1 sonore sur 3  |
			| ZÉLIE   | « Été indien »                             | 1 sonore sur 3  |
			| les gauf | « Café à minuit »                         | 1 sonore sur 3  |
			| stream  | « Direct studio »                          | 1 sonore sur 3  |
			| /srv/   | « Café à minuit », « Été indien »          | 2 sonores sur 3 |
			| 3:3     | « Café à minuit »                          | 1 sonore sur 3  |
			| :       | « Café à minuit », « Été indien », « Direct studio » | 3 sonores sur 3 |
			| inconnue | « Direct studio »                         | 1 sonore sur 3  |
			| xyz     | aucun                                      | 0 sonore sur 3  |

	Plan du scénario: Le filtre trouve un sonore par son état, un audit demandé, et le signe d'une anomalie
		Étant donné les sonores :
			| artist | title | type | state   | duration | location            |
			|        | Abîmé | file | corrupt | 214      | /srv/musique/1.flac |
			|        | Essai | file | preview | 214      | /srv/musique/2.flac |
			|        | Revue | file | active  | 214      | /srv/musique/3.flac |
		Et l'audit du sonore « Revue » est demandé
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre l'onglet « Sonores »
		Et je tape « <filtre> » dans le filtre de la liste
		Alors la liste montre les titres <titres>

		Exemples:
			| filtre       | titres    |
			| ERRONE       | « Abîmé » |
			| ⚠️           | « Abîmé » |
			| aperçu       | « Essai » |
			| actif, audit | « Revue » |

	Scénario: Un clic sur le titre d'une colonne trie la liste
		Étant donné les sonores :
			| artist      | title         | type | state  | duration | location                 |
			| Les Gaufres | Café à minuit | file | active | 214      | /srv/musique/minuit.flac |
			| Aube        | Matin clair   | file | active | 200      | /srv/musique/matin.flac  |
			| Zébulon     | Avril         | file | active | 100      | /srv/musique/avril.flac  |
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre l'onglet « Sonores »
		Alors la liste montre les titres « Matin clair », « Café à minuit », « Avril »
		Quand je clique sur le titre de la colonne « Titre »
		Alors la liste montre les titres « Avril », « Café à minuit », « Matin clair »

	# ─── Pages de la liste des sonores (https://github.com/dascritch/machincast/issues/383) ───

	Scénario: La liste des sonores ne lit d'abord que sa première page, et la suite en descendant
		Étant donné 250 sonores sans artiste ni titre, de /srv/grande/1.flac à /srv/grande/250.flac
		Et les fiches chargent leurs tableaux par 100 lignes
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre l'onglet « Sonores »
		Alors la table de la liste a 100 lignes
		Et le compte de la liste est « 250 sonores »
		Quand je descends au bas de la table de la liste
		Alors la table de la liste a 200 lignes
		Quand je descends au bas de la table de la liste
		Alors la table de la liste a 250 lignes

	Scénario: Une recherche dans la liste des sonores ne lit que les cinq cents premiers, puis la suite en descendant
		https://github.com/dascritch/machincast/issues/857 : même quand les fiches chargent leurs tableaux par 2000 lignes,
		un filtre ne remplit pas la table de milliers de lignes d'un coup.

		Étant donné 1250 sonores sans artiste ni titre, de /srv/grande/1.flac à /srv/grande/1250.flac
		Et les fiches chargent leurs tableaux par 2000 lignes
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre l'onglet « Sonores »
		Alors la table de la liste a 1250 lignes
		Quand je tape « grande » dans le filtre de la liste
		Alors la table de la liste a 500 lignes
		Et le compte de la liste est « 1250 sonores sur 1250 »
		Quand je descends au bas de la table de la liste
		Alors la table de la liste a 1000 lignes
		Quand je descends au bas de la table de la liste
		Alors la table de la liste a 1250 lignes

	Scénario: Un sonore retiré par l'indexeur pendant la lecture ne fait sauter aucune ligne à la page suivante
		https://github.com/dascritch/machincast/issues/567 : la page suivante se lit après le dernier sonore montré,
		pas au rang qu'il avait ; par OFFSET, un sonore retiré avant lui faisait sauter le premier de la page suivante.
		Étant donné 1250 sonores sans artiste ni titre, de /srv/grande/1.flac à /srv/grande/1250.flac
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre l'onglet « Sonores »
		Et je tape « grande » dans le filtre de la liste
		Et je clique sur le titre de la colonne « État »
		Et le sonore « /srv/grande/50.flac » est supprimé hors de l'interface
		Et je descends au bas de la table de la liste
		Alors la table de la liste a 1000 lignes
		Et la table de la liste montre les sonores dans l'ordre, sans doublon ni trou

	Scénario: Le tri d'une colonne porte sur tous les sonores, pas seulement ceux déjà lus
		Étant donné 250 sonores sans artiste ni titre, de /srv/grande/1.flac à /srv/grande/250.flac
		Et les sonores :
			| artist  | title | type | state  | duration | location                |
			| Zébulon | Avril | file | active | 100      | /srv/musique/avril.flac |
		Et les fiches chargent leurs tableaux par 100 lignes
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre l'onglet « Sonores »
		Et je clique sur le titre de la colonne « Emplacement »
		Et je clique sur le titre de la colonne « Emplacement »
		Alors la première ligne de la liste a pour titre « Avril »
		Et la table de la liste a 100 lignes

	Scénario: Le filtre cherche parmi tous les sonores, sans tenir compte des accents, et le compte les dit tous
		Étant donné 250 sonores sans artiste ni titre, de /srv/grande/1.flac à /srv/grande/250.flac
		Et les sonores :
			| artist  | title | type | state   | duration | location                |
			| Zébulon | Avril | file | corrupt | 100      | /srv/musique/avril.flac |
		Et les fiches chargent leurs tableaux par 100 lignes
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre l'onglet « Sonores »
		Et je tape « zebu » dans le filtre de la liste
		Alors la liste montre les titres « Avril »
		Et le compte de la liste est « 1 sonore sur 251, dont 1 en anomalie »

	# ─── La liste des sonores est une recherche (https://github.com/dascritch/machincast/issues/1005) ───

	Scénario: La liste des sonores se lit hors du fil de l'interface, et se dit en cours quand elle dure
		Étant donné les sonores :
			| artist      | title         | type | state  | duration | location                 |
			| Les Gaufres | Café à minuit | file | active | 214      | /srv/musique/minuit.flac |
			| Aube        | Matin clair   | file | active | 200      | /srv/musique/matin.flac  |
		Quand la fenêtre de l'interface s'ouvre
		Et la base fait attendre les recherches
		Et j'ouvre l'onglet « Sonores »
		Alors le compte de la liste est « — »
		Et le compte de la liste devient « Recherche en cours… »
		Et la base a 1 recherche en cours
		Quand la base répond de nouveau
		Alors la liste montre les titres « Matin clair », « Café à minuit »
		Et le compte de la liste est « 2 sonores »

	Plan du scénario: Filtrer ou trier la liste des sonores arrête dans la base la lecture en cours, et n'en lance qu'une autre
		Étant donné les sonores :
			| artist      | title         | type | state  | duration | location                 |
			| Les Gaufres | Café à minuit | file | active | 214      | /srv/musique/minuit.flac |
			| Aube        | Matin clair   | file | active | 200      | /srv/musique/matin.flac  |
			| Zébulon     | Avril         | file | active | 100      | /srv/musique/avril.flac  |
		Quand la fenêtre de l'interface s'ouvre
		Et la base fait attendre les recherches
		Et j'ouvre l'onglet « Sonores »
		Alors la base a 1 recherche en cours
		Quand <changement>
		Alors la base a 1 recherche en cours, une autre que la précédente
		Quand la base répond de nouveau
		Alors la liste montre les titres <titres>

		Exemples:
			| changement                                       | titres                                    |
			| je tape « m » dans le filtre de la liste         | « Matin clair », « Café à minuit », « Avril » |
			| je clique sur le titre de la colonne « Titre »   | « Avril », « Café à minuit », « Matin clair » |

	Plan du scénario: Filtrer ou trier ramène au début de la liste des sonores
		Étant donné 250 sonores sans artiste ni titre, de /srv/grande/1.flac à /srv/grande/250.flac
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre l'onglet « Sonores »
		Et je descends au bas de la table de la liste
		Et <changement>
		Alors la table de la liste montre sa première ligne

		Exemples:
			| changement                                        |
			| je tape « grande » dans le filtre de la liste     |
			| je clique sur le titre de la colonne « Durée »    |

	Scénario: La liste des sonores fermée arrête sa lecture dans la base
		Quand la fenêtre de l'interface s'ouvre
		Et la base fait attendre les recherches
		Et j'ouvre l'onglet « Sonores »
		Alors la base a 1 recherche en cours
		Quand je ferme l'onglet « Sonores »
		Alors la base a 0 recherche en cours

	Scénario: Une base qui ne répond pas laisse la liste des sonores telle qu'elle était, et le dit
		Étant donné les sonores :
			| artist | title  | type | state  | duration | location         |
			|        | Jingle | file | active | 8        | /srv/jingle.flac |
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre l'onglet « Sonores »
		Alors la liste montre les titres « Jingle »
		Quand la base refuse les recherches
		Et je tape « abc » dans le filtre de la liste
		Alors le compte de la liste commence par « Recherche impossible : »
		Et la liste montre les titres « Jingle »

	Scénario: Relue sans changement, la liste des sonores garde les lignes sélectionnées
		Étant donné les sonores :
			| artist | title | type | state  | duration | location     |
			| A      | j1    | file | active | 8        | /srv/j1.flac |
			| B      | j2    | file | active | 8        | /srv/j2.flac |
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre l'onglet « Sonores »
		Et je sélectionne toutes les lignes de la liste
		Et j'appuie sur « F5 »
		Alors 2 lignes de la liste sont sélectionnées

	# ─── Chaque liste est une recherche (https://github.com/dascritch/machincast/issues/1009) ───

	Plan du scénario: La liste des <onglet> se lit hors du fil de l'interface, et se dit en cours quand elle dure
		Étant donné un élément de chaque genre
		Quand la fenêtre de l'interface s'ouvre
		Et la base fait attendre les recherches
		Et j'ouvre l'onglet « <onglet> »
		Alors le compte de la liste est « — »
		Et le compte de la liste devient « Recherche en cours… »
		Et la base a 1 recherche en cours
		Quand la base répond de nouveau
		Alors le compte de la liste est « <compte> »

		Exemples:
			| onglet     | compte      |
			| Événements | 1 événement |
			| Séquences  | 1 séquence  |
			| Banques    | 1 banque    |

	Plan du scénario: Filtrer ou trier la liste des <onglet> arrête dans la base la lecture en cours, et n'en lance qu'une autre
		Étant donné un élément de chaque genre
		Quand la fenêtre de l'interface s'ouvre
		Et la base fait attendre les recherches
		Et j'ouvre l'onglet « <onglet> »
		Alors la base a 1 recherche en cours
		Quand <changement>
		Alors la base a 1 recherche en cours, une autre que la précédente

		Exemples:
			| onglet     | changement                                   |
			| Événements | je tape « m » dans le filtre de la liste     |
			| Événements | je clique sur le titre de la colonne « Nom » |
			| Séquences  | je tape « m » dans le filtre de la liste     |
			| Séquences  | je clique sur le titre de la colonne « Nom » |
			| Banques    | je tape « m » dans le filtre de la liste     |
			| Banques    | je clique sur le titre de la colonne « Nom » |

	Plan du scénario: La liste des <onglet> ne lit d'abord que sa première page, et la suite en descendant
		Étant donné 250 <éléments>, de « Élément 001 » à « Élément 250 »
		Et les fiches chargent leurs tableaux par 100 lignes
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre l'onglet « <onglet> »
		Alors la table de la liste a 100 lignes
		Et le compte de la liste est « 250 <éléments>, dont 250 en anomalie »
		Quand je descends au bas de la table de la liste
		Alors la table de la liste a 200 lignes
		Quand je descends au bas de la table de la liste
		Alors la table de la liste a 250 lignes

		Exemples:
			| onglet     | éléments   |
			| Événements | événements |
			| Séquences  | séquences  |
			| Banques    | banques    |

	Scénario: Une liste ne dit qu'elle est vide, et n'invite à créer, qu'une fois lue
		https://github.com/dascritch/machincast/issues/882 : tant que la base cherche, rien ne dit que la liste est vide.

		Quand la fenêtre de l'interface s'ouvre
		Et la base fait attendre les recherches
		Et j'ouvre l'onglet « Séquences »
		Alors le compte de la liste devient « Recherche en cours… »
		Et la liste n'invite pas à créer un premier élément
		Quand la base répond de nouveau
		Alors la liste invite à créer un premier élément

	Plan du scénario: Une base qui ne répond pas laisse la liste des <onglet> telle qu'elle était, et le dit
		Étant donné un élément de chaque genre
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre l'onglet « <onglet> »
		Alors la table de la liste a 1 lignes
		Quand la base refuse les recherches
		Et je tape « abc » dans le filtre de la liste
		Alors le compte de la liste commence par « Recherche impossible : »
		Et la table de la liste a 1 lignes

		Exemples:
			| onglet     |
			| Événements |
			| Séquences  |
			| Banques    |
			| Feeds      |

	Scénario: La fenêtre fermée arrête dans la base la lecture d'une liste
		Étant donné un élément de chaque genre
		Quand la fenêtre de l'interface s'ouvre
		Et la base fait attendre les recherches
		Et j'ouvre l'onglet « Banques »
		Alors la base a 1 recherche en cours
		Quand la fenêtre de l'interface se ferme
		Alors la base a 0 recherche en cours

	Scénario: La prochaine diffusion se calcule une fois par lecture de la liste des événements, pas à chaque lettre du filtre
		Étant donné les événements :
			| name     | public_name | priority | starts_at        | ends_at          | days   |
			| Magazine |             | show     | 2026-10-12 20:00 | 2026-10-12 21:00 | monday |
			| Matinale |             | show     | 2026-10-12 07:00 | 2026-10-12 09:00 | monday |
		Quand la fenêtre de l'interface s'ouvre
		Et je compte les calculs de la prochaine diffusion
		Et j'ouvre l'onglet « Événements »
		Et je tape « m » dans le filtre de la liste
		Et je tape « magazine » dans le filtre de la liste
		Et je clique sur le titre de la colonne « Prochaine diffusion »
		Alors la prochaine diffusion s'est calculée 1 fois
		Et la ligne « Magazine » de la liste montre « 2026-10-19 20:00 » dans la colonne « Prochaine diffusion »
		Quand j'appuie sur « F5 »
		Alors la prochaine diffusion s'est calculée 2 fois

	Plan du scénario: Le filtre trouve une banque par tout ce que montre sa ligne
		Étant donné les sonores :
			| artist | title | type | state  | duration | location     |
			|        | j1    | file | active | 8        | /srv/j1.flac |
		Et la banque « Automne », aléatoire, sans nom public, avec « j1 »
		Et la banque « Jingles », séquentielle, de nom public « Radio Thune », marquée « ne pas répéter », avec « j1 »
		Et la banque « Projets d'été », aléatoire, sans nom public, avec rien
		Et les répertoires « /srv/hiver », « /srv/habillage » de la banque « Jingles »
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre l'onglet « Banques »
		Et je tape « <filtre> » dans le filtre de la liste
		Alors la colonne « Nom » de la liste montre <noms>
		Et le compte de la liste est « <compte> »

		Exemples:
			| filtre        | noms                         | compte                              |
			| ETE           | « Projets d'été »            | 1 banque sur 3, dont 1 en anomalie  |
			| thune         | « Jingles »                  | 1 banque sur 3                      |
			| aléa          | « Automne », « Projets d'été » | 2 banques sur 3, dont 1 en anomalie |
			| descendant    | « Jingles »                  | 1 banque sur 3                      |
			| oui           | « Jingles »                  | 1 banque sur 3                      |
			| habillage     | « Jingles »                  | 1 banque sur 3                      |
			| hiver         | rien                         | 0 banque sur 3                      |
			| ⚠️            | « Projets d'été »            | 1 banque sur 3, dont 1 en anomalie  |

	Plan du scénario: Le filtre trouve une séquence par tout ce que montre sa ligne
		Étant donné les sonores :
			| artist | title | type | state  | duration | location     |
			|        | j1    | file | active | 8        | /srv/j1.flac |
		Et la séquence « Brouillon », sans nom public, avec rien
		Et la séquence « Passage pub », de nom public « Vous écoutez Radio Thune », avec le sonore « j1 »
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre l'onglet « Séquences »
		Et je tape « <filtre> » dans le filtre de la liste
		Alors la colonne « Nom » de la liste montre <noms>

		Exemples:
			| filtre  | noms            |
			| PUB     | « Passage pub » |
			| ecoutez | « Passage pub » |
			| vide    | « Brouillon »   |
			| ⚠️      | « Brouillon »   |
			| xyz     | rien            |

	Plan du scénario: Le filtre trouve un événement par tout ce que montre sa ligne
		Étant donné les sonores :
			| artist | title | type | state  | duration | location     |
			|        | j1    | file | active | 8        | /srv/j1.flac |
		Et les événements :
			| name      | public_name       | priority               | starts_at        | ends_at          | days              |
			| Continue  |                   | background_programming |                  |                  |                   |
			| Élections | Soirée électorale | special                | 2026-10-18 20:00 | 2026-10-18 23:30 |                   |
			| Magazine  | Le magazine       | show                   | 2026-10-12 20:00 | 2026-10-12 21:00 | monday, wednesday |
		Et l'événement « Continue » joue le sonore « j1 »
		Et l'événement « Magazine » joue le sonore « j1 »
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre l'onglet « Événements »
		Et je tape « <filtre> » dans le filtre de la liste
		Alors la colonne « Nom » de la liste montre <noms>

		Exemples:
			| filtre          | noms                       |
			| ELECTIONS       | « Élections »              |
			| le mag          | « Magazine »               |
			| spécial         | « Élections »              |
			| fil musical     | « Continue »               |
			| 20:00           | « Élections », « Magazine » |
			| 18 23:30        | « Élections »              |
			| 21:00           | « Magazine »               |
			| lundi, mercredi | « Magazine »               |
			| 2026-10-19      | « Magazine »               |
			| antenne         | « Continue »               |
			| vide            | « Élections »              |
			| ⚠️              | « Élections »              |
			| 2026-10-12      | rien                       |

	Plan du scénario: Le filtre trouve un feed par tout ce que montre sa ligne
		Étant donné les sonores :
			| artist | title | type   | state  | duration | location               |
			|        | d1    | stream | active |          | https://flux.exemple/1 |
			|        | d2    | stream | active |          | https://flux.exemple/2 |
		Et les feeds « Relais », « https://flux.exemple/relais », « Studio B », « https://direct.exemple/été »
		Et les streams « d1 », « d2 » suivent le feed « Studio B »
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre l'onglet « Feeds »
		Et je tape « <filtre> » dans le filtre de la liste
		Alors la colonne « Nom » de la liste montre <noms>

		Exemples:
			| filtre | noms         |
			| STUDIO | « Studio B » |
			| flux.  | « Relais »   |
			| ete    | « Studio B » |
			| 2      | « Studio B » |
			| 0      | « Relais »   |
			| xyz    | rien         |

	Scénario: Un sonore supprimé ne compte plus, ni dans sa banque, ni dans un secours
		https://github.com/dascritch/machincast/issues/267 : gardé en base un temps, il ne joue plus.

		Étant donné les sonores :
			| artist | title  | type   | state  | duration | location                    |
			|        | j1     | file   | active | 8        | /srv/j1.flac                |
			|        | j2     | file   | active | 8        | /srv/j2.flac                |
			|        | Direct | stream | active |          | https://flux.exemple/direct |
		Et la banque « Jingles », séquentielle, sans nom public, avec « j1 »
		Et les événements :
			| name     | public_name | priority               | starts_at | ends_at | days |
			| Continue |             | background_programming |           |         |      |
			| Secours  |             | fallback               |           |         |      |
		Et l'événement « Continue » joue le sonore « j2 »
		Et l'événement « Secours » joue le sonore « Direct »
		Et le sonore « j1 » est supprimé depuis l'interface
		Et le sonore « Direct » est supprimé depuis l'interface
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre l'onglet « Banques »
		Alors le compte de la liste est « 1 banque, dont 1 en anomalie »
		Quand j'ouvre l'onglet « Événements »
		Alors le compte de la liste est « 2 événements »

	Plan du scénario: Chaque colonne de la liste des banques se trie, une cellule vide restant à la fin
		Étant donné les sonores :
			| artist | title | type | state  | duration | location     |
			|        | j1    | file | active | 8        | /srv/j1.flac |
		Et la banque « Automne », aléatoire, sans nom public, avec « j1 »
		Et la banque « Jingles », séquentielle, de nom public « Radio Thune », marquée « ne pas répéter », avec « j1 »
		Et la banque « Projets », aléatoire, de nom public « Bientôt », avec rien
		Et les répertoires « /srv/jingles » de la banque « Jingles »
		Et les répertoires « /srv/projets » de la banque « Projets »
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre l'onglet « Banques »
		Et je clique sur le titre de la colonne « <colonne> »
		Alors la colonne « Nom » de la liste montre <un clic>
		Quand je clique sur le titre de la colonne « <colonne> »
		Alors la colonne « Nom » de la liste montre <deux clics>

		Exemples:
			| colonne        | un clic                             | deux clics                          |
			| ⚠️             | « Automne », « Jingles », « Projets » | « Projets », « Automne », « Jingles » |
			| Nom            | « Automne », « Jingles », « Projets » | « Projets », « Jingles », « Automne » |
			| Nom public     | « Projets », « Jingles », « Automne » | « Jingles », « Projets », « Automne » |
			| Mode           | « Automne », « Projets », « Jingles » | « Jingles », « Automne », « Projets » |
			| Ne pas répéter | « Automne », « Projets », « Jingles » | « Jingles », « Automne », « Projets » |
			| Répertoire     | « Jingles », « Projets », « Automne » | « Projets », « Jingles », « Automne » |

	Plan du scénario: Chaque colonne de la liste des événements se trie, une cellule vide restant à la fin
		Étant donné les sonores :
			| artist | title  | type   | state  | duration | location                    |
			|        | j1     | file   | active | 8        | /srv/j1.flac                |
			|        | Direct | stream | active |          | https://flux.exemple/direct |
		Et les événements :
			| name     | public_name | priority               | starts_at        | ends_at          | days              |
			| Continue |             | background_programming |                  |                  |                   |
			| Journal  | Infos       | show                   | 2026-10-21 12:00 | 2026-10-21 12:30 |                   |
			| Magazine |             | show                   | 2026-10-12 20:00 | 2026-10-12 21:00 | monday, wednesday |
			| Nocturne | Nuit        | show                   | 2026-10-13 05:00 | 2026-10-13 06:00 | tuesday           |
			| Secours  |             | fallback               |                  |                  |                   |
		Et l'événement « Continue » joue le sonore « j1 »
		Et l'événement « Magazine » joue le sonore « j1 »
		Et l'événement « Secours » joue le sonore « Direct »
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre l'onglet « Événements »
		Et je clique sur le titre de la colonne « <colonne> »
		Alors la colonne « Nom » de la liste montre <un clic>
		Quand je clique sur le titre de la colonne « <colonne> »
		Alors la colonne « Nom » de la liste montre <deux clics>

		Exemples:
			| colonne             | un clic                                                       | deux clics                                                    |
			| ⚠️                  | « Magazine », « Continue », « Journal », « Nocturne », « Secours » | « Journal », « Nocturne », « Secours », « Magazine », « Continue » |
			| Nom                 | « Continue », « Journal », « Magazine », « Nocturne », « Secours » | « Secours », « Nocturne », « Magazine », « Journal », « Continue » |
			| Nom public          | « Journal », « Nocturne », « Magazine », « Continue », « Secours » | « Nocturne », « Journal », « Magazine », « Continue », « Secours » |
			| Priorité            | « Journal », « Magazine », « Nocturne », « Continue », « Secours » | « Secours », « Continue », « Journal », « Magazine », « Nocturne » |
			| Début               | « Nocturne », « Magazine », « Journal », « Continue », « Secours » | « Journal », « Magazine », « Nocturne », « Continue », « Secours » |
			| Fin                 | « Nocturne », « Magazine », « Journal », « Continue », « Secours » | « Journal », « Magazine », « Nocturne », « Continue », « Secours » |
			| Récurrence          | « Magazine », « Nocturne », « Journal », « Continue », « Secours » | « Nocturne », « Magazine », « Journal », « Continue », « Secours » |
			| Prochaine diffusion | « Continue », « Magazine », « Nocturne », « Journal », « Secours » | « Journal », « Nocturne », « Magazine », « Continue », « Secours » |
			| Anomalie            | « Journal », « Nocturne », « Secours », « Magazine », « Continue » | « Secours », « Journal », « Nocturne », « Magazine », « Continue » |

	Plan du scénario: Chaque colonne de la liste des séquences se trie, une cellule vide restant à la fin
		Étant donné les sonores :
			| artist | title | type | state  | duration | location     |
			|        | j1    | file | active | 8        | /srv/j1.flac |
		Et la séquence « Brouillon », sans nom public, avec rien
		Et la séquence « Habillage », de nom public « Entre deux », avec le sonore « j1 »
		Et la séquence « Passage pub », de nom public « Vous écoutez Radio Thune », avec le sonore « j1 »
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre l'onglet « Séquences »
		Et je clique sur le titre de la colonne « <colonne> »
		Alors la colonne « Nom » de la liste montre <un clic>
		Quand je clique sur le titre de la colonne « <colonne> »
		Alors la colonne « Nom » de la liste montre <deux clics>

		Exemples:
			| colonne    | un clic                                     | deux clics                                  |
			| Nom        | « Brouillon », « Habillage », « Passage pub » | « Passage pub », « Habillage », « Brouillon » |
			| Nom public | « Habillage », « Passage pub », « Brouillon » | « Passage pub », « Habillage », « Brouillon » |
			| Anomalie   | « Brouillon », « Habillage », « Passage pub » | « Brouillon », « Habillage », « Passage pub » |

	Scénario: Les feeds se trient par leur nombre de streams, comme des nombres
		Étant donné un feed « Peu », suivi par 2 streams
		Et un feed « Beaucoup », suivi par 10 streams
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre l'onglet « Feeds »
		Et je clique sur le titre de la colonne « Streams »
		Alors la colonne « Nom » de la liste montre « Peu », « Beaucoup »
		Quand je clique sur le titre de la colonne « Adresse »
		Alors la colonne « Nom » de la liste montre « Beaucoup », « Peu »

	Scénario: Un clic sur le titre « Priorité » classe les événements par importance, pas par ordre alphabétique
		https://github.com/dascritch/machincast/issues/272 : imprévu (https://github.com/dascritch/machincast/issues/402),
		spécial, émission, fil musical, secours ; un second clic inverse l'ordre.

		Étant donné les événements :
			| name     | public_name | priority               | starts_at        | ends_at          | days |
			| Aide     |             | fallback               |                  |                  |      |
			| Alerte   |             | breaking               | 2026-10-17 09:00 | 2026-10-17 09:05 |      |
			| Concert  |             | special                | 2026-10-17 20:00 | 2026-10-17 22:00 |      |
			| Continue |             | background_programming |                  |                  |      |
			| Journal  |             | show                   | 2026-10-17 12:00 | 2026-10-17 12:30 |      |
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre l'onglet « Événements »
		Et je clique sur le titre de la colonne « Nom »
		Alors la colonne « Priorité » de la liste montre « secours », « imprévu », « spécial », « fil musical », « émission »
		Quand je clique sur le titre de la colonne « Priorité »
		Alors la colonne « Priorité » de la liste montre « imprévu », « spécial », « émission », « fil musical », « secours »
		Et la colonne « Nom » de la liste montre « Alerte », « Concert », « Journal », « Continue », « Aide »
		Quand je clique sur le titre de la colonne « Priorité »
		Alors la colonne « Priorité » de la liste montre « secours », « fil musical », « émission », « spécial », « imprévu »

	Scénario: Un clic sur le titre « Durée » classe les sonores du plus court au plus long, ceux sans durée à la fin
		https://github.com/dascritch/machincast/issues/302 : par les secondes, pas par le texte ; un fichier pas encore
		mesuré vient après les durées connues, et un stream, qui n'a pas de fin, en dernier.

		Étant donné les sonores :
			| artist | title   | type   | state  | duration | location                    |
			| A      | Dix     | file   | active | 600      | /srv/musique/dix.flac       |
			| B      | Heure   | file   | active | 3725     | /srv/musique/heure.flac     |
			| C      | Deux    | file   | active | 120      | /srv/musique/deux.flac      |
			| D      | Direct  | stream | active |          | https://flux.exemple/direct |
			| E      | Inconnu | file   | active |          | /srv/musique/inconnu.flac   |
			| F      | Trois   | file   | active | 214      | /srv/musique/trois.flac     |
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre l'onglet « Sonores »
		Et je clique sur le titre de la colonne « Durée »
		Alors la colonne « Titre » de la liste montre « Deux », « Trois », « Dix », « Heure », « Inconnu », « Direct »
		Quand je clique sur le titre de la colonne « Durée »
		Alors la colonne « Titre » de la liste montre « Direct », « Inconnu », « Heure », « Dix », « Trois », « Deux »

	Plan du scénario: Les dates et les jours des événements se trient dans l'ordre du temps, ceux qui n'en ont pas à la fin
		https://github.com/dascritch/machincast/issues/302 ; un événement récurrent, qui n'affiche que ses heures, se trie
		par l'heure, avant les événements ponctuels (https://github.com/dascritch/machincast/issues/668).

		Étant donné les événements :
			| name     | public_name | priority               | starts_at        | ends_at          | days            |
			| Continue |             | background_programming |                  |                  |                 |
			| Soirée   |             | show                   | 2026-10-20 20:00 | 2026-10-20 23:00 | thursday        |
			| Matinale |             | show                   | 2026-10-19 07:00 | 2026-10-19 09:00 | monday, tuesday |
			| Midi     |             | show                   | 2026-10-21 12:00 | 2026-10-21 13:00 | wednesday       |
			| Hebdo    |             | show                   | 2026-10-23 08:00 | 2026-10-23 09:00 | friday, monday  |
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre l'onglet « Événements »
		Et je clique sur le titre de la colonne « <colonne> »
		Alors la colonne « Nom » de la liste montre <noms>

		Exemples:
			| colonne    | noms                                                          |
			| Début      | « Matinale », « Hebdo », « Midi », « Soirée », « Continue »   |
			| Fin        | « Matinale », « Hebdo », « Midi », « Soirée », « Continue »   |
			| Récurrence | « Matinale », « Hebdo », « Midi », « Soirée », « Continue »   |

	Scénario: Le filtre se garde quand la liste se relit
		Étant donné les sonores :
			| artist      | title         | type | state  | duration | location               |
			| Les Gaufres | Café à minuit | file | active | 214      | /srv/musique/cafe.flac |
			|             | Jingle        | file | active | 8        | /srv/jingle.flac       |
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre l'onglet « Sonores »
		Et je tape « café » dans le filtre de la liste
		Et j'ouvre l'onglet « Antenne »
		Et j'ouvre l'onglet « Sonores »
		Alors la liste montre les titres « Café à minuit »

	# ─── Vers l'écran de détail ────────────────────────────────

	Scénario: Le filtre ne change pas l'élément ouvert
		Étant donné les sonores :
			| artist      | title         | type | state  | duration | location                |
			| Les Gaufres | Café à minuit | file | active | 214      | /srv/musique/cafe.flac  |
			| Aube        | Matin clair   | file | active | 200      | /srv/musique/matin.flac |
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre l'onglet « Sonores »
		Et je tape « café » dans le filtre de la liste
		Et j'ouvre la ligne « Café à minuit »
		Alors l'écran de détail de sonore « Café à minuit » est demandé

	# ─── Les filtres d'une colonne (https://github.com/dascritch/machincast/issues/827) ───

	Scénario: La liste des sonores se filtre par ses colonnes et par son dossier, et le compte le dit
		Étant donné les sonores :
			| artist      | title         | type   | state    | duration | location                    |
			| Les Gaufres | Café à minuit | file   | active   | 214      | /srv/musique/cafe.flac      |
			|             | Jingle        | file   | preview  |          | /srv/habillage/jingle.flac  |
			| Aube        | Matin clair   | file   | disabled | 3725     | /srv/musique/matin.flac     |
			|             | Direct studio | stream | active   |          | https://flux.exemple/direct |
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre l'onglet « Sonores »
		Et je choisis « Seulement le dossier « musique » » au clic droit sur la cellule « /srv/musique/cafe.flac » du tableau
		Alors les filtres posés sur le tableau sont « Dossier : musique »
		Et la colonne « Titre » de la liste montre « Matin clair », « Café à minuit »
		Et le compte de la liste est « 2 sonores sur 4 »
		Quand je choisis « Cacher le statut « désactivé » » au clic droit sur la cellule « désactivé » du tableau
		Alors la colonne « Titre » de la liste montre « Café à minuit »

	Scénario: La liste des banques se filtre par son nom public, et par son mode
		Étant donné la banque « Tubes », aléatoire, sans nom public, avec rien
		Et la banque « Pubs », séquentielle, de nom public « Nos annonceurs », avec rien
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre l'onglet « Banques »
		Et je choisis « Cacher ceux sans nom public » au clic droit sur la cellule « Nos annonceurs » du tableau
		Alors les filtres posés sur le tableau sont « Avec nom public »
		Et la colonne « Nom » de la liste montre « Pubs »

	Scénario: L'entonnoir ne propose « sans titre » que là où se montrent des sonores
		Étant donné la banque « Tubes », aléatoire, sans nom public, avec rien
		Et les sonores :
			| artist | title  | type | state  | duration | location          |
			| Aube   | Jingle | file | active | 5        | /srv/jingle.flac  |
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre l'onglet « Sonores »
		Alors l'entonnoir du tableau propose « Nombre de diffusions… », « Date de création… », « Seulement les sonores sans titre », « Enregistrer cette vue… », « Renommer ou supprimer une vue… », « Retirer tous les filtres »
		Quand j'ouvre l'onglet « Banques »
		Alors l'entonnoir du tableau propose « Enregistrer cette vue… », « Renommer ou supprimer une vue… », « Retirer tous les filtres »

	Plan du scénario: La liste des sonores se filtre par leurs diffusions et leur création, d'une phrase
		Étant donné les sonores :
			| artist      | title         | type | state  | duration | location               |
			| Les Gaufres | Café à minuit | file | active | 214      | /srv/musique/cafe.flac |
			| Aube        | Matin clair   | file | active | 3725     | /srv/musique/matin.flac |
		Et « Café à minuit » est créé le « 2026-10-01 08:30:00 » et diffusé 60 fois
		Et « Matin clair » est créé le « 2026-09-01 08:30:00 » et diffusé 2 fois
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre l'onglet « Sonores »
		Et je choisis « <entrée> » dans l'entonnoir du tableau
		Et je règle le critère sur <choix>
		Alors les filtres posés sur le tableau sont « <pilule> »
		Et la colonne « Titre » de la liste montre « <titre> »

		Exemples:
			| entrée                | choix                                       | pilule                          | titre         |
			| Nombre de diffusions… | « Seulement », « plus de », « 50 »          | Diffusé plus de 50 fois         | Café à minuit |
			| Nombre de diffusions… | « Seulement », « moins de », « 50 »         | Diffusé moins de 50 fois        | Matin clair   |
			| Nombre de diffusions… | « Cacher », « plus de », « 50 »             | Sauf diffusé plus de 50 fois    | Matin clair   |
			| Date de création…     | « Seulement », « après le », « 2026-09-15 » | Créé après le 2026-09-15        | Café à minuit |
			| Date de création…     | « Cacher », « avant le », « 2026-09-15 »    | Sauf créé avant le 2026-09-15   | Café à minuit |

	Scénario: La fenêtre d'un critère propose une valeur, et s'annule sans rien filtrer
		Étant donné les sonores :
			| artist | title  | type | state  | duration | location         |
			| Aube   | Jingle | file | active | 5        | /srv/jingle.flac |
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre l'onglet « Sonores »
		Et je choisis « Nombre de diffusions… » dans l'entonnoir du tableau
		Alors la fenêtre du critère dit « Seulement les sonores diffusés plus de 50 fois », et propose « Ajouter le filtre », « Annuler ce filtre »
		Quand j'annule le critère
		Alors aucun filtre n'est posé sur le tableau
