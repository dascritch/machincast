# language: fr
Fonctionnalité: Machin prepare, la prise en main d'une installation neuve
	En tant qu'installateur de l'application,
	je veux une prise en main dédiée à mon cas d'usage,
	afin de ne pas m'encombrer de certains concepts.

	https://github.com/dascritch/machincast/issues/372. Machin prepare est une application graphique indépendante, qui
	pose les premiers réglages dans machincast.toml : la langue des services, le nom de la radio, et les plugins que le
	scénario d'usage présélectionne. Les scénarios se décrivent dans un fichier Python, que l'assistant lit.
	Cette première étape n'a ni banque, ni événement, ni sortie son, ni reprise d'une sauvegarde.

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

	Scénario: Sauter l'installation n'écrit rien
		Étant donné un fichier machincast.toml dont les plugins activés sont « calendar »
		Quand l'installateur choisit la langue « fr », nomme la radio « Radio Thune » et prend le scénario « Skip the installation »
		Et Machin prepare s'achève
		Alors le fichier machincast.toml est resté tel quel

	Scénario: Sans affichage graphique, Machin prepare s'arrête avec le code 1
		Quand Machin prepare se lance sans affichage graphique
		Alors son code de sortie est 1
