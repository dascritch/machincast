# language: fr
Fonctionnalité: L'encart « Étiquettes » de la fiche d'un sonore, sans base
	En tant que programmateur musical,
	je veux poser des étiquettes à un sonore dans sa fiche,
	afin de décrire son genre, son ambiance ou son tempo avec mes propres mots.

	https://github.com/dascritch/machincast/issues/1096 : l'encart et sa saisie, sur des étiquettes en mémoire. tags.feature
	les montre dans la vraie fiche, sur la base de test.

	Contexte:
		Étant donné les étiquettes en mémoire :
			| type     | nom                           |
			| Ambiance | calme                         |
			| Ambiance | festif                        |
			| Genre    | chanson française sentimentale |
			| Genre    | polka                         |
			| Tempo    | 120bpm                        |
		Et un sonore qui porte « Genre : polka », « Ambiance : festif »

	# ─── Les étiquettes du sonore ──────────────────────────

	Scénario: Chaque étiquette dit son type, et elles se suivent par type puis par nom
		Quand l'encart de ce sonore s'ouvre
		Alors il montre « Ambiance : festif », « Genre : polka »

	Scénario: Retirer une étiquette ne s'écrit qu'avec la fiche
		Quand l'encart de ce sonore s'ouvre
		Et je retire « Ambiance : festif »
		Alors il montre « Genre : polka »
		Et la fiche est modifiée
		Et le sonore porte encore « Ambiance : festif », « Genre : polka »
		Quand la fiche s'enregistre
		Alors le sonore porte « Genre : polka »

	Scénario: Replié, l'encart dit encore les étiquettes
		Quand l'encart de ce sonore s'ouvre
		Alors son titre replié dit « Ambiance : festif, Genre : polka »

	Scénario: Une étiquette très longue est abrégée, et se lit en entier dans son infobulle
		Quand l'encart de ce sonore s'ouvre
		Et j'ajoute une étiquette de 200 lettres au type « Ambiance »
		Alors aucune pilule ne dépasse 340 pixels
		Et l'infobulle de cette étiquette la dit en entier

	Scénario: Une fiche qui ne change pas les étiquettes ne les réécrit pas
		https://github.com/dascritch/machincast/issues/1097 : elles ont pu changer dans une banque ou une recherche, la fiche
		restant ouverte.

		Quand l'encart de ce sonore s'ouvre
		Et le sonore reçoit « Tempo : 120bpm » ailleurs
		Et la fiche s'enregistre
		Alors le sonore porte « Ambiance : festif », « Genre : polka », « Tempo : 120bpm »

	Scénario: La copie d'un sonore reprend ses étiquettes
		Quand l'encart de ce sonore s'ouvre
		Et la fiche s'enregistre pour un autre sonore
		Alors cet autre sonore porte « Ambiance : festif », « Genre : polka »

	# ─── La saisie ─────────────────────────────────────────

	Plan du Scénario: La saisie propose les étiquettes qui existent, avec leur type
		Quand l'encart de ce sonore s'ouvre
		Et je tape « <texte> »
		Alors la saisie propose <propositions>

		Exemples:
			| texte | propositions                                                  |
			| CAL   | « calme — Ambiance »                                          |
			| ch    | « chanson française sentimentale — Genre »                    |
			| ambi  | « calme — Ambiance », « festif — Ambiance »                   |
			| franc | « chanson française sentimentale — Genre »                    |
			| genre | « chanson française sentimentale — Genre », « polka — Genre » |

	Scénario: Choisir une proposition l'ajoute, et vide la saisie
		Quand l'encart de ce sonore s'ouvre
		Et je tape « cal »
		Et je choisis la proposition « calme — Ambiance »
		Alors il montre « Ambiance : calme », « Ambiance : festif », « Genre : polka »
		Et la saisie est vide
		Et la fiche est modifiée

	Scénario: Entrée ajoute l'étiquette qui porte ce nom, sans tenir compte des majuscules ni des espaces
		Quand l'encart de ce sonore s'ouvre
		Et je tape «   120BPM » puis Entrée
		Alors il montre « Ambiance : festif », « Genre : polka », « Tempo : 120bpm »
		Et la saisie est vide

	Scénario: Une étiquette que le sonore porte déjà ne s'ajoute pas deux fois
		Quand l'encart de ce sonore s'ouvre
		Et je tape « Polka » puis Entrée
		Alors il montre « Ambiance : festif », « Genre : polka »
		Et la saisie est vide
		Et la fiche n'est pas modifiée

	Scénario: Un nom que deux types ont laisse choisir entre les deux
		Étant donné l'étiquette « Tempo : calme » en mémoire
		Quand l'encart de ce sonore s'ouvre
		Et je tape « calme » puis Entrée
		Alors il montre « Ambiance : festif », « Genre : polka »
		Et la saisie propose « calme — Ambiance », « calme — Tempo »

	# ─── Une nouvelle étiquette ────────────────────────────

	Scénario: Un nom inconnu demande son type, obligatoire
		Quand l'encart de ce sonore s'ouvre
		Alors la saisie ne demande pas de type
		Quand je tape « planant »
		Alors la saisie demande un type parmi « Ambiance », « Genre », « Tempo », sans en choisir un
		Et le bouton « Créer « planant » » est grisé
		Quand je choisis le type « Ambiance »
		Et je clique sur « Créer « planant » »
		Alors il montre « Ambiance : festif », « Ambiance : planant », « Genre : polka »
		Et la saisie est vide
		Et la saisie ne demande pas de type

	Scénario: Entrée demande le type d'un nom qui n'est que le début d'un autre
		Quand l'encart de ce sonore s'ouvre
		Et je tape « cal »
		Alors la saisie ne demande pas de type
		Quand je tape « cal » puis Entrée
		Alors la saisie demande un type parmi « Ambiance », « Genre », « Tempo », sans en choisir un

	Scénario: Un type nouveau s'écrit, et ne se crée qu'avec la fiche
		Quand l'encart de ce sonore s'ouvre
		Et je tape « années 80 »
		Et j'écris le type « Époque » puis Entrée
		Alors il montre « Ambiance : festif », « Époque : années 80 », « Genre : polka »
		Et les types en mémoire sont « Ambiance », « Genre », « Tempo »
		Quand la fiche s'enregistre
		Alors les types en mémoire sont « Ambiance », « Époque », « Genre », « Tempo »
		Et le sonore porte « Ambiance : festif », « Époque : années 80 », « Genre : polka »

	Scénario: Un type écrit avec d'autres majuscules est celui qui existe
		Quand l'encart de ce sonore s'ouvre
		Et je tape « planant »
		Et j'écris le type « ambiance » puis Entrée
		Alors il montre « Ambiance : festif », « Ambiance : planant », « Genre : polka »

	Scénario: Une étiquette créée puis retirée se propose encore dans la fiche
		Quand l'encart de ce sonore s'ouvre
		Et je tape « planant »
		Et j'écris le type « Ambiance » puis Entrée
		Et je retire « Ambiance : planant »
		Et je tape « plan »
		Alors la saisie propose « planant — Ambiance »

	Scénario: Un nom tapé mais pas ajouté refuse l'enregistrement
		Quand l'encart de ce sonore s'ouvre
		Et je tape « planant »
		Alors la fiche refuse de s'enregistrer : « L'étiquette « planant » n'est pas ajoutée : Entrée l'ajoute, ou effacez-la. »
