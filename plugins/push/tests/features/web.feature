# language: fr
Fonctionnalité: Le web, pour les modes d'envoi qui parlent à un service
	Un mode d'envoi qui parle à un service par HTTP le fait par le port machincast_push.api.Web
	(https://github.com/dascritch/machincast/issues/1152). Ici, un vrai serveur, en local, répond à l'adaptateur.

	Contexte:
		Étant donné un service qui répond en JSON

	Scénario: Une question part par un GET, et la réponse se lit
		Étant donné que le service répond {"compte": "Radio Été"}
		Quand un mode d'envoi l'interroge
		Alors la réponse est {"compte": "Radio Été"}
		Et le service a reçu un GET, à l'en-tête « Authorization: Bearer hackme », sans corps

	Scénario: Ce qu'on lui donne part par un POST, en JSON
		Étant donné que le service répond {"id": 12}
		Quand un mode d'envoi lui donne {"status": "Café à minuit"}
		Alors la réponse est {"id": 12}
		Et le service a reçu un POST, à l'en-tête « Content-Type: application/json », de corps {"status": "Café à minuit"}

	Plan du scénario: Un refus se dit avec les mots du service, quand il en donne
		Étant donné que le service refuse, et répond <réponse>
		Quand un mode d'envoi l'interroge
		Alors l'échec se dit « <raison> »

		Exemples:
			| réponse                                        | raison                  |
			| {"error": "quota", "message": "trop d'envois"} | HTTP 503, trop d'envois |
			| {"error": "jeton inconnu"}                     | HTTP 503, jeton inconnu |
			| {"error": {"code": 7}}                         | HTTP 503                |
			| ["quota"]                                      | HTTP 503                |
			| <html>En panne</html>                          | HTTP 503                |
