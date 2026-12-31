# language: fr
Fonctionnalité: Rappeler les sauvegardes d'un plan de reprise d'activité, sans base
	En tant que technicien radio,
	je veux que MachinCast me rappelle de refaire les exports trop vieux,
	afin de pouvoir réinstaller le poste après une panne.

	https://github.com/dascritch/machincast/issues/828. Les exports se lisent dans la liste des fichiers créés par MachinCast,
	fichiers-machincast.txt : leur nom porte leur date.

	Contexte:
		Étant donné l'horloge du rappel au « 2026-12-31 12:00 »

	# ─── Quand le bandeau se montre ────────────────────────────

	Plan du Scénario: Chaque export compte à part, et son âge se dit en jours
		Étant donné les fichiers créés par MachinCast :
			| fichier                                       |
			| /srv/sauvegardes/machincast-<base>.sql        |
			| /srv/sauvegardes/machincast-<paramètres>.toml |
		Alors le bandeau du rappel dit <bandeau>

		Exemples:
			| base                | paramètres          | bandeau                                                            |
			| 2026-12-30T08-00-00 | 2026-12-30T08-00-00 | rien                                                               |
			| 2026-12-01T12-00-01 | 2026-12-01T12-00-01 | rien                                                               |
			| 2026-12-01T12-00-00 | 2026-12-30T08-00-00 | « Exporter la base… » (il y a 30 jours) |
			| 2026-12-30T08-00-00 | 2026-11-01T12-00-00 | « Exporter le fichier de paramètres… » (il y a 60 jours) |
			| 2026-11-20T12-00-00 | 2026-11-01T12-00-00 | « Exporter la base… » (il y a 41 jours), « Exporter le fichier de paramètres… » (il y a 60 jours) |

	Scénario: Sans aucun export connu, le bandeau se montre tout de suite
		Étant donné les fichiers créés par MachinCast :
			| fichier                                |
			| /home/radio/.config/machincast/vues.ini |
		Alors le bandeau du rappel dit « Exporter la base… » (jamais fait), « Exporter le fichier de paramètres… » (jamais fait)

	Scénario: Seul le dernier export de chaque sorte compte, même parti du poste
		Étant donné les fichiers créés par MachinCast :
			| fichier                                              |
			| /srv/sauvegardes/machincast-2026-01-05T08-00-00.sql  |
			| /media/radio/CLE/machincast-2026-12-20T08-00-00.sql  |
			| /srv/sauvegardes/machincast-2026-11-05T08-00-00.sql  |
			| /srv/sauvegardes/machincast-2026-12-21T08-00-00.toml |
		Alors le bandeau du rappel dit rien

	Scénario: Le bandeau dit où aller, et rappelle les sonores
		Étant donné aucun fichier créé par MachinCast
		Alors le bandeau du rappel nomme « Exporter la base… », « Exporter le fichier de paramètres… » et « Copiez aussi vos sonores hors de cet ordinateur »

	Scénario: Seul l'export à refaire est recommandé
		Étant donné les fichiers créés par MachinCast :
			| fichier                                              |
			| /srv/sauvegardes/machincast-2026-12-20T08-00-00.toml |
		Alors le bandeau du rappel nomme « Exporter la base… »
		Et le bandeau du rappel ne nomme pas « Exporter le fichier de paramètres… »

	# ─── Le faire taire ────────────────────────────────────────

	Scénario: Refaire les exports fait disparaître le bandeau
		Étant donné aucun fichier créé par MachinCast
		Quand MachinCast exporte la base et les paramètres
		Alors le bandeau du rappel dit rien

	Scénario: « Me le rappeler plus tard » le cache pour le délai choisi
		Étant donné aucun fichier créé par MachinCast
		Et un premier rappel après 30 jours, et les suivants après 45 jours
		Quand je clique sur « Me le rappeler plus tard » dans le bandeau du rappel
		Alors le bandeau du rappel dit rien
		Quand 44 jours passent
		Alors le bandeau du rappel dit rien
		Quand 1 jour passe
		Alors le bandeau du rappel dit « Exporter la base… » (jamais fait), « Exporter le fichier de paramètres… » (jamais fait)

	Scénario: Le premier délai se règle
		Étant donné les fichiers créés par MachinCast :
			| fichier                                              |
			| /srv/sauvegardes/machincast-2026-11-01T12-00-00.sql  |
			| /srv/sauvegardes/machincast-2026-11-01T12-00-00.toml |
		Et un premier rappel après 90 jours, et les suivants après 30 jours
		Alors le bandeau du rappel dit rien

	Scénario: Une base injoignable ne montre rien, et le rappel revient avec elle
		Étant donné aucun fichier créé par MachinCast
		Et la base du rappel est injoignable
		Alors le bandeau du rappel dit rien
		Quand la base du rappel répond de nouveau
		Alors le bandeau du rappel dit « Exporter la base… » (jamais fait), « Exporter le fichier de paramètres… » (jamais fait)

	Scénario: Un rappel remis à plus tard sans base se dit au journal, et le bandeau reste
		Étant donné aucun fichier créé par MachinCast
		Alors le bandeau du rappel dit « Exporter la base… » (jamais fait), « Exporter le fichier de paramètres… » (jamais fait)
		Étant donné la base du rappel est injoignable
		Quand je clique sur « Me le rappeler plus tard » dans le bandeau du rappel
		Alors le journal dit « Rappel P.R.A. : connexion refusée »
		Et le bandeau du rappel dit « Exporter la base… » (jamais fait), « Exporter le fichier de paramètres… » (jamais fait)

	# ─── La fenêtre du plugin ──────────────────────────────────

	Scénario: La fenêtre dit les derniers exports, et règle les deux délais
		Étant donné les fichiers créés par MachinCast :
			| fichier                                             |
			| /srv/sauvegardes/machincast-2026-12-01T12-00-00.sql |
		Quand j'ouvre la fenêtre du rappel
		Alors la fenêtre du rappel dit « 2026-12-01 12:00:00 » pour la base, et « jamais » pour les paramètres
		Et les délais vont de 30 à 90 jours
		Et « Enregistrer » est grisé
		Quand je règle le premier rappel à 60 jours, et les suivants à 40 jours
		Et j'enregistre la fenêtre du rappel
		Alors les délais enregistrés sont 60 et 40 jours
		Et la fenêtre du rappel dit « Enregistré. »
		Et le bandeau du rappel dit « Exporter le fichier de paramètres… » (jamais fait)

	Scénario: Régler les délais garde le rappel remis à plus tard
		Étant donné aucun fichier créé par MachinCast
		Quand je clique sur « Me le rappeler plus tard » dans le bandeau du rappel
		Et j'ouvre la fenêtre du rappel
		Et je règle le premier rappel à 60 jours, et les suivants à 40 jours
		Et j'enregistre la fenêtre du rappel
		Alors le bandeau du rappel dit rien
