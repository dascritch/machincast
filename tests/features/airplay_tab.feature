# language: fr
Fonctionnalité: Onglet Airplay, réglable et exportable
	En tant que responsable d'antenne,
	je veux l'historique de diffusion dans un onglet à part, sur la durée de mon choix, et pouvoir l'exporter,
	afin de garder l'onglet Antenne compact, et de transmettre ce qui est passé à l'antenne.

	https://github.com/dascritch/machincast/issues/244, spec § 8.1. L'onglet est fermé au lancement, et s'ouvre depuis
	le menu « Affichage ». Il montre les passages des dernières heures, 12 par défaut ; le nombre d'heures se règle en
	haut de l'onglet, et il est retenu pour le compte. « Exporter… » enregistre ce que l'onglet montre en CSV, en HTML
	ou en M3U, avec l'artiste, le titre et l'emplacement, et le texte public, tel que la page publique l'affiche.

	Contexte:
		Étant donné l'horloge de l'interface au « 2026-10-16 20:01:00 »
		Et les passages dans l'airplay :
			| starts_at           | ends_at             | artist      | title         | event       | sequence | bank   | without_incident |
			| 2026-10-15 20:00:00 | 2026-10-15 20:03:00 | Ancien      | Hier          | Fil de jour |          |        | oui              |
			| 2026-10-16 18:00:00 | 2026-10-16 19:02:05 |             | Le journal    | Journal     |          |        | oui              |
			| 2026-10-16 19:50:00 | 2026-10-16 19:51:00 |             | Spot          | Fil de jour | Pub      | Spots  | non              |
			| 2026-10-16 20:00:00 |                     | Les Gaufres | Café à minuit | Fil de jour |          | Titres |                  |
		Et la grille a un événement borné

	Scénario: L'onglet Airplay est fermé au lancement, et s'ouvre depuis le menu « Affichage »
		Quand la fenêtre de l'interface s'ouvre
		Alors la fenêtre a les onglets « Antenne », « Calendrier », « Événements », « Séquences », « Banques », « Incidents »
		Quand je choisis « Ouvrir l'onglet Airplay » dans le menu « Affichage »
		Alors la fenêtre a les onglets « Antenne », « Airplay », « Calendrier », « Événements », « Séquences », « Banques », « Incidents »
		Et l'onglet ouvert est « Airplay »

	Scénario: L'onglet montre les passages des 12 dernières heures, du plus récent au plus ancien, avec les colonnes de l'onglet Antenne
		Quand la fenêtre de l'interface s'ouvre
		Et je choisis « Ouvrir l'onglet Airplay » dans le menu « Affichage »
		Alors l'onglet Airplay montre les 12 dernières heures
		Et la table de l'onglet Airplay montre :
			| debut | fin | duree | artiste | titre | evenement | sequence | banque | public | incident |
			| 20:00:00 | en cours |  | Les Gaufres | Café à minuit | Fil de jour |  | Titres | Les Gaufres – Café à minuit |  |
			| 19:50:00 | 19:51:00 | 1:00 |  | Spot | Fil de jour | Pub | Spots | Spot | oui |
			| 18:00:00 | 19:02:05 | 1:02:05 |  | Le journal | Journal |  |  | Le journal |  |

	Scénario: Le nombre d'heures se règle, la table le suit, et il est retenu pour le compte
		Quand la fenêtre de l'interface s'ouvre
		Et je choisis « Ouvrir l'onglet Airplay » dans le menu « Affichage »
		Et je règle l'onglet Airplay sur 25 heures
		Alors la table de l'onglet Airplay a 4 lignes
		Quand je règle l'onglet Airplay sur 1 heure
		Alors la table de l'onglet Airplay a 2 lignes
		Quand je règle l'onglet Airplay sur 25 heures
		Et la fenêtre de l'interface se ferme, puis s'ouvre de nouveau
		Et je choisis « Ouvrir l'onglet Airplay » dans le menu « Affichage »
		Alors l'onglet Airplay montre les 25 dernières heures
		Et la table de l'onglet Airplay a 4 lignes

	Scénario: Un seul onglet Airplay, qui se ferme par sa croix
		Quand la fenêtre de l'interface s'ouvre
		Et je choisis « Ouvrir l'onglet Airplay » dans le menu « Affichage »
		Et j'ouvre l'onglet « Antenne »
		Et je choisis « Ouvrir l'onglet Airplay » dans le menu « Affichage »
		Alors la fenêtre a les onglets « Antenne », « Airplay », « Calendrier », « Événements », « Séquences », « Banques », « Incidents »
		Et l'onglet ouvert est « Airplay »
		Quand je ferme l'onglet « Airplay »
		Alors la fenêtre a les onglets « Antenne », « Calendrier », « Événements », « Séquences », « Banques », « Incidents »

	Scénario: Un double-clic ouvre la fiche, et le clic droit propose la pré-écoute du sonore
		Quand la fenêtre de l'interface s'ouvre
		Et je choisis « Ouvrir l'onglet Airplay » dans le menu « Affichage »
		Et j'ouvre dans l'onglet Airplay la cellule « Pub »
		Alors l'onglet ouvert est « Séquence : Pub »
		Quand j'ouvre l'onglet « Airplay »
		Alors le clic droit sur la ligne « Spot » de l'onglet Airplay propose « Pré-écoute… »
		# https://github.com/dascritch/machincast/issues/344 : l'emplacement du passage, comme l'onglet Antenne.
		Et le clic droit sur la ligne « Spot » de l'onglet Airplay propose « Copier l'emplacement »
		Et le clic droit sur la ligne « Spot » de l'onglet Airplay propose « Ouvrir le dossier »

	Scénario: Rafraîchir les onglets relit l'onglet Airplay
		Quand la fenêtre de l'interface s'ouvre
		Et je choisis « Ouvrir l'onglet Airplay » dans le menu « Affichage »
		Et le passage de « Jingle » commence dans l'airplay à 20:00:30
		Et j'appuie sur « F5 »
		Alors la table de l'onglet Airplay a 4 lignes

	Scénario: L'onglet Airplay se relit quand l'onglet Antenne voit un nouveau sonore
		Quand la fenêtre de l'interface s'ouvre
		Et je choisis « Ouvrir l'onglet Airplay » dans le menu « Affichage »
		Et le passage de « Jingle » commence dans l'airplay à 20:00:30
		Et l'onglet Antenne relit son airplay, pour un nouveau sonore
		Alors la table de l'onglet Airplay a 4 lignes

	Scénario: Des mois d'archives s'ouvrent sans écrire les cellules des passages que la table ne montre pas
		https://github.com/dascritch/machincast/issues/780 : 35 000 passages, deux mois d'archives, s'affichaient en
		plusieurs secondes, une cellule à la fois.
		Étant donné 3000 passages de plus dans l'airplay, un par seconde depuis 19:00:00
		Et je compte les passages dont l'onglet Airplay écrit les cellules
		Quand la fenêtre de l'interface s'ouvre
		Et je compte les relectures de l'onglet Airplay
		Et je choisis « Ouvrir l'onglet Airplay » dans le menu « Affichage »
		Alors la table de l'onglet Airplay a 3003 lignes
		Et l'onglet Airplay s'est relu 1 fois
		Et l'onglet Airplay a écrit les cellules d'au plus 200 passages
		Quand je tape « numero 2999 » dans le filtre de l'onglet Airplay
		Alors l'onglet Airplay affiche, dans l'ordre, les titres « Numéro 2999 »
		Quand je tape « numero 299 » dans le filtre de l'onglet Airplay
		Et je clique sur le titre « Titre » de l'onglet Airplay
		Alors l'onglet Airplay a écrit une fois les cellules de chacun de ses 3003 passages

	Scénario: Sous un autre onglet, l'onglet Airplay attend d'être rouvert pour montrer un nouveau sonore
		https://github.com/dascritch/machincast/issues/780 : deux mois d'archives, 35 000 passages, se relisaient à chaque
		sonore, et figeaient l'interface plusieurs secondes.
		Quand la fenêtre de l'interface s'ouvre
		Et je choisis « Ouvrir l'onglet Airplay » dans le menu « Affichage »
		Et j'ouvre l'onglet « Incidents »
		Et je compte les relectures de l'onglet Airplay
		Et le passage de « Jingle » commence dans l'airplay à 20:00:30
		Et l'onglet Antenne relit son airplay, pour un nouveau sonore
		Alors l'onglet Airplay s'est relu 0 fois
		Quand j'ouvre l'onglet « Airplay »
		Alors l'onglet Airplay s'est relu 1 fois
		Et la table de l'onglet Airplay a 4 lignes

	Scénario: Rafraîchir les onglets ne relit l'onglet Airplay qu'une fois
		Quand la fenêtre de l'interface s'ouvre
		Et je choisis « Ouvrir l'onglet Airplay » dans le menu « Affichage »
		Et je compte les relectures de l'onglet Airplay
		Et j'appuie sur « F5 »
		Alors l'onglet Airplay s'est relu 1 fois

	# ─── Export ────────────────────────────────────────────────

	Scénario: L'export CSV donne l'artiste, le titre et l'emplacement, et le texte public, masquage appliqué
		Étant donné le masquage de tous les sonores et de tous les événements
		Quand la fenêtre de l'interface s'ouvre
		Et je choisis « Ouvrir l'onglet Airplay » dans le menu « Affichage »
		Et j'exporte l'onglet Airplay sous « matinale », avec le filtre « Tableur CSV (*.csv) »
		Alors l'export proposait le nom « airplay-2026-10-16-2001-12h.csv »
		Et l'export « matinale.csv » a l'en-tête « start;end;duration;artist;title;public_text;location;event;sequence;bank;without_incident »
		Et l'export « matinale.csv » a 3 passages, le premier « 2026-10-16 20:00:00;;;Les Gaufres;Café à minuit;Radio de test;…;Fil de jour;;Titres; »
		Et la barre d'état annonce un export, « Airplay exporté dans » suivi de son chemin

	Scénario: L'export HTML est une page qui donne les deux, l'artiste et le titre, et le texte public
		Étant donné le masquage de tous les sonores et de tous les événements
		Quand la fenêtre de l'interface s'ouvre
		Et je choisis « Ouvrir l'onglet Airplay » dans le menu « Affichage »
		Et j'exporte l'onglet Airplay sous « matinale », avec le filtre « Page HTML (*.html) »
		Alors l'export « matinale.html » est une page HTML de 3 passages
		Et l'export « matinale.html » contient « Les Gaufres », « Café à minuit », « Radio de test » et l'emplacement de « Café à minuit »
		Et dans l'export « matinale.html », la ligne de « Spot » a l'incident « oui », celle du « Le journal » aucun

	Scénario: L'export M3U est une liste de lecture, du plus ancien au plus récent, avec le texte public en commentaire
		Étant donné le masquage de tous les sonores et de tous les événements
		Quand la fenêtre de l'interface s'ouvre
		Et je choisis « Ouvrir l'onglet Airplay » dans le menu « Affichage »
		Et j'exporte l'onglet Airplay sous « matinale », avec le filtre « Liste de lecture M3U (*.m3u) »
		Alors l'export « matinale.m3u » commence par « #EXTM3U »
		Et l'export « matinale.m3u » donne, dans l'ordre, les emplacements de « Le journal », « Spot », « Café à minuit »
		Et l'export « matinale.m3u » contient « #EXTINF:-1,Les Gaufres – Café à minuit » et « # texte public : Radio de test »

	Scénario: Un export ne remplace jamais un fichier sonore
		Quand la fenêtre de l'interface s'ouvre
		Et je choisis « Ouvrir l'onglet Airplay » dans le menu « Affichage »
		Et j'exporte l'onglet Airplay sous « matinale.flac », avec le filtre « Tableur CSV (*.csv) »
		Alors l'export « matinale.flac.csv » a 3 passages
		Et il n'y a pas d'export « matinale.flac »

	Scénario: Un export abandonné n'écrit rien
		Quand la fenêtre de l'interface s'ouvre
		Et je choisis « Ouvrir l'onglet Airplay » dans le menu « Affichage »
		Et j'abandonne l'export de l'onglet Airplay
		Alors aucun fichier n'a été exporté

	# ─── Filtre et tri (https://github.com/dascritch/machincast/issues/393) ───

	Scénario: Le filtre ne garde que les passages dont une colonne contient le texte, sans majuscules ni accents
		Quand la fenêtre de l'interface s'ouvre
		Et je choisis « Ouvrir l'onglet Airplay » dans le menu « Affichage »
		Alors le compte de l'onglet Airplay dit « 3 passages »
		Quand je tape « fil de JOUR » dans le filtre de l'onglet Airplay
		Alors l'onglet Airplay affiche, dans l'ordre, les titres « Café à minuit », « Spot »
		Et le compte de l'onglet Airplay dit « 2 passages sur 3 »
		Quand je tape « cafe » dans le filtre de l'onglet Airplay
		Alors l'onglet Airplay affiche, dans l'ordre, les titres « Café à minuit »
		Quand je vide le filtre de l'onglet Airplay
		Alors l'onglet Airplay affiche, dans l'ordre, les titres « Café à minuit », « Spot », « Le journal »

	Scénario: Un clic sur un titre de colonne trie les passages, le début dans l'ordre du temps, même sur deux jours
		Quand la fenêtre de l'interface s'ouvre
		Et je choisis « Ouvrir l'onglet Airplay » dans le menu « Affichage »
		Et je règle l'onglet Airplay sur 30 heures
		Et je clique sur le titre « Début » de l'onglet Airplay
		Alors l'onglet Airplay affiche, dans l'ordre, les titres « Hier », « Le journal », « Spot », « Café à minuit »
		Quand je clique sur le titre « Début » de l'onglet Airplay
		Alors l'onglet Airplay affiche, dans l'ordre, les titres « Café à minuit », « Spot », « Le journal », « Hier »

	Scénario: Trier par une colonne, puis par une autre, garde l'ordre de la première à valeur égale
		Quand la fenêtre de l'interface s'ouvre
		Et je choisis « Ouvrir l'onglet Airplay » dans le menu « Affichage »
		Et je règle l'onglet Airplay sur 25 heures
		Et je clique sur le titre « Titre » de l'onglet Airplay
		Et je clique sur le titre « Événement » de l'onglet Airplay
		Alors l'onglet Airplay affiche, dans l'ordre, les titres « Café à minuit », « Hier », « Spot », « Le journal »
		Quand je tape « fil » dans le filtre de l'onglet Airplay
		Alors l'onglet Airplay affiche, dans l'ordre, les titres « Café à minuit », « Hier », « Spot »

	Scénario: La fin se trie dans l'ordre du temps, le passage en cours après les autres, et une relecture garde le tri
		Quand la fenêtre de l'interface s'ouvre
		Et je choisis « Ouvrir l'onglet Airplay » dans le menu « Affichage »
		Et je clique sur le titre « Fin » de l'onglet Airplay
		Alors l'onglet Airplay affiche, dans l'ordre, les titres « Le journal », « Spot », « Café à minuit »
		Quand le passage de « Jingle » commence dans l'airplay à 20:00:30
		Et l'onglet Antenne relit son airplay, pour un nouveau sonore
		Alors l'onglet Airplay affiche, dans l'ordre, les titres « Le journal », « Spot », « Jingle », « Café à minuit »

	Scénario: La durée se trie dans l'ordre des durées, le passage en cours avant les autres
		Quand la fenêtre de l'interface s'ouvre
		Et je choisis « Ouvrir l'onglet Airplay » dans le menu « Affichage »
		Et je règle l'onglet Airplay sur 30 heures
		Et je clique sur le titre « Durée » de l'onglet Airplay
		Alors l'onglet Airplay affiche, dans l'ordre, les titres « Café à minuit », « Spot », « Hier », « Le journal »

	Scénario: Trié et filtré, un passage s'ouvre et se pré-écoute toujours
		Quand la fenêtre de l'interface s'ouvre
		Et je choisis « Ouvrir l'onglet Airplay » dans le menu « Affichage »
		Et je clique sur le titre « Titre » de l'onglet Airplay
		Et je tape « titres » dans le filtre de l'onglet Airplay
		Alors l'onglet Airplay affiche, dans l'ordre, les titres « Café à minuit »
		Et le clic droit sur la ligne « Café à minuit » de l'onglet Airplay propose « Pré-écoute… »
		Quand j'ouvre dans l'onglet Airplay la cellule « Titres »
		Alors l'onglet ouvert est « Banque : Titres »

	# ─── Les filtres d'une colonne (https://github.com/dascritch/machincast/issues/827) ───

	Scénario: Le clic droit sur une cellule propose de ne montrer qu'elle, ou de la cacher, sans rien ôter à son menu
		Quand la fenêtre de l'interface s'ouvre
		Et je choisis « Ouvrir l'onglet Airplay » dans le menu « Affichage »
		Alors aucun filtre n'est posé sur le tableau
		Et le clic droit sur la cellule « Les Gaufres » du tableau propose « Pré-écoute… », « Seulement l'artiste « Les Gaufres » », « Cacher l'artiste « Les Gaufres » », « Seulement les sonores sans artiste », « Copier l'emplacement », « Ouvrir le dossier », « Exporter ce tableau… »
		Et le clic droit sur la cellule « 20:00:00 » du tableau propose « Pré-écoute… », « Copier l'emplacement », « Ouvrir le dossier », « Exporter ce tableau… »

	Scénario: Un filtre se lit en pilule, garde ou cache ses passages, et le compte le dit
		Quand la fenêtre de l'interface s'ouvre
		Et je choisis « Ouvrir l'onglet Airplay » dans le menu « Affichage »
		Et je choisis « Seulement l'événement « Fil de jour » » au clic droit sur la cellule « Fil de jour » du tableau
		Alors les filtres posés sur le tableau sont « Événement : Fil de jour »
		Et l'onglet Airplay affiche, dans l'ordre, les titres « Café à minuit », « Spot »
		Et le compte de l'onglet Airplay dit « 2 passages sur 3 »
		Quand je choisis « Cacher la banque « Spots » » au clic droit sur la cellule « Spots » du tableau
		Alors les filtres posés sur le tableau sont « Événement : Fil de jour », « Sauf banque : Spots »
		Et l'onglet Airplay affiche, dans l'ordre, les titres « Café à minuit »
		Quand je retire du tableau le filtre « Événement : Fil de jour »
		Alors les filtres posés sur le tableau sont « Sauf banque : Spots »
		Et l'onglet Airplay affiche, dans l'ordre, les titres « Café à minuit », « Le journal »

	Scénario: Les filtres s'ajoutent au texte du champ, et se retirent tous à la fois
		Quand la fenêtre de l'interface s'ouvre
		Et je choisis « Ouvrir l'onglet Airplay » dans le menu « Affichage »
		Et je choisis « Seulement les sonores sans artiste » au clic droit sur la cellule « Les Gaufres » du tableau
		Alors les filtres posés sur le tableau sont « Sans artiste »
		Et l'onglet Airplay affiche, dans l'ordre, les titres « Spot », « Le journal »
		Quand je tape « pub » dans le filtre de l'onglet Airplay
		Alors l'onglet Airplay affiche, dans l'ordre, les titres « Spot »
		Quand je choisis « Cacher le titre « Spot » » au clic droit sur la cellule « Spot » du tableau
		Alors le compte de l'onglet Airplay dit « 0 passage sur 3 »
		Quand je choisis « Retirer tous les filtres » au clic droit sur la pilule « Sans artiste »
		Alors aucun filtre n'est posé sur le tableau
		Et l'onglet Airplay affiche, dans l'ordre, les titres « Spot »

	Scénario: L'entonnoir du champ donne les filtres sans cellule
		Quand la fenêtre de l'interface s'ouvre
		Et je choisis « Ouvrir l'onglet Airplay » dans le menu « Affichage »
		Et je choisis « Seulement les sonores sans titre » dans l'entonnoir du tableau
		Alors les filtres posés sur le tableau sont « Sans titre »
		Et le compte de l'onglet Airplay dit « 0 passage sur 3 »
		Quand je choisis « Retirer tous les filtres » dans l'entonnoir du tableau
		Alors aucun filtre n'est posé sur le tableau
		Et le compte de l'onglet Airplay dit « 3 passages »

	Plan du scénario: L'export n'a que les passages montrés, filtres et texte compris
		Quand la fenêtre de l'interface s'ouvre
		Et je choisis « Ouvrir l'onglet Airplay » dans le menu « Affichage »
		Et je choisis « Cacher la banque « Spots » » au clic droit sur la cellule « Spots » du tableau
		Et je tape « <texte> » dans le filtre de l'onglet Airplay
		Et j'exporte l'onglet Airplay sous « choix.csv », avec le filtre « Tableur CSV (*.csv) »
		Alors l'export « choix.csv » a <passages> passages
		Et l'export « choix.csv » donne les titres <titres>

		Exemples:
			| texte | passages | titres                          |
			| a     | 2        | « Café à minuit », « Le journal » |
			| cafe  | 1        | « Café à minuit »                 |

	Scénario: Un critère de l'entonnoir se demande au sonore de chaque passage
		Étant donné « Café à minuit » est créé le « 2026-10-01 08:30:00 » et diffusé 60 fois
		Quand la fenêtre de l'interface s'ouvre
		Et je choisis « Ouvrir l'onglet Airplay » dans le menu « Affichage »
		Et je choisis « Nombre de diffusions… » dans l'entonnoir du tableau
		Et je règle le critère sur « Seulement », « plus de », « 50 »
		Alors les filtres posés sur le tableau sont « Diffusé plus de 50 fois »
		Et l'onglet Airplay affiche, dans l'ordre, les titres « Café à minuit »
		Quand je choisis « Nombre de diffusions… » dans l'entonnoir du tableau
		Et je règle le critère sur « Cacher », « plus de », « 50 »
		Alors les filtres posés sur le tableau sont « Sauf diffusé plus de 50 fois »
		Et l'onglet Airplay affiche, dans l'ordre, les titres « Spot », « Le journal »

	Scénario: Les passages masqués au public se montrent seuls, ou se cachent, depuis leur nom public
		Étant donné le masquage de la banque « Spots »
		Quand la fenêtre de l'interface s'ouvre
		Et je choisis « Ouvrir l'onglet Airplay » dans le menu « Affichage »
		Et je choisis « Seulement les sonores masqués au public » au clic droit sur la cellule « Les Gaufres – Café à minuit » du tableau
		Alors les filtres posés sur le tableau sont « Masqué au public »
		Et l'onglet Airplay affiche, dans l'ordre, les titres « Spot »
		Quand je choisis « Cacher les sonores masqués au public » au clic droit sur la cellule « Radio de test » du tableau
		Alors les filtres posés sur le tableau sont « Sauf masqué au public »
		Et l'onglet Airplay affiche, dans l'ordre, les titres « Café à minuit », « Le journal »

	Scénario: Une vue enregistrée d'un autre poste se choisit dans l'entonnoir, et se retrouve dans la fenêtre suivante
		Étant donné un autre poste a enregistré la vue « Sans les spots » de l'onglet Airplay, qui cache la banque « Spots »
		Quand la fenêtre de l'interface s'ouvre
		Et je choisis « Ouvrir l'onglet Airplay » dans le menu « Affichage »
		Et je choisis « Sans les spots » dans l'entonnoir du tableau
		Alors les filtres posés sur le tableau sont « Sauf banque : Spots »
		Et l'onglet Airplay affiche, dans l'ordre, les titres « Café à minuit », « Le journal »
		Quand je tape « cafe » dans le filtre de l'onglet Airplay
		Et j'enregistre la vue « Cafés » depuis l'entonnoir du tableau
		Alors la barre d'état annonce « Vue « Cafés » enregistrée. »
		Et la base garde les vues « Cafés », « Sans les spots » de l'onglet Airplay

	# ─── Archives : entre deux moments du passé (https://github.com/dascritch/machincast/issues/629) ───

	Scénario: « Aujourd'hui », coché au départ, montre les dernières heures ; décoché, deux moments à la place du nombre d'heures
		Quand la fenêtre de l'interface s'ouvre
		Et je choisis « Ouvrir l'onglet Airplay » dans le menu « Affichage »
		Alors « Aujourd'hui » est coché dans l'onglet Airplay, à gauche du nombre d'heures
		Et l'onglet Airplay montre le nombre d'heures, sans début ni fin
		Quand je décoche « Aujourd'hui » dans l'onglet Airplay
		Alors l'onglet Airplay montre un début et une fin, sans le nombre d'heures
		Et le début de l'onglet Airplay va du « 2026-08-17 20:01 » au « 2026-10-16 20:01 », et vaut « 2026-10-16 08:01 »
		Et la fin de l'onglet Airplay va du « 2026-10-16 08:01 » au « 2026-10-16 20:01 », et vaut « 2026-10-16 20:01 »

	Scénario: Entre deux moments du passé, la table montre les passages commencés entre eux, le début et la fin en ISO 8601
		Quand la fenêtre de l'interface s'ouvre
		Et je choisis « Ouvrir l'onglet Airplay » dans le menu « Affichage »
		Et je décoche « Aujourd'hui » dans l'onglet Airplay
		Et je règle l'onglet Airplay du « 2026-10-15 19:00 » au « 2026-10-16 19:00 »
		Alors la table de l'onglet Airplay montre :
			| debut | fin | duree | artiste | titre | evenement | sequence | banque | public | incident |
			| 2026-10-16 18:00:00 | 2026-10-16 19:02:05 | 1:02:05 |  | Le journal | Journal |  |  | Le journal |  |
			| 2026-10-15 20:00:00 | 2026-10-15 20:03:00 | 3:00 | Ancien | Hier | Fil de jour |  |  | Ancien – Hier |  |
		Quand je coche « Aujourd'hui » dans l'onglet Airplay
		Alors la table de l'onglet Airplay a 3 lignes

	Scénario: La fin ne précède jamais le début
		Quand la fenêtre de l'interface s'ouvre
		Et je choisis « Ouvrir l'onglet Airplay » dans le menu « Affichage »
		Et je décoche « Aujourd'hui » dans l'onglet Airplay
		Et je règle l'onglet Airplay du « 2026-10-16 10:00 » au « 2026-10-16 09:00 »
		Alors la fin de l'onglet Airplay vaut « 2026-10-16 10:00 »

	Scénario: L'export entre deux moments du passé donne leurs passages, sous un nom qui les dit
		Quand la fenêtre de l'interface s'ouvre
		Et je choisis « Ouvrir l'onglet Airplay » dans le menu « Affichage »
		Et je décoche « Aujourd'hui » dans l'onglet Airplay
		Et je règle l'onglet Airplay du « 2026-10-15 19:00 » au « 2026-10-16 19:00 »
		Et j'exporte l'onglet Airplay sous « archives.csv », avec le filtre « Tableur CSV (*.csv) »
		Alors l'export proposait le nom « airplay-2026-10-15-1900-2026-10-16-1900.csv »
		Et l'export « archives.csv » a 2 passages
		Et l'export « archives.csv » donne les titres « Le journal », « Hier »
