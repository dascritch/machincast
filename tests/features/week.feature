# language: fr
Fonctionnalité: Le premier jour de la semaine
	En tant que programmateur de l'antenne,
	je veux choisir quand commence la semaine,
	afin de lire une semaine selon mes préférences culturelles.

	https://github.com/dascritch/machincast/issues/762 : le réglage first_day de la section [grid] de machincast.toml,
	« system » par défaut, le premier jour de la locale du poste, ou « monday », ou « sunday »
	(machincast.shared.week). Chaque binaire le règle à son démarrage ; sans réglage, c'est le lundi.

	Plan du scénario: « system » prend le premier jour de la semaine de la locale du poste, ou le lundi si elle ne le dit pas
		La locale C ou POSIX, celle d'un service sans locale, ne dit rien : glibc y prend le dimanche américain.
		Quand la locale LC_TIME est « <locale> », et « locale -k first_weekday week-1stday » répond « <réponse> »
		Alors la semaine commence le <jour>

		Exemples:
			| locale      | réponse                                     | jour     |
			| fr_FR.UTF-8 | first_weekday=2, week-1stday=19971130       | lundi    |
			| en_US.UTF-8 | first_weekday=1, week-1stday=19971130       | dimanche |
			| he_IL.UTF-8 | first_weekday=1, week-1stday=19971130       | dimanche |
			| C.UTF-8     | first_weekday=1, week-1stday=19971130       | lundi    |
			| POSIX       | first_weekday=1, week-1stday=19971130       | lundi    |
			| fr_FR.UTF-8 | illisible                                   | lundi    |

	Plan du scénario: Le réglage donne le début de la semaine, et l'ordre de ses jours
		Quand le premier jour de la semaine est réglé sur « <réglage> »
		Alors la semaine du jeudi 2026-12-03 va du <début> au <fin>
		Et ses jours se lisent dans l'ordre « <ordre> »

		Exemples:
			| réglage | début             | fin                 | ordre                        |
			| monday  | lundi 2026-11-30  | dimanche 2026-12-06 | lun mar mer jeu ven sam dim  |
			| sunday  | dimanche 2026-11-29 | samedi 2026-12-05 | dim lun mar mer jeu ven sam  |

	Scénario: Le premier jour de la semaine d'un binaire vient de sa configuration
		Étant donné une configuration où la clé « grid.first_day » vaut « sunday »
		Quand un binaire démarre avec cette configuration
		Alors la semaine de ce binaire commence le dimanche

	Scénario: Le début d'un jour du calendrier d'un binaire vient de sa configuration
		https://github.com/dascritch/machincast/issues/787 : l'interface et Machin webserver le prennent à leur
		démarrage.
		Étant donné une configuration où la clé « grid.day_start » vaut « 4 »
		Quand un binaire démarre avec cette configuration
		Alors un jour du calendrier de ce binaire commence à 4 h
