# language: fr
Fonctionnalité: Envoyer les documents de Push dans un canal Slack (https://github.com/dascritch/machincast/issues/395)
	En tant que technicien radio,
	je veux que « push » écrive dans un canal Slack,
	afin que l'équipe réagisse au plus vite à un problème de diffusion.

	Contexte:
		Étant donné un canal Slack en mémoire, au webhook « https://hooks.slack.example/services/T00/B00/secret »
		Et la clé des secrets « clé »

	Scénario: Un changement de l'antenne fait un message, le démarrage n'en fait pas
		Étant donné la destination « équipe » est enregistrée
		Et la publication « annonce », vers « équipe », avec le document « message.txt » : « {{ event(0).name }} commence »
		Quand l'événement « La matinale » passe à l'antenne
		Alors le canal n'a rien reçu
		Quand l'événement « Le journal » passe à l'antenne
		Alors le canal reçoit bientôt « Le journal commence »

	Plan du scénario: Un texte arrive tel qu'il est écrit : ni mise en forme, ni mention, ni lien caché
		Slack met en italique ce qui est entre deux « _ », comme un nom de fichier, et prévient tout le canal pour « <!channel> ».
		Quand la destination envoie « <texte> »
		Alors l'envoi réussit, en disant « un message dans le canal du webhook »
		Et le canal affiche « <texte> », sans mise en forme

		Exemples:
			| texte                                 |
			| fichier introuvable : /srv/ma_belle_chanson_live.flac |
			| <!channel> Simon & Nina *ici*         |

	Scénario: Un texte trop long se coupe après un mot
		Quand la destination envoie 50000 caractères
		Alors le canal reçoit 40000 caractères

	Plan du scénario: Un refus de Slack se dit, avec ce qu'il faut faire
		Étant donné Slack répond « <réponse> », au statut <statut>
		Quand la destination envoie « Bonjour »
		Alors l'envoi échoue, en disant « <raison> »

		Exemples:
			| réponse             | statut | raison                                                                 |
			| no_service          | 404    | HTTP 404, ce webhook n'existe plus : en créer un autre                 |
			| no_active_hooks     | 404    | HTTP 404, ce webhook n'existe plus : en créer un autre                 |
			| channel_is_archived | 410    | HTTP 410, le canal est archivé                                         |
			| action_prohibited   | 403    | HTTP 403, un administrateur de Slack l'interdit                        |
			| mot_inconnu         | 400    | HTTP 400, mot_inconnu                                                  |
			| <html>Panne</html>  | 502    | HTTP 502                                                               |
			| <html>Accueil</html> | 200   | cette adresse ne répond pas comme un webhook                           |

	Plan du scénario: Ce que dit l'envoi ne montre jamais l'adresse du webhook
		Une redirection garde souvent le même chemin, donc le secret ; elle ne se suit pas.
		Étant donné <panne>
		Quand la destination envoie « Bonjour »
		Alors l'envoi échoue, en disant « <raison> »

		Exemples:
			| panne                                        | raison            |
			| Slack redirige vers la même adresse en HTTPS | HTTP 301          |
			| Slack est injoignable                        | Connection refused |

	Plan du scénario: Une adresse mal écrite ne part pas
		Étant donné le webhook enregistré « <adresse> »
		Quand la destination envoie « Bonjour »
		Alors l'envoi échoue, en disant « donner l'adresse du webhook, https://hooks.slack.com/services/… »
		Et le canal n'a rien reçu

		Exemples:
			| adresse                            |
			|                                    |
			| hooks.slack.example/services/T00   |
			| https://hooks.slack.example        |
			| https://hooks.slack.example/a b    |

	Scénario: L'essai d'une publication envoie son texte
		Quand j'essaie la destination avec « La matinale commence »
		Alors le canal reçoit bientôt « La matinale commence »

	Scénario: Seul un texte part
		Quand la destination envoie l'image « affiche.jpg »
		Alors l'envoi échoue, en disant « HTTP 400, seul un texte part dans Slack, en .txt »
		Et la fenêtre refuse « affiche.jpg » : « « équipe » n'envoie que du texte, en .txt : affiche.jpg »
		Et la fenêtre accepte « message.txt »

	Scénario: La fenêtre règle le webhook, un secret, et l'essai part vraiment
		Quand la fenêtre du plugin s'ouvre
		Et je crée la destination « technique »
		Et je règle la destination :
			| champ              | valeur                                            |
			| Mode d'envoi       | Slack                                             |
			| Adresse du webhook | https://hooks.slack.example/services/T00/B00/secret |
		Alors la destination montre les champs « Mode d'envoi, Adresse du webhook, Tentatives, Attente entre les tentatives »
		Quand je clique sur « Tester la destination »
		Alors le résultat dit bientôt « “technique”: Envoyé : un message dans le canal du webhook »
		Et le canal reçoit bientôt « Essai de MachinCast : ses messages arriveront dans ce canal. »
		Quand j'enregistre la destination
		Alors « https://hooks.slack.example/services/T00/B00/secret » n'est enregistré que dans les secrets de « technique »
