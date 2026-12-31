# language: fr
Fonctionnalité: Le genre écrit dans un fichier, posé en étiquette, sans base
	En tant que programmateur musical,
	je veux que l'indexation pose en étiquette le genre écrit dans le fichier,
	afin de ne pas ressaisir ce que ma discothèque sait déjà.

	https://github.com/dascritch/machincast/issues/1100 : la case de la fenêtre du plugin, dans Machin interface, et ce que
	fait Machin indexer de chaque fichier lu, sur des étiquettes en mémoire.

	Contexte:
		Étant donné les étiquettes en mémoire :
			| type     | nom    |
			| Ambiance | calme  |
		Et les sonores en mémoire :
			| sonore | étiquettes           |
			| Valse  | « Ambiance : calme » |

	# ─── L'option ──────────────────────────────────────────

	Scénario: Sans l'option, le genre du fichier est laissé
		Quand j'ouvre la fenêtre des étiquettes
		Alors la case du genre des fichiers n'est pas cochée
		Quand Machin indexer lit « Valse », de genre « Classique »
		Alors « Valse » porte « Ambiance : calme »

	Scénario: Cocher l'option crée le type « Genre », et le dit
		Quand j'ouvre la fenêtre des étiquettes
		Et je coche la case du genre des fichiers
		Alors les types en mémoire sont « Ambiance », « Genre »
		Et la case du genre des fichiers est cochée
		Et la fenêtre dit « Le genre des fichiers lus désormais devient une étiquette du type « Genre ». »

	Scénario: Décocher l'option garde les étiquettes déjà posées
		Étant donné l'option du genre des fichiers, cochée
		Et Machin indexer a lu « Valse », de genre « Classique »
		Quand j'ouvre la fenêtre des étiquettes
		Et je décoche la case du genre des fichiers
		Alors la fenêtre dit « Le genre des fichiers ne devient pas une étiquette. »
		Quand Machin indexer lit « Valse », de genre « Tango »
		Alors « Valse » porte « Ambiance : calme », « Genre : Classique »

	Scénario: Le type renommé reçoit toujours le genre des fichiers
		Étant donné l'option du genre des fichiers, cochée
		Quand j'ouvre la fenêtre des étiquettes
		Et je renomme le type « Genre » en « Style »
		Et Machin indexer lit « Valse », de genre « Classique »
		Alors « Valse » porte « Ambiance : calme », « Style : Classique »
		Et la case du genre des fichiers est cochée

	Scénario: Un type « Genre » réservé à un plugin ne reçoit rien
		Étant donné le type « Genre » est réservé au plugin « quotas »
		Quand j'ouvre la fenêtre des étiquettes
		Et je coche la case du genre des fichiers
		Alors la case du genre des fichiers n'est pas cochée
		Et la fenêtre dit « Le genre des fichiers ne devient pas une étiquette. »

	# ─── Un fichier lu ─────────────────────────────────────

	Scénario: Le genre d'un fichier est posé tel qu'il est écrit
		Étant donné l'option du genre des fichiers, cochée
		Quand Machin indexer lit « Valse », de genre « Rock/Pop »
		Alors « Valse » porte « Ambiance : calme », « Genre : Rock/Pop »

	Scénario: Une étiquette qui existe sert, sans ses majuscules
		Étant donné l'option du genre des fichiers, cochée
		Et l'étiquette « Genre : classique » en mémoire
		Quand Machin indexer lit « Valse », de genre « CLASSIQUE »
		Alors « Valse » porte « Ambiance : calme », « Genre : classique »

	Scénario: Une étiquette retirée à la main ne revient pas à la lecture suivante
		Étant donné l'option du genre des fichiers, cochée
		Et Machin indexer a lu « Valse », de genre « Classique »
		Quand l'étiquette « Genre : Classique » est retirée de « Valse »
		Et Machin indexer lit « Valse », de genre « classique »
		Alors « Valse » porte « Ambiance : calme »

	Scénario: Un autre genre dans le fichier remplace l'étiquette du précédent, et laisse les autres
		Étant donné l'option du genre des fichiers, cochée
		Et Machin indexer a lu « Valse », de genre « Classique »
		Et « Valse » reçoit « Genre : danse »
		Quand Machin indexer lit « Valse », de genre « Tango »
		Alors « Valse » porte « Ambiance : calme », « Genre : danse », « Genre : Tango »

	Scénario: Le genre choisi à la main reste, si un sonore n'en porte qu'un
		Étant donné l'option du genre des fichiers, cochée
		Et le type « Genre » n'accepte qu'une étiquette
		Et « Valse » reçoit « Genre : danse »
		Quand Machin indexer lit « Valse », de genre « Tango »
		Alors « Valse » porte « Ambiance : calme », « Genre : danse »

	Scénario: Un fichier sans genre ne change rien
		Étant donné l'option du genre des fichiers, cochée
		Et Machin indexer a lu « Valse », de genre « Classique »
		Quand Machin indexer lit « Valse », sans genre
		Alors « Valse » porte « Ambiance : calme », « Genre : Classique »

	Scénario: Un genre trop long est coupé
		Étant donné l'option du genre des fichiers, cochée
		Quand Machin indexer lit « Valse », d'un genre de 300 lettres
		Alors « Valse » porte une étiquette de 255 lettres

	Scénario: Une base injoignable se dit au journal, sans arrêter l'indexation
		Étant donné une base injoignable
		Quand Machin indexer lit « Valse », de genre « Classique »
		Alors le journal dit « Étiquettes : connexion refusée »
