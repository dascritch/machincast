# language: fr
Fonctionnalité: Gérer les types et les étiquettes, sans base
	En tant que programmateur musical,
	je veux renommer, regrouper et supprimer les étiquettes et leurs types,
	afin de garder un vocabulaire propre.

	https://github.com/dascritch/machincast/issues/1098 : la fenêtre du plugin, menu « Plugins », et les règles d'un type, sur
	des étiquettes en mémoire.

	Contexte:
		Étant donné les étiquettes en mémoire :
			| type     | nom     |
			| Ambiance | calme   |
			| Ambiance | festif  |
			| Genre    | polka   |
			| Tempo    | 120bpm  |
		Et les sonores en mémoire :
			| sonore   | étiquettes                              |
			| Valse    | « Ambiance : festif », « Ambiance : calme » |
			| Marche   | « Ambiance : festif », « Genre : polka »    |
			| Berceuse | « Ambiance : calme »                    |

	# ─── La fenêtre ────────────────────────────────────────

	Scénario: Les types et leurs étiquettes, avec le nombre de sonores de chacune
		Quand j'ouvre la fenêtre des étiquettes
		Alors elle montre :
			| ligne      | sonores |
			| Ambiance   |         |
			| — calme    | 2       |
			| — festif   | 2       |
			| Genre      |         |
			| — polka    | 1       |
			| Tempo      |         |
			| — 120bpm   | 0       |

	Scénario: Renommer une étiquette
		Quand j'ouvre la fenêtre des étiquettes
		Et je renomme « Ambiance : festif » en « dansant »
		Alors « Ambiance : dansant » est sur « Valse », « Marche »
		Et la fenêtre dit « « festif » s'appelle maintenant « dansant » »

	Scénario: Changer les seules majuscules d'une étiquette ne la réunit à rien
		Quand j'ouvre la fenêtre des étiquettes
		Et je renomme « Ambiance : festif » en « Festif »
		Alors « Ambiance : Festif » est sur « Valse », « Marche »
		Et aucune question n'est posée

	Scénario: Renommer une étiquette du nom d'une autre propose de les réunir
		Quand j'ouvre la fenêtre des étiquettes
		Et je renomme « Ambiance : festif » en « CALME », et confirme
		Alors la question est « « calme » existe déjà dans « Ambiance ». Y réunir « festif » ? Ses sonores (2) recevront « calme ». »
		Et « Ambiance : calme » est sur « Valse », « Marche », « Berceuse »
		Et « Ambiance : festif » n'existe plus

	Scénario: Ne pas les réunir laisse les deux étiquettes
		Quand j'ouvre la fenêtre des étiquettes
		Et je renomme « Ambiance : festif » en « calme », sans confirmer
		Alors « Ambiance : festif » est sur « Valse », « Marche »
		Et la fenêtre montre encore « festif »

	Scénario: Un nom effacé rend l'ancien
		Quand j'ouvre la fenêtre des étiquettes
		Et je renomme « Ambiance : festif » en « »
		Alors la fenêtre montre encore « festif »

	Scénario: Supprimer une étiquette portée par des sonores demande confirmation, et dit combien
		Quand j'ouvre la fenêtre des étiquettes
		Et je supprime « Ambiance : festif », et confirme
		Alors la question est « Supprimer « Ambiance : festif » ? Les sonores qui la portent (2) la perdront. »
		Et « Ambiance : festif » n'existe plus
		Et « Ambiance : calme » est sur « Valse », « Berceuse »

	Scénario: Une étiquette que rien ne porte se supprime sans question
		Quand j'ouvre la fenêtre des étiquettes
		Et je supprime « Tempo : 120bpm »
		Alors « Tempo : 120bpm » n'existe plus
		Et aucune question n'est posée

	Scénario: Un type se renomme, et ses étiquettes le suivent
		Quand j'ouvre la fenêtre des étiquettes
		Et je renomme le type « Ambiance » en « Humeur »
		Alors « Humeur : festif » est sur « Valse », « Marche »

	Scénario: Deux types ne portent pas le même nom
		Quand j'ouvre la fenêtre des étiquettes
		Et je renomme le type « Ambiance » en « genre »
		Alors la fenêtre dit « Un autre type s'appelle déjà « genre ». »
		Et la fenêtre montre encore « Ambiance »

	Scénario: Un type ne se supprime qu'une fois vide
		Quand j'ouvre la fenêtre des étiquettes
		Alors le type « Tempo » ne peut pas se supprimer
		Quand je supprime « Tempo : 120bpm »
		Et je supprime le type « Tempo »
		Alors les types en mémoire sont « Ambiance », « Genre »

	Scénario: Une base injoignable se dit, sans rien montrer
		Étant donné une base injoignable
		Quand j'ouvre la fenêtre des étiquettes
		Alors la fenêtre dit « Étiquettes : connexion refusée »

	# ─── Une seule étiquette d'un type par sonore ──────────

	Scénario: Un type n'accepte plus qu'une étiquette par sonore
		Quand j'ouvre la fenêtre des étiquettes
		Et je coche « une seule par sonore » pour « Genre »
		Alors le type « Genre » n'accepte qu'une étiquette par sonore
		Et la fenêtre dit « Un sonore ne porte plus qu'une étiquette du type « Genre ». »

	Scénario: Un type dont des sonores portent plusieurs étiquettes le refuse, et dit combien
		Quand j'ouvre la fenêtre des étiquettes
		Et je coche « une seule par sonore » pour « Ambiance »
		Alors la fenêtre dit « Encore plusieurs étiquettes du type « Ambiance » sur des sonores (1) : retirez-en d'abord. »
		Et la case de « Ambiance » n'est pas cochée

	Scénario: Dans une fiche, une seconde étiquette de ce type remplace la première
		Étant donné le type « Genre » n'accepte qu'une étiquette
		Et l'étiquette « Genre : valse » en mémoire
		Quand l'encart de « Marche » s'ouvre
		Et je tape « valse » puis Entrée
		Alors il montre « Ambiance : festif », « Genre : valse »

	Scénario: Au clic droit, une étiquette de ce type remplace celle que chaque sonore portait
		Étant donné le type « Genre » n'accepte qu'une étiquette
		Quand je clique droit sur « Valse », « Marche »
		Et je choisis « Ajouter une étiquette… »
		Et je tape « tango » puis le type « Genre » dans la fenêtre
		Alors « Genre : tango » est sur « Valse », « Marche »
		Et « Genre : polka » n'est sur aucun sonore

	# ─── Un type que seul son plugin change ────────────────

	Scénario: Un type réservé à un plugin est grisé, et dit lequel
		Étant donné le type « Genre » est réservé au plugin « quotas »
		Quand j'ouvre la fenêtre des étiquettes
		Alors la ligne « Genre » est grisée, et dit « Seul le plugin « quotas » change ce type et ses étiquettes. »
		Et la ligne « polka » est grisée, et dit « Seul le plugin « quotas » change ce type et ses étiquettes. »

	Scénario: Dans une fiche, une étiquette réservée se lit, sans se retirer ni se proposer
		Étant donné le type « Genre » est réservé au plugin « quotas »
		Quand l'encart de « Marche » s'ouvre
		Alors il montre « Ambiance : festif », « Genre : polka »
		Et « Genre : polka » n'a pas de ×, et dit « Seul le plugin « quotas » change ce type et ses étiquettes. »
		Quand je tape « polka »
		Alors la saisie demande un type parmi « Ambiance », « Tempo », sans en choisir un
		Quand j'écris le type « Genre »
		Alors le bouton « Créer « polka » » est grisé, et dit « Seul le plugin « quotas » change ce type et ses étiquettes. »

	Scénario: Au clic droit, une étiquette réservée ne se retire pas
		Étant donné le type « Genre » est réservé au plugin « quotas »
		Quand je clique droit sur « Valse », « Marche »
		Alors « Retirer une étiquette » propose « Ambiance : calme (1) », « Ambiance : festif (2) »
