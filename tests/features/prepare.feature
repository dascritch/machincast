# language: fr
Fonctionnalité: Machin prepare, la prise en main d'une installation neuve
	En tant qu'installateur de l'application,
	je veux une prise en main dédiée à mon cas d'usage,
	afin de ne pas m'encombrer de certains concepts.

	https://github.com/dascritch/machincast/issues/372. Machin prepare est une application graphique indépendante, qui
	pose les premiers réglages dans machincast.toml : la langue des services, le nom de la radio, et les plugins que le
	scénario d'usage présélectionne. Les scénarios se décrivent dans un fichier Python, que l'assistant lit.
	Les scénarios qui ont des banques créent des éléments dans la base de production : leurs banques aléatoires, chacune
	sur un répertoire que l'installateur choisit, et le fil musical qui les enchaîne. Il n'y a pas encore de sortie son, ni de reprise d'une
	sauvegarde.

	Scénario: Le fichier de description propose six scénarios, le premier saute l'installation
		Alors Machin prepare propose les scénarios « Skip the installation », « Minimal configuration », « Radio with a music thread », « Webradio », « Sound system for a venue », « Radio syndication or transmitter modulation »
		Et chaque scénario a une description et des plugins qui existent
		Et le scénario « Webradio » présélectionne « streaming »

	Scénario: L'assistant rend la langue, le nom de la radio et le scénario choisis
		Quand l'installateur choisit la langue « fr », nomme la radio « Radio Thune » et prend le scénario « Webradio »
		Alors l'assistant rend la langue « fr », le nom « Radio Thune » et le scénario « webradio »

	Scénario: Sans nom de radio, l'assistant n'avance pas
		Quand l'installateur choisit la langue « fr », nomme la radio «  » et prend le scénario « Webradio »
		Alors la page du nom de la radio n'est pas complète

	Scénario: Les choix s'écrivent dans machincast.toml, sans retirer les plugins déjà activés
		Étant donné un fichier machincast.toml dont les plugins activés sont « calendar », « feed »
		Quand l'installateur choisit la langue « fr », nomme la radio « Radio Thune » et prend le scénario « Radio syndication or transmitter modulation »
		Et ses choix sont écrits
		Alors le fichier machincast.toml a la langue « fr » et le nom de radio « Radio Thune »
		Et le fichier machincast.toml active « calendar », « feed », « loudness_normalization », « public_title »

	Scénario: Un nom de radio déjà dans la configuration permet d'avancer sans le retaper
		Quand l'assistant s'ouvre avec le nom de radio « Radio Thune »
		Alors la page du nom de la radio est complète

	Scénario: Les scénarios qui ont des banques demandent leurs répertoires
		Quand l'installateur choisit la langue « fr », nomme la radio « Radio Thune » et prend le scénario « Minimal configuration »
		Alors l'assistant passe de la page du scénario à celle des répertoires, avec 1 ligne
		Quand l'installateur prend le scénario « Sound system for a venue »
		Alors l'assistant passe de la page du scénario à celle des répertoires, avec 3 lignes
		Quand l'installateur prend le scénario « Webradio »
		Alors l'assistant n'a pas de page après celle du scénario

	Scénario: Les répertoires des banques doivent tous exister
		Quand l'installateur choisit la langue « fr », nomme la radio « Radio Thune » et prend le scénario « Sound system for a venue »
		Et il saisit le répertoire « /nulle/part/ici » pour chaque banque
		Alors la page des répertoires n'est pas complète
		Quand il saisit un répertoire qui existe pour chaque banque
		Alors la page des répertoires est complète

	Scénario: Un répertoire dans un répertoire personnel est signalé, avec où le mettre
		Étant donné un répertoire personnel et un répertoire d'accueil des sonores
		Quand l'installateur choisit la langue « fr », nomme la radio « Radio Thune » et prend le scénario « Sound system for a venue »
		Et il saisit un répertoire qui existe pour chaque banque
		Alors la page des répertoires ne signale rien
		Quand il saisit un répertoire du répertoire personnel pour la banque « Musical mood »
		Alors la page des répertoires signale « Musical mood » seule, et propose de déplacer son répertoire dans le répertoire d'accueil des sonores
		Et la page des répertoires est complète

	Scénario: La configuration minimale crée une banque sur son répertoire et le fil musical qui la joue
		Étant donné une base vide et un fichier machincast.toml
		Quand l'installateur choisit la langue « fr », nomme la radio « Radio Thune » et prend le scénario « Minimal configuration »
		Et il saisit un répertoire qui existe pour chaque banque
		Et Machin prepare applique ses choix
		Alors le code de sortie de Machin prepare est 0
		Et la base a le fil musical « Background programming » qui enchaîne les banques « Music »
		Et le fichier machincast.toml a la langue « fr » et le nom de radio « Radio Thune »

	Scénario: La sonorisation d'un espace crée trois banques et le fil « Ambiance » qui les enchaîne
		Étant donné une base vide et un fichier machincast.toml
		Quand l'installateur choisit la langue « fr », nomme la radio « Radio Thune » et prend le scénario « Sound system for a venue »
		Et il saisit un répertoire qui existe pour chaque banque
		Et Machin prepare applique ses choix
		Alors le code de sortie de Machin prepare est 0
		Et la base a le fil musical « Ambiance » qui enchaîne les banques « Announcements », « Musical mood », « Musical mood », « Music to try », « Musical mood », « Musical mood »
		Et la banque « Announcements » est sans répétition et les deux autres peuvent se répéter
		Et le fichier machincast.toml active « loudness_normalization »

	Scénario: Une base injoignable ne laisse rien d'écrit
		Étant donné un fichier machincast.toml dont les plugins activés sont « calendar »
		Quand l'installateur choisit la langue « fr », nomme la radio « Radio Thune » et prend le scénario « Minimal configuration »
		Et il saisit un répertoire qui existe pour chaque banque
		Et la base est injoignable
		Et Machin prepare applique ses choix
		Alors le code de sortie de Machin prepare est 1
		Et le fichier machincast.toml est resté tel quel

	Scénario: Sauter l'installation n'écrit rien
		Étant donné un fichier machincast.toml dont les plugins activés sont « calendar »
		Quand l'installateur choisit la langue « fr », nomme la radio « Radio Thune » et prend le scénario « Skip the installation »
		Et Machin prepare s'achève
		Alors le fichier machincast.toml est resté tel quel

	Scénario: Sans affichage graphique, Machin prepare s'arrête avec le code 1
		Quand Machin prepare se lance sans affichage graphique
		Alors son code de sortie est 1
