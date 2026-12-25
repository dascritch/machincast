# language: fr
Fonctionnalité: Socle de test
	En tant que développeur de MachinCast,
	je veux que les tests disposent d'une base de test purgée, d'une horloge et d'un hasard contrôlables,
	afin que chaque test soit reproductible et indépendant des autres.

	# ─── Configuration et base de test ─────────────────────

	Scénario: Les tests utilisent la configuration de test du dépôt
		Alors la configuration de test désigne la base "machincast_test"
		Et la sortie audio des tests est "dummy"

	Scénario: La configuration de test ne nomme pas la base de production du modèle
		Alors la base de production de la configuration de test n'est pas celle du modèle de configuration

	Scénario: La connexion de test refuse la base de production
		Étant donné une configuration de test dont la base de test porte le nom de la base de production
		Quand je charge cette configuration
		Alors le chargement échoue avec un message qui mentionne "database.test"

	Scénario: La base de test est purgée entre deux scénarios
		Étant donné une base de test vide
		Quand j'enregistre deux banques
		Et la base de test est purgée
		Alors la base ne contient plus aucune banque
		Et la prochaine banque enregistrée reçoit l'identifiant 1

	# ─── Horloge ───────────────────────────────────────────

	Scénario: Une horloge fixe donne l'heure choisie et avance sur demande
		Étant donné une horloge fixée au "2026-10-19 17:59:30+02:00"
		Quand l'horloge avance de 45 secondes
		Alors l'horloge indique "2026-10-19 18:00:15+02:00"

	Scénario: Une horloge fixe refuse une heure sans fuseau
		Alors une horloge fixée au "2026-10-19 18:00:00" est refusée

	Scénario: L'horloge système donne l'heure locale avec son fuseau
		Alors l'horloge système donne une heure avec fuseau, proche de l'heure réelle

	# ─── Hasard ────────────────────────────────────────────

	Scénario: Une même graine donne les mêmes tirages
		Étant donné deux générateurs de hasard créés avec la graine 42
		Alors ils tirent les mêmes 20 sonores parmi 100

	Scénario: Deux graines différentes donnent des tirages différents
		Étant donné un générateur créé avec la graine 1 et un autre avec la graine 2
		Alors leurs 20 tirages parmi 100 diffèrent

	# ─── Sortie audio ──────────────────────────────────────

	Plan du scénario: Chaque sortie audio de la configuration correspond à un élément GStreamer
		Quand je crée la sortie audio "<sortie>" sur le périphérique "<peripherique>"
		Alors l'élément GStreamer est un "<element>"
		Et son périphérique est "<peripherique>"

		Exemples:
			| sortie     | element      | peripherique  |
			| alsa       | alsasink     | hw:1,0        |
			| pulseaudio | pulsesink    | antenne       |
			| pipewire   | pipewiresink | antenne       |

	Scénario: La sortie factice ne joue aucun son
		Quand je crée la sortie audio "dummy" sans périphérique
		Alors l'élément GStreamer est un "fakesink"

	Scénario: Un son de test traverse la sortie factice jusqu'au bout
		Quand je joue un son de test d'une demi-seconde sur la sortie factice
		Alors la lecture se termine sans erreur

	Scénario: Un greffon GStreamer manquant est signalé avec le paquet à installer
		Quand je crée une sortie dont le greffon GStreamer « elementinexistant » n'est pas installé
		Alors la création échoue en nommant le paquet à installer

	Scénario: Les messages d'un exécutable vont sur la sortie qui convient, précédés de leur horodatage
		https://github.com/dascritch/machincast/issues/253 : « [horodatage] » est l'heure du message, en ISO 8601, à la
		seconde, avec le décalage horaire du poste, par exemple « 2026-10-23T07:55:19+02:00 ».

		Étant donné les messages configurés pour l'exécutable "Machin_essai"
		Quand le code émet une information « 3 sonores vérifiés » et une anomalie « fichier endommagé »
		Alors la sortie standard contient seulement « [horodatage] 3 sonores vérifiés »
		Et la sortie d'erreur contient seulement « [horodatage] fichier endommagé »

	Plan du scénario: Un message de débogage ne s'écrit qu'en verbosité DEBUG
		https://github.com/dascritch/machincast/issues/1000 : la variable d'environnement MACHINCAST_LOG_LEVEL la demande ;
		les programmes que lance un exécutable en héritent.
		Étant donné le répertoire des logs créé
		Et la verbosité demandée par l'environnement : <verbosité>
		Et les messages configurés pour l'exécutable "Machin_essai"
		Quand le code émet un message de débogage « horloge chargée » et une information « 3 sonores vérifiés »
		Alors la sortie standard contient, ligne par ligne, <sortie>
		Et le fichier « Machin_essai.log » du répertoire des logs contient <fichier>

		Exemples:
			| verbosité | sortie                                                              | fichier                                                                         |
			| aucune    | « [horodatage] 3 sonores vérifiés »                                 | « [horodatage] INFO 3 sonores vérifiés »                                        |
			| « INFO »  | « [horodatage] 3 sonores vérifiés »                                 | « [horodatage] INFO 3 sonores vérifiés »                                        |
			| « DEBUG » | « [horodatage] horloge chargée », « [horodatage] 3 sonores vérifiés » | « [horodatage] DEBUG horloge chargée », « [horodatage] INFO 3 sonores vérifiés » |
			| « debug » | « [horodatage] horloge chargée », « [horodatage] 3 sonores vérifiés » | « [horodatage] DEBUG horloge chargée », « [horodatage] INFO 3 sonores vérifiés » |

	Scénario: Les messages d'un exécutable vont aussi dans son fichier de /var/log/machincast, précédés de leur niveau
		https://github.com/dascritch/machincast/issues/381 : quand le répertoire des logs existe, qu'install.sh crée au
		groupe machincast ; le fichier se lit et s'écrit par ce groupe.

		Étant donné le répertoire des logs créé
		Et les messages configurés pour l'exécutable "Machin_essai"
		Quand le code émet une information « 3 sonores vérifiés » et une anomalie « fichier endommagé »
		Alors le fichier « Machin_essai.log » du répertoire des logs contient « [horodatage] INFO 3 sonores vérifiés », « [horodatage] WARNING fichier endommagé »
		Et le fichier « Machin_essai.log » du répertoire des logs se lit et s'écrit par le groupe, pas par les autres

	Scénario: Une erreur imprévue journalisée garde son traceback, sur la sortie d'erreur et dans le fichier de log
		https://github.com/dascritch/machincast/issues/574 : les formateurs ne gardaient que le message, et
		« intranet: request /login failed » ne disait pas pourquoi.
		Étant donné le répertoire des logs créé
		Et les messages configurés pour l'exécutable "Machin_essai"
		Quand le code journalise l'erreur « requête échouée » d'une division par zéro
		Alors la sortie d'erreur commence par « [horodatage] requête échouée », puis donne le traceback de la division par zéro
		Et le fichier « Machin_essai.log » du répertoire des logs commence par « [horodatage] ERROR requête échouée », puis donne le traceback de la division par zéro

	Scénario: Dans un répertoire des logs qu'il ne peut pas écrire, un exécutable écrit son fichier préparé pour lui
		https://github.com/dascritch/machincast/issues/578 : le serveur intranet, sous son propre compte, ne peut ni
		lister ni écrire /var/log/machincast ; install.sh --service y prépare Machin_webserver.log, qu'il peut écrire.
		Étant donné le répertoire des logs créé, que l'exécutable ne peut pas écrire, avec « Machin_essai.log », qu'il peut écrire
		Et les messages configurés pour l'exécutable "Machin_essai"
		Quand le code émet une information « 3 sonores vérifiés » et une anomalie « fichier endommagé »
		Alors le fichier « Machin_essai.log » du répertoire des logs contient « [horodatage] INFO 3 sonores vérifiés », « [horodatage] WARNING fichier endommagé »

	Scénario: Dans un répertoire des logs qu'il ne peut pas écrire, sans fichier préparé, un exécutable n'écrit que sur ses sorties
		Étant donné le répertoire des logs créé, que l'exécutable ne peut pas écrire
		Et les messages configurés pour l'exécutable "Machin_essai"
		Quand le code émet une information « 3 sonores vérifiés » et une anomalie « fichier endommagé »
		Alors le répertoire des logs est vide

	Scénario: Sans répertoire des logs, les messages ne vont que sur les sorties
		Étant donné les messages configurés pour l'exécutable "Machin_essai"
		Quand le code émet une information « 3 sonores vérifiés » et une anomalie « fichier endommagé »
		Alors le répertoire des logs n'existe pas

	Scénario: Un état de session de l'interface ne passe jamais d'un scénario à l'autre
		https://github.com/dascritch/machincast/issues/346 : la fenêtre règle, pour la session, des valeurs gardées au
		niveau d'un module (pré-écoute désactivée, préférences). Un scénario qui ouvre une fenêtre les laissait aux
		suivants : ceux de l'onglet Antenne, qui n'en ouvrent pas, trouvaient la pré-écoute grisée après ceux de la
		pré-écoute sur la sortie factice. tests/conftest.py remet chacune après chaque scénario.

		Alors chaque variable globale d'un module de l'interface est remise après chaque scénario par tests/conftest.py

