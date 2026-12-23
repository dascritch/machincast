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

	# ─── Garde-fous ────────────────────────────────────────

	Scénario: Le code source ne lit l'heure et le hasard qu'à travers les modules dédiés
		Alors aucun fichier de src/ ne lit l'heure ni le hasard en dehors de machincast.clock et machincast.randomness

	Scénario: Le code source n'affiche rien par print : les messages passent par logging
		Alors aucun fichier de src/ n'appelle print

	Scénario: Le code source ne dessine qu'avec un QPainter ouvert par with, qui se ferme même sur une exception
		https://github.com/dascritch/machincast/issues/413 : une exception dans un paintEvent laissait son QPainter
		ouvert ; sous Wayland, le dessin suivant de la fenêtre plantait l'interface (SIGSEGV dans Qt).

		Alors aucun fichier de src/ ne crée de QPainter hors d'un bloc with

	Scénario: Un bouton « Annuler » dit toujours ce qu'il annule
		https://github.com/dascritch/machincast/issues/822, https://github.com/dascritch/machincast/issues/983 : « Annuler
		la suppression », jamais « Annuler » seul ; les saisies passent par dialogs.ask_text, qui demande ce mot.

		Alors aucun fichier de src/ ni des plugins n'a de bouton « Annuler » seul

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

	Scénario: Les chaînes Python ne sont jamais composées avec la notation %
		Alors aucun fichier Python du dépôt ne compose une chaîne ou un message de journal avec la notation %

	# Revue de https://github.com/dascritch/machincast/pull/100, https://github.com/dascritch/machincast/issues/103 :
	# chaque opérande d'un enchaînement de and ou de or est entre parenthèses. https://github.com/dascritch/machincast/issues/340 : ni expression
	# conditionnelle, ni elif, ni compréhension, ni continue.

	Plan du scénario: Le style des conditions se vérifie sur un extrait de code
		Quand je vérifie le style de l'extrait « <code> »
		Alors l'extrait est <verdict>

		Exemples:
			| code                                                  | verdict                                                         |
			| if (a) and (b): pass                                  | accepté                                                         |
			| if (actif is not None) and (f(actif)): pass           | accepté                                                         |
			| if a and (b): pass                                    | refusé : opérande sans parenthèses dans une condition enchaînée |
			| if (a) and f(b): pass                                 | refusé : opérande sans parenthèses dans une condition enchaînée |
			| x = ((a) or (b)) and (c)                              | accepté                                                         |
			| x = (a or b) and (c)                                  | refusé : opérande sans parenthèses dans une condition enchaînée |
			| x = (name) or ("")                                    | accepté                                                         |
			| x = name or ""                                        | refusé : opérande sans parenthèses dans une condition enchaînée |
			| f(a and b)                                            | refusé : opérande sans parenthèses dans une condition enchaînée |
			| assert (a) or (b)                                     | accepté                                                         |
			| y = a if b else c                                     | refusé : expression conditionnelle                              |
			| y = None if v is None else int(str(v))                | refusé : expression conditionnelle                              |
			| y = c\nif b: y = a                                    | accepté                                                         |
			| if a: pass\nelif b: pass                              | refusé : elif                                                   |
			| if a: pass\nelse:\n    if b: pass                     | accepté                                                         |
			| match a:\n    case 1: pass\n    case _: pass          | accepté                                                         |
			| y = [v for v in w]                                    | accepté                                                         |
			| y = {v for v in w}                                    | accepté                                                         |
			| y = {v: 1 for v in w}                                 | accepté                                                         |
			| y = [v for v in w if v]                               | accepté                                                         |
			| y = any(v for v in w)                                 | accepté                                                         |
			| y = [v for v in w if v if v]                          | refusé : compréhension trop complexe : imbriquée, à plusieurs for ou à plusieurs if |
			| y = [a for v in w for a in v]                         | refusé : compréhension trop complexe : imbriquée, à plusieurs for ou à plusieurs if |
			| y = [[a for a in v] for v in w]                       | refusé : compréhension trop complexe : imbriquée, à plusieurs for ou à plusieurs if |
			| y = any(v for v in w if v)                            | refusé : any() ou all() sur un générateur qui filtre            |
			| for v in w: y.append(v)                               | accepté                                                         |
			| for v in w:\n    if v: continue                       | refusé : continue                                               |
			| for v in w:\n    if v: break                          | accepté                                                         |

	Scénario: Tout le code Python du dépôt suit le style des conditions
		Alors aucun fichier Python de src/ ni de tests/ n'enfreint le style des conditions

	Scénario: Les variables des scripts bash s'écrivent avec accolades
		Alors aucun script bash du dépôt n'écrit une variable sans accolades

	Scénario: Chaque dépendance déclarée a sa version exacte dans constraints.txt
		Alors chaque dépendance de pyproject.toml, de développement comprise, a une version exacte dans constraints.txt
		Et install.sh passe constraints.txt à pip

	Scénario: Un « # noqa » sans effet est refusé, et la couverture suit les sous-processus
		Alors la configuration de ruff active la règle RUF100
		Et la configuration de coverage mesure les sous-processus

	Scénario: Une fonction trop complexe est refusée
		Alors la configuration de ruff active la règle C901, avec une complexité d'au plus 15

	Scénario: Un booléen se passe par son nom
		Alors la configuration de ruff active les règles FBT001 et FBT002 sur le code de src

	Scénario: L'interface ne dépend ni de la diffusion ni du moteur audio
		Alors l'interface n'importe ni la diffusion, ni son moteur, ni ses plans
		Et le paquet partagé n'importe ni Qt, ni GStreamer, ni le player, ni l'interface

	Scénario: Les classes Qt de l'interface n'écrivent aucune requête
		Alors aucun module de l'interface qui importe Qt n'exécute de requête

	Scénario: Les requêtes SQL d'un binaire sont toutes dans son module de requêtes
		https://github.com/dascritch/machincast/issues/583 : player/queries.py, indexer/queries.py,
		intranet/queries.py, le paquet interface/queries/, admin_queries.py pour les programmes d'administration et
		shared/queries.py ; database.open_connection endosse le rôle. Ailleurs, ni execute, ni chaîne SQL.
		Alors aucune requête SQL n'est écrite ni exécutée hors des modules de requêtes

	Plan du scénario: Une jointure implicite se reconnaît
		https://github.com/dascritch/machincast/issues/780 : une jointure s'écrit JOIN … ON, ou CROSS JOIN. NATURAL et USING
		joignent sur le nom des colonnes : une colonne ajoutée plus tard change la requête sans qu'on y ait touché. La
		virgule entre deux tables perd sa condition dans WHERE.
		Alors la requête « <requête> » <verdict>

		Exemples:
			| requête                                                         | verdict                                |
			| SELECT 1 FROM sounds NATURAL JOIN feeds                         | a pour jointure implicite « NATURAL »  |
			| SELECT 1 FROM sounds NATURAL LEFT OUTER JOIN feeds              | a pour jointure implicite « NATURAL »  |
			| SELECT 1 FROM sounds JOIN feeds USING (id)                      | a pour jointure implicite « USING »    |
			| SELECT 1 FROM sounds s LEFT JOIN feeds AS f USING ( id, name )  | a pour jointure implicite « USING »    |
			| SELECT 1 FROM sounds s JOIN (SELECT id FROM feeds) f USING (id) | a pour jointure implicite « USING »    |
			| SELECT 1 FROM sounds, feeds WHERE feeds.id = sounds.feed_id     | a pour jointure implicite « virgule »  |
			| SELECT 1 FROM sounds s, feeds f WHERE f.id = s.feed_id          | a pour jointure implicite « virgule »  |
			| SELECT 1 FROM sounds s JOIN feeds f ON f.id = s.feed_id         | n'a que des jointures explicites       |
			| SELECT 1 FROM sounds s CROSS JOIN feeds f                       | n'a que des jointures explicites       |
			| SELECT extract(epoch FROM duration), title FROM sounds          | n'a que des jointures explicites       |
			| DELETE FROM bank_sounds b USING sounds s WHERE b.sound_id = s.id | n'a que des jointures explicites      |
			| ALTER TABLE banks ALTER COLUMN mode TYPE m USING mode::text::m  | n'a que des jointures explicites       |
			| REVOKE SELECT ON sounds FROM machincast_player, public;         | n'a que des jointures explicites       |

	Scénario: Toutes les jointures du dépôt sont explicites
		Alors aucune requête de src/, de plugins/, de tests/ ni de harness/ n'a de jointure implicite

	Scénario: Une fonction publique longue est documentée, sans affectation à soi-même ni subprocess sans check
		Alors la configuration de ruff active les règles PLW0127 et PLW1510 sur le code de src
		Et chaque fonction publique de plus de 15 lignes a une docstring

	Scénario: Un test n'attend jamais une durée fixe sans la nommer
		Alors aucun test n'appelle qtbot.wait ni time.sleep hors d'une boucle d'attente, sauf par tests/waiting.py

	Scénario: Un fichier d'étapes partagées reste lisible
		Alors aucun fichier d'étapes partagées de tests/ ne dépasse 1500 lignes

	Scénario: Un état de session de l'interface ne passe jamais d'un scénario à l'autre
		https://github.com/dascritch/machincast/issues/346 : la fenêtre règle, pour la session, des valeurs gardées au
		niveau d'un module (pré-écoute désactivée, préférences). Un scénario qui ouvre une fenêtre les laissait aux
		suivants : ceux de l'onglet Antenne, qui n'en ouvrent pas, trouvaient la pré-écoute grisée après ceux de la
		pré-écoute sur la sortie factice. tests/conftest.py remet chacune après chaque scénario.

		Alors chaque variable globale d'un module de l'interface est remise après chaque scénario par tests/conftest.py

