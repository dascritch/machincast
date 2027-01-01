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

	Scénario: Le bouton qui abandonne l'assistant dit ce qu'il annule
		https://github.com/dascritch/machincast/issues/983
		Quand l'assistant s'ouvre avec le nom de radio « Radio Gaufre »
		Alors le bouton qui l'abandonne dit « Annuler la préparation »

	Scénario: Sans nom de radio, l'assistant n'avance pas
		Quand l'installateur choisit la langue « fr », nomme la radio «  » et prend le scénario « Webradio »
		Alors la page du nom de la radio n'est pas complète

	Scénario: Les choix s'écrivent dans machincast.toml, sans retirer les plugins déjà activés
		Étant donné un fichier machincast.toml dont les plugins activés sont « calendar », « feed »
		Quand l'installateur choisit la langue « fr », nomme la radio « Radio Thune » et prend le scénario « Radio syndication or transmitter modulation »
		Et ses choix sont écrits
		Alors le fichier machincast.toml a la langue « fr » et le nom de radio « Radio Thune »
		Et le fichier machincast.toml active « calendar », « feed », « loudness_normalization », « public_title », « timely_station_id »

	Scénario: Un nom de radio déjà dans la configuration permet d'avancer sans le retaper
		Quand l'assistant s'ouvre avec le nom de radio « Radio Thune »
		Alors la page du nom de la radio est complète

	Scénario: Les scénarios qui ont des banques demandent leurs répertoires, ceux qui ont des questions les posent avant
		Quand l'installateur choisit la langue « fr », nomme la radio « Radio Thune » et prend le scénario « Minimal configuration »
		Alors l'assistant passe de la page du scénario à celle des répertoires, avec 1 ligne
		Quand l'installateur prend le scénario « Sound system for a venue »
		Alors l'assistant passe de la page du scénario à celle des répertoires, avec 3 lignes
		Quand l'installateur prend le scénario « Radio with a music thread »
		Alors l'assistant passe de la page du scénario à celle des options « night », « station_id », « push_email », « push_signal », « push_slack »
		Quand l'installateur prend le scénario « Skip the installation »
		Alors l'assistant n'a pas de page après celle du scénario

	Scénario: Le station ID régulier est coché par défaut, le fil de nuit non
		Quand l'installateur choisit la langue « fr », nomme la radio « Radio Thune » et prend le scénario « Radio with a music thread »
		Et l'assistant arrive à la page des options
		Alors l'option « station_id » est cochée et l'option « night » ne l'est pas

	# https://github.com/dascritch/machincast/issues/395 : en tant que technicien radio, je veux être prévenu des incidents de
	# diffusion dès l'installation.

	Scénario: Être prévenu d'un incident se propose, décoché, avec où donner les adresses
		Quand l'installateur choisit la langue « fr », nomme la radio « Radio Thune » et prend le scénario « Radio syndication or transmitter modulation »
		Et l'assistant arrive à la page des options
		Alors aucune option n'est cochée
		Et la page des options dit « The addresses are given when Machin interface is first launched, in the “Alerts” tab of Push. »

	Scénario: Les canaux cochés activent Push et leurs plugins, qui demandera les adresses au lancement de l'interface
		Étant donné une base vide et un fichier machincast.toml
		Quand l'installateur choisit la langue « fr », nomme la radio « Radio Thune » et prend le scénario « Radio with a music thread »
		Et il coche les options « push_email », « push_slack »
		Et il saisit un répertoire qui existe pour chaque banque
		Et Machin prepare applique ses choix
		Alors le fichier machincast.toml a parmi ses plugins « push », « push_email », « push_slack »
		Et le fichier machincast.toml demande les alertes à Push

	Scénario: Sans canal coché, Push n'est pas activé
		Étant donné une base vide et un fichier machincast.toml
		Quand l'installateur choisit la langue « fr », nomme la radio « Radio Thune » et prend le scénario « Radio with a music thread »
		Et il saisit un répertoire qui existe pour chaque banque
		Et Machin prepare applique ses choix
		Alors le fichier machincast.toml ne parle pas de Push

	Scénario: La banque du fil de nuit s'ajoute aux répertoires demandés quand on le choisit
		Quand l'installateur choisit la langue « fr », nomme la radio « Radio Thune » et prend le scénario « Radio with a music thread »
		Alors l'assistant demande 2 répertoires, les banques « Station identifier » et « Music heavy rotation »
		Quand il coche l'option « night »
		Alors l'assistant demande 3 répertoires, les banques « Station identifier », « Music heavy rotation » et « Music night rotation »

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

	Scénario: Le plan de la configuration minimale se décrit sans base de données
		Quand l'installateur choisit la langue « fr », nomme la radio « Radio Thune » et prend le scénario « Minimal configuration »
		Et il saisit un répertoire qui existe pour chaque banque
		Et Machin prepare écrit ses choix sur un dépôt en mémoire
		Alors le dépôt en mémoire reçoit une banque « Music » sur son répertoire et le fil musical « Background programming » qui la joue

	Scénario: La radio avec un fil musical crée ses banques réglées et la rotation type
		Étant donné une base vide et un fichier machincast.toml
		Quand l'installateur choisit la langue « fr », nomme la radio « Radio Thune » et prend le scénario « Radio with a music thread »
		Et il décoche l'option « station_id »
		Et il saisit un répertoire qui existe pour chaque banque
		Et Machin prepare applique ses choix
		Alors le code de sortie de Machin prepare est 0
		Et la base a le fil musical « Background programming » qui enchaîne les banques « Station identifier », « Music heavy rotation », « Music normal rotation », « Music heavy rotation », « Music rare rotation »
		Et la banque « Station identifier » est sans répétition, de 2 à 60 secondes, à -5 LUFS, silences retirés
		Et la banque « Music heavy rotation » est répétable, de 60 à 900 secondes, à -5 LUFS, silences retirés
		Et la banque « Music normal rotation » n'a pas de répertoire
		Et la banque « Music heavy rotation » a un répertoire
		Et le fichier machincast.toml active « calendar », « loudness_normalization », « public_title », « spectrum_wave », « simulation »
		Et le fil musical n'a pas le station ID régulier

	Scénario: Le station ID régulier active son plugin, sa banque et son fil musical
		Étant donné une base vide et un fichier machincast.toml
		Quand l'installateur choisit la langue « fr », nomme la radio « Radio Thune » et prend le scénario « Radio with a music thread »
		Et il coche l'option « station_id »
		Et il saisit un répertoire qui existe pour chaque banque
		Et Machin prepare applique ses choix
		Alors le fichier machincast.toml active « calendar », « loudness_normalization », « public_title », « spectrum_wave », « timely_station_id », « simulation »
		Et le fichier machincast.toml règle le station ID régulier sur la banque « Station identifier »
		Et le fil musical a le station ID régulier

	Scénario: Le fil de nuit joue sa banque tous les soirs de 22 h 30 à 6 h 30
		Étant donné une base vide et un fichier machincast.toml
		Quand l'installateur choisit la langue « fr », nomme la radio « Radio Thune » et prend le scénario « Radio with a music thread »
		Et il coche l'option « night »
		Et il saisit un répertoire qui existe pour chaque banque
		Et Machin prepare applique ses choix
		Alors la base a le fil de nuit « Night thread », tous les jours de 22 h 30 à 6 h 30, qui joue la banque « Music night rotation »

	Scénario: La webradio propose les mêmes banques et les mêmes questions que la radio
		Quand l'installateur choisit la langue « fr », nomme la radio « Radio Thune » et prend le scénario « Webradio »
		Alors l'assistant passe de la page du scénario à celle des options « night », « station_id », « push_email », « push_signal », « push_slack »
		Et l'assistant demande 2 répertoires, les banques « Station identifier » et « Music heavy rotation »

	Scénario: La syndication demande les adresses des feeds, puis les répertoires de sa musique de secours et de ses identifiants
		Quand l'installateur choisit la langue « fr », nomme la radio « Radio Thune » et prend le scénario « Radio syndication or transmitter modulation »
		Alors l'assistant passe de la page du scénario à celle des options « push_email », « push_signal », « push_slack »
		Et l'assistant passe de la page des options à celle des feeds, avec 2 lignes
		Et l'assistant demande 2 répertoires, les banques « Music » et « Station identifier »

	Scénario: Chaque adresse de feed doit avoir son protocole
		Quand l'installateur choisit la langue « fr », nomme la radio « Radio Thune » et prend le scénario « Radio syndication or transmitter modulation »
		Et il saisit les adresses « radio.example.org/flux » et « http://secours.example.org/flux » pour les feeds
		Alors la page des feeds n'est pas complète
		Quand il saisit les adresses « http://radio.example.org/flux » et « http://secours.example.org/flux » pour les feeds
		Alors la page des feeds est complète

	Scénario: La syndication crée la chaîne d'événements de ses flux et de ses secours
		Étant donné une base vide et un fichier machincast.toml
		Quand l'installateur choisit la langue « fr », nomme la radio « Radio Thune » et prend le scénario « Radio syndication or transmitter modulation »
		Et il saisit les adresses « http://radio.example.org/flux » et « http://secours.example.org/flux » pour les feeds
		Et il saisit un répertoire qui existe pour chaque banque
		Et Machin prepare applique ses choix
		Alors le code de sortie de Machin prepare est 0
		Et la base a l'événement « Antenna feed » de priorité « background_programming », dont le seul élément est le stream de l'adresse « http://radio.example.org/flux »
		Et la base a l'événement « Fallback feed when the first feed is lost » de priorité « fallback », dont le seul élément est le stream de l'adresse « http://secours.example.org/flux »
		Et l'événement « Antenna feed » a pour secours de stream l'événement « Fallback feed when the first feed is lost »
		Et l'événement « Fallback feed when the first feed is lost » a pour secours de stream l'événement « Fallback music when the second feed is lost »
		Et l'événement « Fallback music when the second feed is lost » de priorité « fallback » a pour seul élément la banque « Music » et le station ID régulier
		Et la banque « Music » est répétable, de 60 à 900 secondes, à -23 LUFS, silences retirés
		Et la banque « Station identifier » est sans répétition, de 2 à 60 secondes, à -23 LUFS, silences retirés
		Et le fichier machincast.toml active « feed », « loudness_normalization », « public_title », « timely_station_id »
		Et le fichier machincast.toml règle le station ID régulier sur la banque « Station identifier »

	Scénario: Les plugins que le scénario ne présélectionne pas sont proposés, sauf ceux déjà activés
		Étant donné les plugins « calendar », « cartwall », « metadata », dont « metadata » est déjà activé
		Quand l'installateur choisit la langue « fr », nomme la radio « Radio Thune » et prend le scénario « Sound system for a venue »
		Alors l'assistant propose les plugins « calendar », « cartwall »
		Quand il active le plugin « cartwall »
		Alors l'assistant rend les plugins en plus « cartwall »
		Quand l'installateur prend le scénario « Radio with a music thread »
		Alors l'assistant propose les plugins « cartwall »

	Scénario: Depuis l'écran « Autres plugins », l'assistant avance aux sorties son sans revenir sur lui-même
		https://github.com/dascritch/machincast/issues/372 : QWizard répondait « Page 6 already met » et restait bloqué.
		Étant donné les plugins « calendar », « cartwall », « metadata », dont « metadata » est déjà activé
		Quand l'installateur choisit la langue « fr », nomme la radio « Radio Thune » et prend le scénario « Sound system for a venue »
		Alors depuis l'écran des autres plugins, l'assistant avance à la page des sorties son

	Scénario: Cocher un plugin dans l'écran « Autres plugins » coche ceux qu'il demande, et décocher l'un décoche ceux qui le demandent
		https://github.com/dascritch/machincast/issues/372 : comme l'onglet « Plugins » des paramètres du service (https://github.com/dascritch/machincast/issues/374).
		Étant donné les plugins « api » et « web_space », le second demandant le premier
		Quand l'installateur choisit la langue « fr », nomme la radio « Radio Thune » et prend le scénario « Sound system for a venue »
		Et il active le plugin « web_space »
		Alors les plugins en plus rendus sont « api », « web_space »
		Quand il désactive le plugin « api »
		Alors aucun plugin en plus n'est rendu

	Scénario: L'écran « Autres plugins » montre chaque plugin comme l'onglet « Plugins » des paramètres du service
		https://github.com/dascritch/machincast/issues/372 : le nom et la version, la case, et la description une fois le plugin déplié.
		Étant donné le plugin « calendar » en version « 1.2 », décrit « Agenda de la radio »
		Quand l'installateur choisit la langue « fr », nomme la radio « Radio Thune » et prend le scénario « Sound system for a venue »
		Alors l'écran des autres plugins montre « Calendar 1.2 » avec sa case
		Et la description « Agenda de la radio » s'y lit une fois le plugin déplié

	Scénario: L'écran « Autres plugins » montre l'illustration et le lien vers la documentation de chaque plugin
		https://github.com/dascritch/machincast/issues/940 : comme l'onglet « Plugins » des paramètres du service.
		Étant donné les plugins livrés avec MachinCast
		Quand l'installateur choisit la langue « fr », nomme la radio « Radio Thune » et prend le scénario « Sound system for a venue »
		Alors chaque plugin proposé a son illustration et le lien vers sa documentation

	Scénario: Le bouton « Tester » de l'écran « Sorties son » joue le son de test sans que l'assistant l'interrompe
		https://github.com/dascritch/machincast/issues/372 : l'assistant masque puis réaffiche sa page à chaque changement, ce qui coupait le son aussitôt lancé.
		Étant donné les périphériques audio du poste :
			| identifiant | nom            |
			| hw:0,0      | Carte intégrée |
			| hw:1,0      | Carte USB      |
		Quand l'installateur choisit la langue « fr », nomme la radio « Radio Thune » et prend le scénario « Sound system for a venue »
		Et il choisit la carte « hw:1,0 » pour l'antenne et « hw:0,0 » pour la pré-écoute
		Et il clique sur « Tester » de la pré-écoute dans l'assistant affiché
		Alors l'écran des sorties son dit « Son de test sur « Carte intégrée »… » et attend la fin du son

	Scénario: Les sorties son choisies s'écrivent dans machincast.toml
		Étant donné les périphériques audio du poste :
			| identifiant | nom            |
			| hw:0,0      | Carte intégrée |
			| hw:1,0      | Carte USB      |
		Et un fichier machincast.toml dont les plugins activés sont « calendar »
		Quand l'installateur choisit la langue « fr », nomme la radio « Radio Thune » et prend le scénario « Sound system for a venue »
		Et il choisit la carte « hw:0,0 » pour l'antenne et « hw:1,0 » pour la pré-écoute
		Et ses choix sont écrits
		Alors le fichier machincast.toml a la sortie « alsa », l'antenne « hw:0,0 » et la pré-écoute « hw:1,0 »

	Scénario: Une même carte pour l'antenne et la pré-écoute n'est pas acceptée
		Étant donné les périphériques audio du poste :
			| identifiant | nom            |
			| hw:0,0      | Carte intégrée |
			| hw:1,0      | Carte USB      |
		Quand l'installateur choisit la langue « fr », nomme la radio « Radio Thune » et prend le scénario « Sound system for a venue »
		Et il choisit la carte « hw:0,0 » pour l'antenne et « hw:0,0 » pour la pré-écoute
		Alors la page des sorties son n'est pas complète

	Scénario: La webradio permet la carte virtuelle par le plugin de streaming
		Étant donné les plugins « streaming », « calendar », dont « calendar » est déjà activé, « streaming » faisant une sortie virtuelle
		Quand l'installateur choisit la langue « fr », nomme la radio « Radio Thune » et prend le scénario « Webradio »
		Et l'assistant arrive à la page des sorties son
		Alors la sortie virtuelle est permise par le plugin « streaming »
		Quand l'installateur prend le scénario « Sound system for a venue »
		Et l'assistant arrive à la page des sorties son
		Alors la sortie virtuelle n'est permise par aucun plugin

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

	Scénario: Sur une installation neuve, l'assistant propose de reprendre une installation après la langue
		Étant donné une reprise d'activité proposée
		Quand l'installateur est à la page de la langue
		Alors la page suivante est celle de la reprise

	Scénario: Sans reprise proposée, la page suivant la langue est celle du nom de la radio
		Quand l'installateur est à la page de la langue
		Alors la page suivante est celle du nom de la radio

	Scénario: Sans fichier saisi, la reprise est sautée et l'installation se fait à neuf
		Étant donné une reprise d'activité proposée
		Quand l'installateur est à la page de la reprise et ne saisit aucun fichier
		Alors la page de la reprise est complète
		Et la page suivante est celle du nom de la radio

	Scénario: Les fichiers de la reprise doivent exister
		Étant donné une reprise d'activité proposée
		Quand l'installateur saisit les fichiers de reprise « /absent/machincast.toml » et « /absent/base.sql »
		Alors la page de la reprise n'est pas complète

	Scénario: Une reprise refusée affiche l'erreur et garde l'installateur sur la page
		Étant donné une reprise d'activité qui échoue avec « the database is not empty »
		Quand l'installateur saisit des fichiers de reprise qui existent et quitte la page
		Alors la page de la reprise reste affichée avec l'erreur « the database is not empty »

	Scénario: Une reprise réussie avec des répertoires manquants mène à la page qui les liste
		Étant donné une reprise d'activité qui réussit pour la radio « Radio Thune » avec un répertoire manquant
		Quand l'installateur saisit des fichiers de reprise qui existent et quitte la page
		Alors la page suivante est celle des répertoires manquants
		Et la page des répertoires manquants liste la banque « Music » avec 12 sonores

	Scénario: Une reprise réussie sans répertoire manquant va aux plugins ou aux sorties son
		Étant donné une reprise d'activité qui réussit pour la radio « Radio Thune » sans répertoire manquant
		Quand l'installateur saisit des fichiers de reprise qui existent et quitte la page
		Alors la page suivante est celle des sorties son

	Scénario: Après une reprise, les choix ne changent que la langue, les plugins en plus et les sorties son
		Étant donné une reprise d'activité qui réussit pour la radio « Radio Thune » sans répertoire manquant
		Quand l'installateur saisit des fichiers de reprise qui existent et quitte la page
		Alors l'assistant rend la langue « fr », le nom « Radio Thune » et le scénario « recovered »

	Scénario: Les répertoires des banques d'une base reprise dont des sonores manquent se retrouvent
		Étant donné une base vide avec la banque « Musique » sur un répertoire absent et deux sonores actifs
		Alors la reprise voit la banque « Musique » avec 2 sonores manquants

	Scénario: Une base sans banque, événement ni sonore est une installation neuve
		Étant donné une base vide
		Alors la base est une installation neuve
		Quand une banque est créée
		Alors la base n'est plus une installation neuve

	Scénario: Remettre la base à neuf recrée son schéma sans donnée
		Étant donné une base vide avec la banque « Musique » sur un répertoire absent et deux sonores actifs
		Quand la base est remise à neuf
		Alors la base est une installation neuve

	Scénario: --if-new ne montre rien et réussit quand l'installation est déjà préparée
		Étant donné une base vide avec la banque « Musique » sur un répertoire absent et deux sonores actifs
		Quand Machin prepare se lance avec --if-new sur une installation déjà préparée
		Alors son code de sortie est 0

	Scénario: --test déroule l'assistant sans rien écrire, ni en base ni dans machincast.toml
		Étant donné une base vide et un fichier machincast.toml
		Et une base vide
		Quand l'installateur choisit la langue « fr », nomme la radio « Radio Thune » et prend le scénario « Minimal configuration »
		Et il saisit un répertoire qui existe pour chaque banque
		Et Machin prepare s'achève en mode test
		Alors le code de sortie de Machin prepare est 0
		Et le fichier machincast.toml est resté tel quel
		Et la base est une installation neuve

	Scénario: --test refuse --reset, qui change la base
		Étant donné une base vide et un fichier machincast.toml
		Quand Machin prepare se lance avec --test et --reset
		Alors son code de sortie est 1
		Et le fichier machincast.toml est resté tel quel

	Scénario: La reprise à blanc du mode test lit le fichier sans rien écrire
		Étant donné une base vide et un fichier machincast.toml
		Quand la reprise à blanc lit un fichier machincast.toml
		Alors la reprise à blanc rend ses réglages sans répertoire manquant
		Et le fichier machincast.toml est resté tel quel

	Scénario: --reset refuse sans le mot de passe quand le service est installé
		Étant donné un service installé pour la production
		Quand Machin prepare se lance avec --reset sans le mot de passe
		Alors son code de sortie est 1
		Et le fichier machincast.toml est resté tel quel

	Scénario: --reset remet machincast.toml à neuf en gardant la base de données du poste
		Étant donné une base vide et un fichier machincast.toml
		Et un service absent
		Quand Machin prepare se lance avec --reset
		Alors son code de sortie est 0
		Et le fichier machincast.toml n'a plus que sa section database

