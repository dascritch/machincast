# language: fr
Fonctionnalité: Les métadonnées d'un événement, qu'un plugin donne aux publications
	En tant que développeur d'un plugin,
	je veux un point d'extension qui donne les métadonnées d'un événement, ses liens, ses textes et ses images,
	afin que le push et les calendriers exportés les publient.

	https://github.com/dascritch/machincast/issues/649. Le point du cœur « grid.event_metadata » est demandé avec
	« event », l'identifiant de l'événement, ou rien pour les champs eux-mêmes, avec la valeur de la radio. Le plugin
	répond les valeurs par nom de champ, en texte ; le premier plugin qui donne un champ l'emporte.

	Scénario: Sans plugin, un événement n'a pas de métadonnées
		Alors les métadonnées de l'événement 1 sont {}
		Et les champs de métadonnées sont {}

	Scénario: Le plugin donne les métadonnées d'un événement, et les champs avec la valeur de la radio
		Étant donné le plugin « fiches » qui répond {"podcast": "https://radio.example/matinale"} pour l'événement 1, et {"podcast": "https://radio.example/podcasts", "facebook": ""} sans événement
		Alors les métadonnées de l'événement 1 sont {"podcast": "https://radio.example/matinale"}
		Et les champs de métadonnées sont {"facebook": "", "podcast": "https://radio.example/podcasts"}

	Scénario: Le premier plugin qui donne un champ l'emporte ; une réponse qui n'est pas un objet de textes est ignorée
		Étant donné le plugin « fiches » qui répond {"podcast": "https://radio.example/matinale"} pour l'événement 1, et {} sans événement
		Et le plugin « autres » qui répond {"podcast": "https://autre.example", "sponsor": "Boulangerie", "logo": 3} pour l'événement 1, et "faux" sans événement
		Alors les métadonnées de l'événement 1 sont {"podcast": "https://radio.example/matinale", "sponsor": "Boulangerie"}
		Et les champs de métadonnées sont {}
