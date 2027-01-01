# language: fr
Fonctionnalité: Écran de simulation
	En tant que programmateur de l'antenne,
	je veux lancer une simulation depuis l'interface et en exporter le résultat,
	afin de vérifier une grille sans terminal.

	https://github.com/dascritch/machincast/issues/37, spec § 8.7.
	L'onglet « Simulation », qui se ferme, s'ouvre par « Affichage → Ouvrir l'onglet Simulation ». On y règle le début et la fin ;
	« Simuler » lance Machin player --simulation dans un processus à part, ses sorties dans un répertoire temporaire,
	puis la table montre les passages de son CSV, et la liste, ses alertes et incidents. « Exporter… » enregistre
	le résultat en .csv, .pls ou .html, au choix du filtre du sélecteur de fichier.

	Contexte:
		Étant donné le poste à l'heure de Paris
		Et l'horloge de l'interface au « 2026-10-21 09:00:00 »
		Et le fichier de test « sain.flac » copié en « …/musique/minuit.flac »
		Et le fichier de test « sain.flac » copié en « …/cafe/jingle.flac »
		Et les sonores :
			| artist      | title         | type | state  | duration | location              |
			| Les Gaufres | Café à minuit | file | active | 60       | …/musique/minuit.flac |
			|             | Jingle        | file | active | 60       | …/cafe/jingle.flac    |
		Et la banque « Habillage », séquentielle, sans nom public, avec « Café à minuit », « Jingle »
		Et les événements :
			| name     | public_name | priority               | starts_at | ends_at | days |
			| Continue |             | background_programming |           |         |      |
		Et l'événement « Continue » joue la banque « Habillage »
		Et un Machin player qui simule sur la base de test
		Et la grille a un événement borné

	# ─── Ouverture ─────────────────────────────────────────────

	Scénario: L'onglet « Simulation » s'ouvre par le menu Affichage, une seule fois, et se ferme
		Quand la fenêtre de l'interface s'ouvre
		Et je choisis « Ouvrir l'onglet Simulation » dans le menu « Affichage »
		Alors l'onglet ouvert est « Simulation »
		Et seul l'onglet « Simulation » a un bouton de fermeture
		Quand j'ouvre l'onglet « Sonores »
		Et je choisis « Ouvrir l'onglet Simulation » dans le menu « Affichage »
		Alors l'onglet ouvert est « Simulation »
		Et la fenêtre a les onglets « Antenne », « Simulation », « Sonores », « Calendrier », « Événements », « Séquences », « Banques », « Incidents »
		Quand je ferme l'onglet « Simulation »
		Alors la fenêtre a les onglets « Antenne », « Sonores », « Calendrier », « Événements », « Séquences », « Banques », « Incidents »

	Scénario: La période proposée commence à l'heure qu'il est, à la minute, et dure une heure
		https://github.com/dascritch/machincast/issues/879 : un jour entier se construisait trop lentement.

		Quand la fenêtre de l'interface s'ouvre
		Et je choisis « Ouvrir l'onglet Simulation » dans le menu « Affichage »
		Alors la simulation est réglée du « 2026-10-21 09:00 » au « 2026-10-21 10:00 »
		Et le compte de la simulation est « Réglez la période, puis cliquez sur « Simuler ». »
		Et le bouton « Exporter… » de la simulation est inactif

	# ─── Simulation ────────────────────────────────────────────

	Scénario: La simulation montre les passages qui seraient joués, sans rien écrire en base
		Quand la fenêtre de l'interface s'ouvre
		Et je choisis « Ouvrir l'onglet Simulation » dans le menu « Affichage »
		Et je règle la simulation du « 2026-10-21 09:00 » au « 2026-10-21 09:03 »
		Et je lance la simulation
		Alors la simulation montre les passages :
			| Début               | Fin                 | Artiste     | Titre         | Emplacement           | Événement | Séquence | Banque    | Nom public diffusé          |
			| 2026-10-21 09:00:00 | 2026-10-21 09:01:00 | Les Gaufres | Café à minuit | …/musique/minuit.flac | Continue  |          | Habillage | Les Gaufres – Café à minuit |
			| 2026-10-21 09:01:00 | 2026-10-21 09:02:00 |             | Jingle        | …/cafe/jingle.flac    | Continue  |          | Habillage | Jingle                      |
			| 2026-10-21 09:02:00 | 2026-10-21 09:03:00 | Les Gaufres | Café à minuit | …/musique/minuit.flac | Continue  |          | Habillage | Les Gaufres – Café à minuit |
		Et le compte de la simulation est « 3 passages, aucune alerte ni incident. Rien n'a été écrit en base. »
		Et la simulation ne signale rien
		Et l'airplay de la base est vide
		Et le bouton « Exporter… » de la simulation est actif

	Scénario: Un événement qui masque ses sonores au public laisse l'artiste et le titre renseignés, et donne le nom public diffusé
		https://github.com/dascritch/machincast/issues/878 : l'artiste et le titre sont une information interne ; seule la
		colonne « Nom public diffusé » montre ce que les auditeurs liront.

		Étant donné l'événement « Continue » a pour nom public « Radio Thune », et masque ses sonores
		Quand la fenêtre de l'interface s'ouvre
		Et je choisis « Ouvrir l'onglet Simulation » dans le menu « Affichage »
		Et je règle la simulation du « 2026-10-21 09:00 » au « 2026-10-21 09:02 »
		Et je lance la simulation
		Alors la simulation montre les passages :
			| Début               | Fin                 | Artiste     | Titre         | Emplacement           | Événement | Séquence | Banque    | Nom public diffusé |
			| 2026-10-21 09:00:00 | 2026-10-21 09:01:00 | Les Gaufres | Café à minuit | …/musique/minuit.flac | Continue  |          | Habillage | Radio Thune        |
			| 2026-10-21 09:01:00 | 2026-10-21 09:02:00 |             | Jingle        | …/cafe/jingle.flac    | Continue  |          | Habillage | Radio Thune        |

	Scénario: La simulation signale ses alertes et incidents
		Étant donné le sonore « Café à minuit » est à l'état « disabled » en base
		Et le sonore « Jingle » est à l'état « disabled » en base
		Quand la fenêtre de l'interface s'ouvre
		Et je choisis « Ouvrir l'onglet Simulation » dans le menu « Affichage »
		Et je règle la simulation du « 2026-10-21 09:00 » au « 2026-10-21 09:01 »
		Et je lance la simulation
		Alors la simulation montre aucun passage
		Et le compte de la simulation est « Aucun passage, 1 alerte ou incident. Rien n'a été écrit en base. »
		Et la simulation signale « 2026-10-21 09:00:00 : alerte : blanc : rien à diffuser dans le fil musical »

	Scénario: Une fin qui ne suit pas le début ne lance rien
		Quand la fenêtre de l'interface s'ouvre
		Et je choisis « Ouvrir l'onglet Simulation » dans le menu « Affichage »
		Et je règle la simulation du « 2026-10-21 09:00 » au « 2026-10-21 09:00 »
		Et je lance la simulation
		Alors le compte de la simulation est « La fin doit suivre le début. »
		Et aucune simulation n'a été lancée

	Scénario: Une simulation impossible le dit, avec le message de Machin player
		Étant donné un Machin player qui simule sans base joignable
		Quand la fenêtre de l'interface s'ouvre
		Et je choisis « Ouvrir l'onglet Simulation » dans le menu « Affichage »
		Et je règle la simulation du « 2026-10-21 09:00 » au « 2026-10-21 09:03 »
		Et je lance la simulation
		Alors le compte de la simulation commence par « Simulation impossible : base de données injoignable »
		Et le bouton « Exporter… » de la simulation est inactif

	Scénario: Une nouvelle simulation remplace la précédente
		Quand la fenêtre de l'interface s'ouvre
		Et je choisis « Ouvrir l'onglet Simulation » dans le menu « Affichage »
		Et je règle la simulation du « 2026-10-21 09:00 » au « 2026-10-21 09:03 »
		Et je lance la simulation
		Et je règle la simulation du « 2026-10-21 09:00 » au « 2026-10-21 09:01 »
		Et je lance la simulation
		Alors la simulation montre les titres « Café à minuit »
		Et le compte de la simulation est « 1 passage, aucune alerte ni incident. Rien n'a été écrit en base. »
		Et 2 simulations ont été lancées

	Scénario: Une nouvelle simulation efface les alertes de la précédente
		Étant donné le sonore « Café à minuit » est à l'état « disabled » en base
		Et le sonore « Jingle » est à l'état « disabled » en base
		Quand la fenêtre de l'interface s'ouvre
		Et je choisis « Ouvrir l'onglet Simulation » dans le menu « Affichage »
		Et je règle la simulation du « 2026-10-21 09:00 » au « 2026-10-21 09:01 »
		Et je lance la simulation
		Et le sonore « Café à minuit » est à l'état « active » en base
		Et je lance la simulation
		Alors la simulation ne signale rien

	Scénario: Pendant une simulation, le tableau est grisé, sous un encadré qui en montre la progression
		https://github.com/dascritch/machincast/issues/996 : une longue simulation ne donnait aucun signe de vie.

		Étant donné un Machin player qui attend après le premier de ses trois sonores
		Quand la fenêtre de l'interface s'ouvre
		Et je choisis « Ouvrir l'onglet Simulation » dans le menu « Affichage »
		Et je règle la simulation du « 2026-10-21 09:00 » au « 2026-10-21 09:03 »
		Alors le tableau de la simulation n'est pas grisé, et n'a pas d'encadré
		Quand je lance la simulation, sans attendre sa fin
		Alors le tableau de la simulation est grisé, sous un encadré « Calcul en cours », en son milieu
		Et la barre de progression de l'encadré arrive à 33 %
		Et le compte de la simulation est vide
		Quand Machin player reprend, et finit la simulation
		Alors la barre de progression de l'encadré est arrivée à 100 %
		Et le tableau de la simulation n'est pas grisé, et n'a pas d'encadré
		Et la simulation montre les titres « Café à minuit », « Jingle », « Café à minuit »

	Scénario: Pendant une simulation, on ne relance ni n'exporte ; fermer l'onglet l'arrête
		Quand la fenêtre de l'interface s'ouvre
		Et je choisis « Ouvrir l'onglet Simulation » dans le menu « Affichage »
		Et je règle la simulation du « 2026-10-21 09:00 » au « 2026-10-21 09:03 »
		Et je lance la simulation
		Et Machin player attend avant de simuler
		Et je lance la simulation, sans attendre sa fin
		Alors le bouton « Simuler » de la simulation est inactif
		Et le bouton « Exporter… » de la simulation est inactif
		Quand je ferme l'onglet « Simulation »
		Alors le Machin player de la simulation est arrêté
		Et le répertoire temporaire de la simulation n'existe plus

	Scénario: Un Machin player qui échoue après avoir écrit ses sorties ne donne aucun résultat
		Étant donné un Machin player qui échoue après avoir simulé
		Quand la fenêtre de l'interface s'ouvre
		Et je choisis « Ouvrir l'onglet Simulation » dans le menu « Affichage »
		Et je règle la simulation du « 2026-10-21 09:00 » au « 2026-10-21 09:03 »
		Et je lance la simulation
		Alors le compte de la simulation est « Simulation impossible : dernier échec »
		Et la simulation montre aucun passage
		Et le tableau de la simulation n'est pas grisé, et n'a pas d'encadré
		Et le bouton « Exporter… » de la simulation est inactif
		Et le bouton « Simuler » de la simulation est actif

	Scénario: La simulation est celle de Machin player, par le Python de l'interface, avec sa configuration
		Alors la commande de simulation pour « /etc/machincast.toml » est Machin player --config « /etc/machincast.toml »

	# ─── Export ────────────────────────────────────────────────

	Plan du scénario: Le résultat s'exporte au format du filtre choisi, avec son extension
		Quand la fenêtre de l'interface s'ouvre
		Et je choisis « Ouvrir l'onglet Simulation » dans le menu « Affichage »
		Et je règle la simulation du « 2026-10-21 09:00 » au « 2026-10-21 09:03 »
		Et je lance la simulation
		Et j'exporte la simulation sous « <nom> », avec le filtre « <filtre> »
		Alors le sélecteur d'export a proposé « simulation-2026-10-21T0900-2026-10-21T0903.csv »
		Et le fichier « <fichier> » exporté est la sortie <format> de la simulation
		Et la barre d'état a annoncé l'export de la simulation dans « <fichier> »

		Exemples:
			| nom             | filtre                | fichier             | format |
			| grille.csv      | Tableur CSV (*.csv)   | grille.csv          | .csv   |
			| grille          | Playlist PLS (*.pls)  | grille.pls          | .pls   |
			| grille.html     | Page HTML (*.html)    | grille.html         | .html  |
			| matinale.flac   | Tableur CSV (*.csv)   | matinale.flac.csv   | .csv   |

	# ─── Export en son (https://github.com/dascritch/machincast/issues/107) ───
	# Le mixage et ses refus sont essayés dans tests/features/simulation_sound.feature.

	Plan du scénario: Le son de la simulation s'exporte, à la qualité choisie
		Quand la fenêtre de l'interface s'ouvre
		Et je choisis « Ouvrir l'onglet Simulation » dans le menu « Affichage »
		Et je règle la simulation du « 2026-10-21 09:00 » au « 2026-10-21 09:03 »
		Et je lance la simulation
		Et j'exporte le son de la simulation sous « secours », avec le filtre « <filtre> », à 128 kb/s
		Alors la fenêtre de qualité a proposé 192 kb/s, pour une durée de « 3:00 » et une taille estimée à « 4,3 Mo »
		Et elle a estimé à « 2,9 Mo » la qualité choisie
		Et elle n'a pas parlé de silence
		Et le fichier « <fichier> » exporté est un sonore de 3 minutes
		Et la barre d'état a annoncé l'export en son dans « <fichier> », et sa taille
		Et le tableau de la simulation n'est pas grisé, et n'a pas d'encadré
		Et le bouton « Exporter… » de la simulation est actif

		Exemples:
			| filtre                  | fichier     |
			| Son Ogg Vorbis (*.ogg)  | secours.ogg |
			| Son MP3 (*.mp3)         | secours.mp3 |
			| Son M4A, en AAC (*.m4a) | secours.m4a |

	Scénario: Pendant l'export en son, un encadré en montre la progression, et un bouton l'annule
		Étant donné un export en son qui attend après sa première seconde
		Quand la fenêtre de l'interface s'ouvre
		Et je choisis « Ouvrir l'onglet Simulation » dans le menu « Affichage »
		Et je règle la simulation du « 2026-10-21 09:00 » au « 2026-10-21 09:01 »
		Et je lance la simulation
		Et j'exporte le son de la simulation sous « secours.ogg », avec le filtre « Son Ogg Vorbis (*.ogg) », sans attendre sa fin
		Alors le tableau de la simulation est grisé, sous un encadré « Export vers secours.ogg », en son milieu
		Et la barre de progression de l'encadré arrive à 1 %
		Et le bouton « Simuler » de la simulation est inactif
		Et le bouton « Exporter… » de la simulation est inactif
		Quand je clique sur « Annuler l'export » dans l'encadré
		Alors la barre d'état dit que « secours.ogg » n'a pas été créé
		Et aucun fichier n'a été exporté
		Et le tableau de la simulation n'est pas grisé, et n'a pas d'encadré

	Scénario: Fermer l'onglet pendant l'export en son l'arrête, sans rien laisser
		Étant donné un export en son qui attend après sa première seconde
		Quand la fenêtre de l'interface s'ouvre
		Et je choisis « Ouvrir l'onglet Simulation » dans le menu « Affichage »
		Et je règle la simulation du « 2026-10-21 09:00 » au « 2026-10-21 09:01 »
		Et je lance la simulation
		Et j'exporte le son de la simulation sous « secours.ogg », avec le filtre « Son Ogg Vorbis (*.ogg) », sans attendre sa fin
		Et la barre de progression de l'encadré arrive à 1 %
		Et je ferme l'onglet « Simulation »
		Alors aucun fichier n'a été exporté

	Scénario: Un sonore illisible, et un export refusé, se disent dans une fenêtre
		Étant donné le fichier « …/cafe/jingle.flac » est illisible
		Quand la fenêtre de l'interface s'ouvre
		Et je choisis « Ouvrir l'onglet Simulation » dans le menu « Affichage »
		Et je règle la simulation du « 2026-10-21 09:00 » au « 2026-10-21 09:02 »
		Et je lance la simulation
		Et j'exporte le son de la simulation sous « secours.ogg », avec le filtre « Son Ogg Vorbis (*.ogg) », à 128 kb/s
		Alors une fenêtre dit que « jingle.flac » est « illisible, silencieux dans l'export »
		Et le fichier « secours.ogg » exporté est un sonore de 2 minutes
		Quand j'exporte le son de la simulation sous « secours.ogg », avec le filtre « Son Ogg Vorbis (*.ogg) », à 128 kb/s
		Alors une fenêtre dit que « secours.ogg » est « MachinCast ne remplace jamais un fichier sonore »

	Scénario: Les streams de la période, silencieux à l'export, se disent avant de choisir la qualité
		Étant donné les sonores :
			| artist | title  | type   | state  | duration | location                      |
			|        | Direct | stream | active |          | http://127.0.0.1:9/aucun-flux |
		Et les événements :
			| name   | public_name | priority | starts_at           | ends_at             | days |
			| Direct |             | show     | 2026-10-21 09:01:00 | 2026-10-21 09:03:00 |      |
		Et l'événement « Direct » joue le sonore « Direct »
		Quand la fenêtre de l'interface s'ouvre
		Et je choisis « Ouvrir l'onglet Simulation » dans le menu « Affichage »
		Et je règle la simulation du « 2026-10-21 09:00 » au « 2026-10-21 09:04 »
		Et je lance la simulation
		Et j'abandonne l'export en son au choix de la qualité
		Alors la fenêtre de qualité a dit « Silence de 2:00 à la place des streams et des entrées audio : une simulation ne les capte pas. »
		Et aucun fichier n'a été exporté

	# ─── Filtres (https://github.com/dascritch/machincast/issues/827) ───

	Scénario: Le texte et les filtres ne gardent que leurs passages, et le compte le dit
		Quand la fenêtre de l'interface s'ouvre
		Et je choisis « Ouvrir l'onglet Simulation » dans le menu « Affichage »
		Et je règle la simulation du « 2026-10-21 09:00 » au « 2026-10-21 09:03 »
		Et je lance la simulation
		Et je choisis « Seulement les sonores sans artiste » au clic droit sur la cellule « Les Gaufres » du tableau
		Alors les filtres posés sur le tableau sont « Sans artiste »
		Et la simulation montre les titres « Jingle »
		Et le compte de la simulation est « 1 passage sur 3, aucune alerte ni incident. Rien n'a été écrit en base. »
		Quand je choisis « Retirer tous les filtres » dans l'entonnoir du tableau
		Et je tape « CAFE A » dans le filtre de la simulation
		Alors la simulation montre les titres « Café à minuit », « Café à minuit »

	Scénario: Un filtre garde ou cache le dossier d'un sonore
		Quand la fenêtre de l'interface s'ouvre
		Et je choisis « Ouvrir l'onglet Simulation » dans le menu « Affichage »
		Et je règle la simulation du « 2026-10-21 09:00 » au « 2026-10-21 09:03 »
		Et je lance la simulation
		Et je choisis « Cacher le dossier « musique » » au clic droit sur l'emplacement de « Café à minuit »
		Alors les filtres posés sur le tableau sont « Sauf dossier : musique »
		Et la simulation montre les titres « Jingle »

	Scénario: Un critère de l'entonnoir se demande au sonore de chaque passage, et se garde d'une simulation à l'autre
		Étant donné « Café à minuit » est créé le « 2026-10-01 08:30:00 » et diffusé 60 fois
		Quand la fenêtre de l'interface s'ouvre
		Et je choisis « Ouvrir l'onglet Simulation » dans le menu « Affichage »
		Et je choisis « Nombre de diffusions… » dans l'entonnoir du tableau
		Et je règle le critère sur « Seulement », « moins de », « 50 »
		Et je règle la simulation du « 2026-10-21 09:00 » au « 2026-10-21 09:03 »
		Et je lance la simulation
		Alors la simulation montre les titres « Jingle »
		Et le compte de la simulation est « 1 passage sur 3, aucune alerte ni incident. Rien n'a été écrit en base. »

	Scénario: Les passages masqués au public se cachent, depuis leur nom public
		Étant donné l'événement « Continue » a pour nom public « Radio Thune », et masque ses sonores
		Quand la fenêtre de l'interface s'ouvre
		Et je choisis « Ouvrir l'onglet Simulation » dans le menu « Affichage »
		Et je règle la simulation du « 2026-10-21 09:00 » au « 2026-10-21 09:03 »
		Et je lance la simulation
		Et je choisis « Cacher les sonores masqués au public » au clic droit sur la cellule « Radio Thune » du tableau
		Alors les filtres posés sur le tableau sont « Sauf masqué au public »
		Et le compte de la simulation est « 0 passage sur 3, aucune alerte ni incident. Rien n'a été écrit en base. »

	Plan du scénario: Avec un filtre, chaque sortie n'a que les passages montrés
		Quand la fenêtre de l'interface s'ouvre
		Et je choisis « Ouvrir l'onglet Simulation » dans le menu « Affichage »
		Et je règle la simulation du « 2026-10-21 09:00 » au « 2026-10-21 09:03 »
		Et je lance la simulation
		Et je choisis « Cacher l'artiste « Les Gaufres » » au clic droit sur la cellule « Les Gaufres » du tableau
		Et j'exporte la simulation sous « choix », avec le filtre « <filtre> »
		Alors le fichier exporté « choix<extension> » cite « Jingle » et la période, mais pas « Café à minuit »

		Exemples:
			| filtre               | extension |
			| Tableur CSV (*.csv)  | .csv      |
			| Playlist PLS (*.pls) | .pls      |
			| Page HTML (*.html)   | .html     |

	Scénario: Avec un filtre qui garde tout, ou refaites pour tous les passages, les sorties sont celles de Machin player
		Quand la fenêtre de l'interface s'ouvre
		Et je choisis « Ouvrir l'onglet Simulation » dans le menu « Affichage »
		Et je règle la simulation du « 2026-10-21 09:00 » au « 2026-10-21 09:03 »
		Et je lance la simulation
		Alors les sorties refaites pour tous les passages sont celles de Machin player

	Scénario: Abandonner l'export n'écrit rien
		Quand la fenêtre de l'interface s'ouvre
		Et je choisis « Ouvrir l'onglet Simulation » dans le menu « Affichage »
		Et je règle la simulation du « 2026-10-21 09:00 » au « 2026-10-21 09:03 »
		Et je lance la simulation
		Et j'abandonne l'export de la simulation
		Alors aucun fichier n'a été exporté
		Et la barre d'état n'a rien annoncé

	Scénario: Fermer l'onglet efface le répertoire temporaire de la simulation
		Quand la fenêtre de l'interface s'ouvre
		Et je choisis « Ouvrir l'onglet Simulation » dans le menu « Affichage »
		Et je règle la simulation du « 2026-10-21 09:00 » au « 2026-10-21 09:03 »
		Et je lance la simulation
		Et je ferme l'onglet « Simulation »
		Alors le répertoire temporaire de la simulation n'existe plus
