# language: fr
Fonctionnalité: Les incidents de l'antenne partent en message, sans surveiller l'interface
	En tant que directeur d'antenne,
	je veux recevoir un e-mail dès qu'un incident survient à l'antenne,
	afin de pouvoir intervenir sans surveiller l'interface.

	https://github.com/dascritch/machincast/issues/687. Une publication peut se déclencher « à chaque incident » : Machin cast
	surveille le log, et envoie les incidents nouveaux par ses destinations, e-mail, Signal ou autre. Les incidents
	rapprochés ne font qu'un message. Ce qui est parti est retenu en base, par publication et par destination.

	Les scénarios se jouent en mémoire, à l'horloge du scénario ; le mode d'envoi « Crieur » publie des messages.

	Contexte:
		Étant donné un plugin qui ajoute le mode d'envoi « Crieur »
		Et la destination « place », du mode « crieur »
		Et la publication « alerte », vers « place », à chaque incident, au plus toutes les 5 minutes
		Et Machin cast surveille le log

	Scénario: Un incident part quelques secondes après avoir été noté, avec ceux qui le suivent aussitôt
		Quand l'incident « dead air » est noté : « panne »
		Et 5 secondes passent
		Et l'incident « playback blocked » est noté : « café.flac »
		Alors rien n'est crié
		Quand 6 secondes passent
		Alors le crieur a crié « 08:00 blanc : panne / 08:00 playback blocked : café.flac »
		Quand 5 minutes passent
		Alors le crieur a crié 1 fois

	Scénario: Les incidents rapprochés ne font qu'un message par intervalle
		Quand l'incident « dead air » est noté : « panne »
		Et 11 secondes passent
		Et l'incident « dead air » est noté : « encore »
		Et 1 minutes passent
		Et l'incident « dead air » est noté : « toujours »
		Et 1 minutes passent
		Alors le crieur a crié 1 fois
		Quand 3 minutes passent
		Alors le crieur a crié « 08:00 blanc : encore / 08:01 blanc : toujours »

	Scénario: Seuls les incidents partent, pas les alertes ni les informations
		Quand l'alerte « blank » est notée : « rien à jouer »
		Et l'information « start » est notée : « démarrage »
		Et 1 minutes passent
		Alors rien n'est crié

	Scénario: Une publication nouvelle ne raconte pas les incidents d'avant
		Étant donné la publication « autre », vers « place », à chaque incident, au plus toutes les 5 minutes
		Et l'incident « dead air » est noté : « avant »
		Et Machin cast surveille le log
		Quand 6 minutes passent
		Alors le crieur a crié 1 fois

	Scénario: Machin cast relancé reprend où il en était, sans rien répéter
		Quand l'incident « dead air » est noté : « déjà dit »
		Et 11 secondes passent
		Alors le crieur a crié 1 fois
		Quand Machin cast s'arrête
		Et l'incident « dead air » est noté : « pendant son absence »
		Et 6 minutes passent
		Et Machin cast est relancé, et surveille le log
		Alors le crieur a crié « 08:00 blanc : pendant son absence »
		Et le crieur a crié 2 fois

	Scénario: Un incident de plus d'un jour ne part plus
		Quand Machin cast s'arrête
		Et l'incident « dead air » est noté : « ancien »
		Et 1500 minutes passent
		Et Machin cast est relancé, et surveille le log
		Alors rien n'est crié

	Scénario: Un message qui n'a pas pu partir garde ses incidents, et part avec les suivants
		Étant donné le crieur est aphone
		Quand l'incident « dead air » est noté : « panne »
		Et 11 secondes passent
		Alors le dernier incident du log est « push failed » : « “place”: alerte: aphone »
		Quand le crieur retrouve sa voix
		Et 4 minutes passent
		Alors rien n'est crié
		Quand 1 minutes passent
		Alors le crieur a crié « 08:00 blanc : panne / 08:00 push a échoué : « place » : alerte : aphone »

	Scénario: Chaque destination a ses propres incidents à recevoir
		Étant donné la destination « site », en HTTP, injoignable
		Et la publication « alerte », vers « place » et « site », à chaque incident, au plus toutes les 5 minutes
		Et Machin cast surveille le log
		Quand l'incident « dead air » est noté : « panne »
		Et 11 secondes passent
		Alors le crieur a crié « 08:00 blanc : panne »
		Quand 5 minutes passent
		Alors le crieur a crié 2 fois

	Scénario: Les incidents partent même une fois l'antenne finie
		Machin player arrêté, c'est là que le message est le plus utile.
		Quand l'antenne est finie depuis 30 secondes
		Et l'incident « silence on air » est noté : « antenne muette »
		Et 11 secondes passent
		Alors le crieur a crié « 08:00 silence on air : antenne muette »

	Scénario: Une base injoignable n'arrête pas la surveillance
		Quand la base devient injoignable
		Et 1 minutes passent
		Et la base répond de nouveau
		Et l'incident « dead air » est noté : « panne »
		Et 11 secondes passent
		Alors le crieur a crié « 08:01 blanc : panne »

	Scénario: Un template qui ne se rend pas n'envoie rien, et garde les incidents
		Étant donné la publication « alerte », vers « place », à chaque incident, au template « {{ inconnu }} »
		Quand l'incident « dead air » est noté : « panne »
		Et 11 secondes passent
		Alors rien n'est crié
		Et le dernier incident du log est « push failed » : « “alerte”: message.txt: ligne 1 : 'inconnu' is undefined »
		Étant donné la publication « alerte », vers « place », à chaque incident, au template « {{ incidents()[0].message }} »
		Quand 5 minutes passent
		Alors le crieur a crié « panne »

	Scénario: Une publication désactivée n'envoie rien
		Étant donné la publication désactivée « alerte », vers « place », à chaque incident
		Quand l'incident « dead air » est noté : « panne »
		Et 11 secondes passent
		Alors rien n'est crié

	Scénario: Un déclencheur changé repart de maintenant
		Étant donné la publication « alerte », vers « place », chaque jour, même sans incident
		Et Machin cast surveille le log
		Et l'incident « dead air » est noté : « avant »
		Et la publication « alerte », vers « place », à chaque incident, au plus toutes les 5 minutes
		Et Machin cast surveille le log
		Quand l'incident « dead air » est noté : « panne »
		Et 11 secondes passent
		Alors le crieur a crié « 08:00 blanc : panne »
		Et le crieur a crié 1 fois

	# ─── La fin d'un incident (https://github.com/dascritch/machincast/issues/395) ───
	# En tant que technicien radio, je veux être prévenu quand un incident se termine, afin de ne pas me déplacer pour rien.

	Plan du scénario: La fin d'un incident part à part, et n'est pas un incident de plus
		Étant donné la publication « fin », vers « place », à la fin d'un incident
		Et Machin cast surveille le log
		Quand l'incident « <début> » est noté : « panne »
		Et 11 secondes passent
		Alors le crieur a crié « 08:00 <début en français> : panne »
		Quand 6 minutes passent
		Et <la fin> « <fin> » est notée : « finie »
		Et 11 secondes passent
		Alors le crieur a crié « 08:06 <fin en français> : finie »
		Et le crieur a crié 2 fois

		Exemples:
			| début                  | début en français         | la fin        | fin                       | fin en français           |
			| silence on the antenna | blanc entendu à l'antenne | l'information | sound back on the antenna | retour du son à l'antenne |
			| dropped stream         | flux tombé                | l'incident    | stream resumption         | reprise du flux           |

	Scénario: Le bilan quotidien dit aussi la fin des incidents
		Étant donné la publication « bilan », vers « place », chaque jour à l'heure de la tâche quotidienne
		Et Machin cast surveille le log
		Et l'incident « silence on the antenna » est noté : « muette »
		Et l'information « sound back on the antenna » est notée : « revenu »
		Quand 120 minutes passent
		Alors le crieur a crié « bilan : 08:00 incident, blanc entendu à l'antenne : muette / 08:00 info, retour du son à l'antenne : revenu »

	# ─── Le bilan quotidien (https://github.com/dascritch/machincast/issues/688) ───
	# En tant que directeur d'antenne, je veux recevoir chaque jour par e-mail le bilan des incidents de la veille, afin de
	# suivre la santé de l'antenne sans ouvrir l'interface. Il est 8 h ; le bilan part à l'heure de la tâche quotidienne, 10 h.

	Scénario: Le bilan part une fois par jour, avec les incidents et les alertes du dernier jour
		Étant donné la publication « bilan », vers « place », chaque jour à l'heure de la tâche quotidienne
		Et Machin cast surveille le log
		Et l'incident « dead air » est noté : « panne »
		Et l'alerte « blank » est notée : « rien à jouer »
		Et l'information « start » est notée : « démarrage »
		Quand 119 minutes passent
		Alors aucun bilan n'est crié
		Quand 1 minutes passent
		Alors le crieur a crié « bilan : 08:00 incident, blanc : panne / 08:00 alerte, blank : rien à jouer »
		Et 1 bilan est crié
		Quand 60 minutes passent
		Alors 1 bilan est crié

	Scénario: Un jour sans incident ni alerte, le bilan ne part pas
		Étant donné la publication « bilan », vers « place », chaque jour à l'heure de la tâche quotidienne
		Et Machin cast surveille le log
		Et l'information « start » est notée : « démarrage »
		Quand 3000 minutes passent
		Alors aucun bilan n'est crié

	Scénario: Un jour sans incident ni alerte, le bilan part s'il est demandé
		Étant donné la publication « bilan », vers « place », chaque jour, même sans incident
		Et Machin cast surveille le log
		Quand 120 minutes passent
		Alors le crieur a crié « bilan : rien à signaler »

	Scénario: Le poste éteint à l'heure du bilan, il part à son retour, une seule fois
		Étant donné la publication « bilan », vers « place », chaque jour, même sans incident
		Et Machin cast surveille le log
		Quand Machin cast s'arrête
		Et 180 minutes passent
		Et Machin cast est relancé, et surveille le log
		Alors 1 bilan est crié
		Quand Machin cast s'arrête
		Et Machin cast est relancé, et surveille le log
		Alors 1 bilan est crié

	Scénario: Une publication créée après l'heure attend le lendemain
		Quand 180 minutes passent
		Étant donné la publication « bilan », vers « place », chaque jour, même sans incident
		Et Machin cast surveille le log
		Quand 60 minutes passent
		Alors aucun bilan n'est crié
		Quand 1380 minutes passent
		Alors 1 bilan est crié

	Scénario: Un bilan qui n'a pas pu partir part plus tard
		Étant donné la publication « bilan », vers « place », chaque jour, même sans incident
		Et Machin cast surveille le log
		Et le crieur est aphone
		Quand 120 minutes passent
		Et le crieur retrouve sa voix
		Alors aucun bilan n'est crié
		Quand 5 minutes passent
		Alors 1 bilan est crié

	# ─── La fenêtre ─────────────────────────────────────────

	Scénario: L'intervalle ne se règle que pour ce déclencheur, et s'enregistre
		Quand la fenêtre du plugin s'ouvre
		Et je crée la publication « urgence »
		Alors le champ « Au plus un envoi toutes les » est masqué
		Quand je règle le déclencheur « À chaque incident »
		Alors le champ « Au plus un envoi toutes les » montre « 5 minutes »
		Et le champ « Grille publiée » est masqué
		Quand je règle l'intervalle sur 20 minutes
		Et j'enregistre la publication
		Alors la publication « urgence » est enregistrée, à chaque incident, au plus toutes les 20 minutes

	Scénario: La fin d'un incident se choisit comme déclencheur, et s'essaie
		Quand la fenêtre du plugin s'ouvre
		Et je crée la publication « fin »
		Et je règle le déclencheur « À la fin d'un incident »
		Alors le champ « Au plus un envoi toutes les » montre « 5 minutes »
		Quand j'ajoute un document du modèle « Fin d'un incident, l'objet de l'e-mail »
		Et je clique sur « Tester les documents »
		Alors l'aperçu montre « MachinCast : retour du son à l'antenne »
		Quand j'ajoute un document du modèle « Incidents, le texte du message »
		Et je clique sur « Tester les documents »
		Alors l'aperçu montre :
			"""
			01/12/2026 07:59, retour du son à l'antenne : le son est revenu après 42 s de blanc

			"""

	Scénario: Les modèles d'incidents font l'objet et le texte d'un e-mail
		Quand la fenêtre du plugin s'ouvre
		Et je crée la publication « urgence »
		Et j'ajoute un document du modèle « Incidents, l'objet de l'e-mail »
		Et je clique sur « Tester les documents »
		Alors l'aperçu montre « MachinCast : 2 incidents »
		Quand j'ajoute un document du modèle « Incidents, le texte du message »
		Et je clique sur « Tester les documents »
		Alors l'aperçu montre :
			"""
			01/12/2026 07:58, lecture bloquée : /srv/café.flac
			01/12/2026 07:59, push a échoué : « site » : onair : HTTP 503

			"""

	Scénario: « Refaire l'envoi » envoie les incidents du dernier jour
		Étant donné l'incident « dead air » est noté : « panne »
		Quand la fenêtre du plugin s'ouvre
		Et je clique sur « Refaire l'envoi »
		Alors le crieur a crié bientôt « 08:00 blanc : panne »

	Scénario: Le bilan peut partir même sans incident, et ce réglage ne se montre que pour lui
		Quand la fenêtre du plugin s'ouvre
		Et je crée la publication « bilan »
		Alors la case « Envoyer aussi un jour sans incident ni alerte » est masquée
		Quand je règle le déclencheur « Chaque jour, le bilan des incidents »
		Alors le champ « Au plus un envoi toutes les » est masqué
		Quand je coche « Envoyer aussi un jour sans incident ni alerte »
		Et j'enregistre la publication
		Alors la publication « bilan » est enregistrée, chaque jour, même sans incident

	Scénario: Les modèles du bilan font l'objet et le texte d'un e-mail
		Quand la fenêtre du plugin s'ouvre
		Et je crée la publication « bilan »
		Et j'ajoute un document du modèle « Bilan des incidents, l'objet de l'e-mail »
		Et je clique sur « Tester les documents »
		Alors l'aperçu montre « MachinCast, 01/12/2026 : 2 incidents ou alertes »
		Quand j'ajoute un document du modèle « Bilan des incidents, le texte du message »
		Et je clique sur « Tester les documents »
		Alors l'aperçu montre :
			"""
			01/12/2026 07:58, incident, lecture bloquée : /srv/café.flac
			01/12/2026 07:59, incident, push a échoué : « site » : onair : HTTP 503

			"""
