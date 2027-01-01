# language: fr
Fonctionnalité: Les règles du plugin « push », sans base
	En tant que directeur d'antenne,
	je veux avoir les informations identifiant nos programmes sur le RDS en FM et en DAB+,
	afin que nos auditeurs sachent ce qu'ils viennent d'écouter.

	https://github.com/dascritch/machincast/issues/916 : les documents, les envois, la grille publiée et la fenêtre du plugin,
	sur une antenne et des réglages en mémoire. push.feature les décrit, et montre le plugin dans MachinCast, sur la base de
	test.

	Contexte:
		Étant donné la clé des secrets « une-cle-de-chiffrement-de-32-caracteres »
		Et un serveur HTTP qui reçoit les envois

	# ─── Templates ──────────────────────────────────────────

	Scénario: Un template donne les événements et les titres, précédents, en cours et suivants
		Étant donné l'antenne :
			| quoi     | rang | nom          | début            | fin              |
			| event    | 1    | Fil de nuit  | 2026-12-01 06:00 | 2026-12-01 07:00 |
			| event    | 0    | La matinale  | 2026-12-01 07:00 | 2026-12-01 09:00 |
			| event    | -1   | Le journal   | 2026-12-01 09:00 | 2026-12-01 09:15 |
			| title    | 1    | Radio – Jingle |                |                  |
			| title    | 0    | Les Gaufres – Café à minuit | 2026-12-01 07:58 | 2026-12-01 08:02 |
			| title    | -1   | Le journal   |                  |                  |
		Quand le template est rendu :
			"""
			{{ event(1).name }} / {{ event(0).name }} de {{ event(0).start | hour }} à {{ event(0).end | hour }} / {{ event(-1).name }}
			{{ title(1).name }} / {{ title(0).name }} jusqu'à {{ title(0).end | hour }} / {{ title(-1).name }} / [{{ title(-2).name }}]
			"""
		Alors le document est :
			"""
			Fil de nuit / La matinale de 07:00 à 09:00 / Le journal
			Radio – Jingle / Les Gaufres – Café à minuit jusqu'à 08:02 / Le journal / []
			"""

	Scénario: Les filtres échappent le texte en XML ou en JSON, et le transcodent vers un autre jeu de caractères
		Étant donné l'antenne :
			| quoi  | rang | nom                         | début | fin |
			| title | 0    | Tom & Jerry <“Noël”> à 5 €  |       |     |
		Quand le template est rendu :
			"""
			<title>{{ title(0).name | xml }}</title>
			{"title": {{ title(0).name | json }}}
			{{ title(0).name | charset("iso-8859-15") }}
			"""
		Alors le document est :
			"""
			<title>Tom &amp; Jerry &lt;“Noël”&gt; à 5 €</title>
			{"title": "Tom & Jerry <“Noël”> à 5 €"}
			Tom & Jerry <?Noël?> à 5 €
			"""

	# https://github.com/dascritch/machincast/issues/826

	Plan du scénario: Le filtre xml suit l'échappement du document : aucun, minimal (le défaut) ou étendu
		Étant donné l'antenne :
			| quoi  | rang | nom                                          | début | fin |
			| title | 0    | Tom & Jerry <"Noël"> l'été – 5 €             |       |     |
		Quand le template est rendu avec l'échappement « <échappement> » :
			"""
			<title>{{ title(0).name | xml }}</title>
			"""
		Alors le document est :
			"""
			<title><rendu></title>
			"""

		Exemples:
			| échappement | rendu                                                                              |
			| aucun       | Tom & Jerry <"Noël"> l'été – 5 €                                                   |
			| minimal     | Tom &amp; Jerry &lt;&quot;Noël&quot;&gt; l'été – 5 €                               |
			| étendu      | Tom &amp; Jerry &lt;&quot;No&#235;l&quot;&gt; l&#39;&#233;t&#233; &#8211; 5 &#8364; |

	Plan du scénario: Un document est encodé dans le jeu de caractères choisi, un caractère absent devenant « ? », ou « � » en UCS-2
		Quand le document « essai.xml » de type « application/xml », en <encodage>, est rendu :
			"""
			é€😀
			"""
		Alors le contenu du document rendu est <octets>

		Exemples:
			| encodage     | octets                       |
			| utf-8        | c3a9e282acf09f9880           |
			| utf-8-bom    | efbbbfc3a9e282acf09f9880     |
			| iso-8859-15  | e9a43f                       |
			| iso-8859-1   | e93f3f                       |
			| windows-1252 | e9803f                       |
			| ascii        | 3f3f3f                       |
			| cp437        | 823f3f                       |
			| ucs-2        | 00e920acfffd                 |
			| ucs-2-bom    | feff00e920acfffd             |
			| utf-16       | 00e920acd83dde00             |
			| utf-16-bom   | feff00e920acd83dde00         |

	Plan du scénario: Un document encodé se relit dans son encodage, comme l'aperçu le montre
		Quand le document « essai.xml » de type « application/xml », en <encodage>, est rendu :
			"""
			Café – 5 €
			"""
		Alors le document rendu se relit « Café – 5 € »

		Exemples:
			| encodage     |
			| utf-8        |
			| utf-8-bom    |
			| windows-1252 |
			| ucs-2        |
			| ucs-2-bom    |
			| utf-16       |
			| utf-16-bom   |

	Plan du scénario: Un template fautif est refusé, avec sa ligne
		Quand le template est rendu :
			"""
			<?xml version="1.0"?>
			<template>
			<texte><faute></texte>
			"""
		Alors le rendu échoue à la ligne <ligne>, en disant « <raison> »

		Exemples:
			| faute                    | ligne | raison                    |
			| {{ title(0).name }       | 3     | unexpected '}'            |
			| {{ inconnu.name }}       | 3     | 'inconnu' is undefined    |
			| {{ ''.__class__ }}       | 3     | unsafe                    |

	# ─── Envoi ─────────────────────────────────────────────

	Plan du scénario: Un envoi HTTP donne le document, son type, son encodage et son authentification
		Étant donné la destination « rds_fm » :
			| réglage          | valeur              |
			| method           | <méthode>           |
			| authentication   | <authentification>  |
			| username         | radio               |
			| headers          | X-Api-Key           |
		Et le document de type « application/xml », en <encodage>
		Et les secrets de la destination « rds_fm » :
			| secret           | valeur    |
			| password         | secret    |
			| token            | jeton     |
			| X-Api-Key        | clef      |
		Quand la destination « rds_fm » reçoit « <titre>Café</titre> »
		Alors le serveur a reçu un <méthode>, de type « application/xml », en <encodage>, avec l'en-tête « <en-tête> » valant « <valeur> »

		Exemples:
			| méthode | encodage    | authentification | en-tête       | valeur                    |
			| POST    | utf-8       | basic            | Authorization | Basic cmFkaW86c2VjcmV0    |
			| PUT     | iso-8859-15 | bearer           | Authorization | Bearer jeton              |
			| POST    | utf-8       | headers          | X-Api-Key     | clef                      |

	Scénario: Un envoi qui échoue est retenté, puis abandonné et noté au log, une seule fois par heure et par destination
		Étant donné la destination « rds_fm », 3 tentatives, à 0 seconde l'une de l'autre
		Et le serveur répond 503 à toutes les demandes
		Quand la destination « rds_fm » reçoit « premier » à 08:00
		Alors le serveur a reçu 3 demandes
		Et le log a 1 incident « push failed » : « “rds_fm”: onair: onair.xml: HTTP 503 »
		Quand la destination « rds_fm » reçoit « deuxième » à 08:30
		Alors le log a 1 incident « push failed » : « “rds_fm”: onair: onair.xml: HTTP 503 »
		Quand la destination « rds_fm » reçoit « troisième » à 09:01
		Alors le log a 2 incidents « push failed » : « “rds_fm”: onair: onair.xml: HTTP 503 »

	Scénario: Un envoi réussit à sa deuxième tentative, sans incident
		Étant donné la destination « rds_fm », 3 tentatives, à 0 seconde l'une de l'autre
		Et le serveur répond 503 à la première demande
		Quand la destination « rds_fm » reçoit « premier » à 08:00
		Alors le serveur a reçu 2 demandes
		Et le log n'a aucun incident

	Plan du scénario: Une adresse qui redirige est un échec, et l'incident donne la nouvelle
		https://github.com/dascritch/machincast/issues/1143 : un POST redirigé repartirait sans son document, et la
		réponse 200 le ferait croire reçu. L'argument d'une adresse peut être un secret : le log ne le montre pas.
		Étant donné la destination « rds_fm », 2 tentatives, à 0 seconde l'une de l'autre
		Et le serveur redirige toutes les demandes, par un <code>
		Quand la destination « rds_fm » reçoit « premier » à 08:00
		Alors le serveur a reçu 2 demandes
		Et le log a un incident « push failed » : HTTP <code>, avec la nouvelle adresse, sans son argument

		Exemples:
			| code |
			| 301  |
			| 302  |
			| 303  |
			| 307  |
			| 308  |

	# ─── Tester la destination ──────────────────────────────

	Scénario: « Tester la destination » envoie le document d'essai en HTTP, et dit la réponse
		Quand la fenêtre du plugin s'ouvre
		Et je crée la destination « site », à l'adresse du serveur HTTP « /site/{filename} »
		Et je clique sur « Tester la destination »
		Alors le résultat dit bientôt « “site”: Envoyé : HTTP 200 »
		Et le serveur a reçu « /site/machincast_test.json », le document d'essai

	Scénario: « Tester la destination » dit l'échec d'une destination injoignable
		Quand la fenêtre du plugin s'ouvre
		Et je crée la destination « site », à l'adresse du serveur HTTP « /site/{filename} »
		Et le serveur répond 503 à toutes les demandes
		Et je clique sur « Tester la destination »
		Alors le résultat dit bientôt « “site”: Non envoyé : machincast_test.json: HTTP 503 »

	Scénario: « Tester la destination » dit la nouvelle adresse d'une destination qui redirige
		Quand la fenêtre du plugin s'ouvre
		Et je crée la destination « site », à l'adresse du serveur HTTP « /site/{filename} »
		Et le serveur redirige toutes les demandes, par un 301
		Et je clique sur « Tester la destination »
		Alors le résultat dit bientôt « “site”: Non envoyé : machincast_test.json: HTTP 301 → »

	Scénario: « Tester la destination » dit l'échec d'un serveur qui ne parle pas HTTP
		https://github.com/dascritch/machincast/issues/395 : l'envoi s'arrêtait, et la destination n'envoyait plus rien.

		Quand la fenêtre du plugin s'ouvre
		Et je crée la destination « site », à l'adresse du serveur HTTP « /site/{filename} »
		Et le serveur répond « 220 smtp.radio.example », qui n'est pas de l'HTTP
		Et je clique sur « Tester la destination »
		Alors le résultat dit bientôt « “site”: Non envoyé : machincast_test.json: 220 smtp.radio.example »

	# ─── Machin cast ──────────────────────────────────────

	Scénario: Un changement de titre envoie les documents de chaque publication active à ses destinations, sauf ceux qui n'ont pas changé
		Étant donné la destination « rds_fm », en HTTP, à l'adresse « /rds/{filename} »
		Et la destination « dab », en HTTP, à l'adresse « /dab/{filename} »
		Et la publication « titre », vers « rds_fm », « dab », avec le document « titre.txt » : « {{ title(0).name }} »
		Et la publication « emission », vers « dab », avec les documents :
			| fichier       | template                            |
			| emission.xml  | <e>{{ event(0).name }}</e>          |
			| emission.json | {"e": {{ event(0).name \| json }}}  |
		Et la publication « hors_service », désactivée, vers « rds_fm », avec le document « hors.txt » : « x »
		Et l'antenne :
			| quoi  | rang | nom         | début | fin |
			| event | 0    | La matinale |       |     |
			| title | 0    | Café        |       |     |
		Quand Machin cast annonce un nouveau titre
		Alors le serveur a reçu « /rds/titre.txt » : « Café »
		Et le serveur a reçu « /dab/titre.txt » : « Café »
		Et le serveur a reçu « /dab/emission.xml » : « <e>La matinale</e> »
		Et le serveur a reçu « /dab/emission.json » : « {"e": "La matinale"} »
		Et le serveur a reçu 4 demandes
		Étant donné l'antenne :
			| quoi  | rang | nom         | début | fin |
			| event | 0    | Le journal  |       |     |
			| title | 0    | Café        |       |     |
		Quand Machin cast annonce un nouvel événement
		Alors le serveur a reçu « /dab/emission.xml » : « <e>Le journal</e> »
		Et le serveur a reçu « /dab/emission.json » : « {"e": "Le journal"} »
		Et le serveur a reçu 6 demandes

	Scénario: L'antenne finie, puis reprise, n'envoie que ce qui a changé
		https://github.com/dascritch/machincast/issues/1124 : Machin cast reste, et sait ce qu'il a déjà envoyé.
		Étant donné la destination « site », en HTTP, à l'adresse « /site/{filename} »
		Et la publication « titre », vers « site », avec le document « titre.txt » : « {{ title(0).name }} »
		Et l'antenne :
			| quoi  | rang | nom  | début | fin |
			| title | 0    | Café |       |     |
		Quand un sonore commence
		Alors le serveur a reçu « /site/titre.txt » : « Café »
		Quand l'antenne finit, puis reprend
		Et un sonore commence
		Alors aucun autre envoi ne part
		Étant donné l'antenne :
			| quoi  | rang | nom | début | fin |
			| title | 0    | Thé |       |     |
		Quand un sonore commence
		Alors le serveur a reçu « /site/titre.txt » : « Thé »
		Et le serveur a reçu 2 demandes

	Scénario: Après la fin de l'antenne, plus rien ne part
		Étant donné la destination « site », en HTTP, à l'adresse « /site/{filename} »
		Et la publication « titre », vers « site », avec le document « titre.txt » : « {{ title(0).name }} »
		Et l'antenne :
			| quoi  | rang | nom  | début | fin |
			| title | 0    | Café |       |     |
		Quand l'antenne finit
		Et un sonore commence
		Alors aucun autre envoi ne part

	# ─── Destination modifiée sans redémarrage (https://github.com/dascritch/machincast/issues/788) ───

	Scénario: Une destination modifiée reçoit de nouveau les documents de ses publications, même inchangés
		Une adresse nouvelle n'attend pas que le titre change : elle reçoit tout au prochain envoi.
		Étant donné la destination « site », en HTTP, à l'adresse « /ancien/{filename} »
		Et la publication « titre », vers « site », avec le document « titre.txt » : « {{ title(0).name }} »
		Et l'antenne :
			| quoi  | rang | nom  | début | fin |
			| title | 0    | Café |       |     |
		Quand Machin cast annonce un nouveau titre
		Alors le serveur a reçu « /ancien/titre.txt » : « Café »
		Quand la destination « site » passe à l'adresse « /nouveau/{filename} »
		Et Machin cast annonce un nouvel événement
		Alors le serveur a reçu « /nouveau/titre.txt » : « Café »
		Et le serveur a reçu 2 demandes

	Scénario: Un envoi qui attend sa tentative suivante part à l'adresse enregistrée entre-temps
		Le lecteur ne continue pas d'appeler une adresse que l'équipe vient de changer : un ancien implant retiré du
		serveur ne reçoit plus rien.
		Étant donné la destination « site », en HTTP, à l'adresse « /ancien/{filename} », 2 tentatives
		Et la publication « titre », vers « site », avec le document « titre.txt » : « {{ title(0).name }} »
		Et le serveur répond 503 à la première demande
		Et que pendant l'attente d'une deuxième tentative, la destination « site » passera à l'adresse « /nouveau/{filename} »
		Et l'antenne :
			| quoi  | rang | nom  | début | fin |
			| title | 0    | Café |       |     |
		Quand Machin cast annonce un nouveau titre
		Alors le serveur a reçu « /nouveau/titre.txt » : « Café »
		Et le serveur a reçu 2 demandes
		Et le log n'a aucun incident

	Scénario: Un envoi qui attend sa tentative suivante est abandonné, sans incident, si sa destination est supprimée
		Étant donné la destination « site », en HTTP, à l'adresse « /site/{filename} », 2 tentatives
		Et la publication « titre », vers « site », avec le document « titre.txt » : « {{ title(0).name }} »
		Et le serveur répond 503 à la première demande
		Et que pendant l'attente d'une deuxième tentative, la destination « site » sera supprimée
		Et l'antenne :
			| quoi  | rang | nom  | début | fin |
			| title | 0    | Café |       |     |
		Quand Machin cast annonce un nouveau titre
		Alors la file de la destination a fini son envoi
		Et le serveur a reçu 1 demandes
		Et le log n'a aucun incident

	Scénario: Les envois d'une publication qui attendent se fondent : la file d'une destination ne s'allonge pas
		Pendant qu'un envoi attend sa tentative suivante, deux titres passent : seul le dernier part ensuite.
		Étant donné la destination « site », en HTTP, à l'adresse « /site/{filename} », 2 tentatives
		Et la publication « titre », vers « site », avec le document « titre.txt » : « {{ title(0).name }} »
		Et le serveur répond 503 à la première demande
		Et que pendant l'attente d'une deuxième tentative, Machin cast annoncera les titres « Thé » et « Chocolat »
		Et l'antenne :
			| quoi  | rang | nom  | début | fin |
			| title | 0    | Café |       |     |
		Quand Machin cast annonce un nouveau titre
		Alors le serveur a reçu « /site/titre.txt » : « Chocolat »
		Et le serveur a reçu 3 demandes

	Scénario: Un document peut être un fichier du poste, comme l'image de l'émission en cours
		Étant donné l'image « La matinale.jpg » du poste
		Et la destination « site », en HTTP, à l'adresse « /site/{filename} »
		Et la publication « emission », vers « site », avec le document « emission.jpg », de type « image/jpeg », lu du fichier « {{ images }}/{{ event(0).name }}.jpg »
		Et l'antenne :
			| quoi  | rang | nom         | début | fin |
			| event | 0    | La matinale |       |     |
		Quand Machin cast annonce un nouvel événement
		Alors le serveur a reçu « /site/emission.jpg », de type « image/jpeg », l'image « La matinale.jpg »

	Scénario: Un document qui ne se rend pas est un incident de sa publication ; les autres partent
		Étant donné la destination « site », en HTTP, à l'adresse « /site/{filename} »
		Et la publication « emission », vers « site », avec les documents :
			| fichier      | template                   |
			| bon.txt      | {{ event(0).name }}        |
			| mauvais.txt  | {{ inconnu }}              |
		Et l'antenne :
			| quoi  | rang | nom         | début | fin |
			| event | 0    | La matinale |       |     |
		Quand Machin cast annonce un nouvel événement
		Alors le serveur a reçu « /site/bon.txt » : « La matinale »
		Et le log a 1 incident « push failed » : « “emission”: mauvais.txt: ligne 1 : 'inconnu' is undefined »

	Scénario: Machin cast prend l'antenne de l'airplay et de l'état que publie Machin player, masquage appliqué
		Étant donné l'émission « Matinale », au nom public « La matinale », qui masque ses sonores, de 07:00 à 09:00
		Et l'émission « Journal », au nom public « Le journal », de 09:00 à 09:15
		Et le passage terminé de « Radio – Jingle » dans « Matinale »
		Et le passage en cours de « Les Gaufres – Café à minuit » dans « Matinale »
		Et l'état publié : en cours « Les Gaufres – Café à minuit » dans « Matinale », puis « Rita – Tango » dans « Journal », événement suivant « Journal »
		Quand l'antenne est lue par Machin cast
		Alors l'antenne est :
			| quoi  | rang | nom         |
			| event | 0    | La matinale |
			| event | -1   | Le journal  |
			| title | 1    | La matinale |
			| title | 0    | La matinale |
			| title | -1   | Rita – Tango |

	Scénario: Un nom public qui cite l'artiste et le titre les met en forme, et l'émission garde son nom interne
		https://github.com/dascritch/machincast/issues/170 : la même règle que sur la page publique.

		Étant donné l'émission « Matinale », au nom public « ♪ {titre}, de {artiste} », de 07:00 à 09:00
		Et le passage terminé de « Radio – Jingle » dans « Matinale »
		Et le passage en cours de « Les Gaufres – Café à minuit » dans « Matinale »
		Et l'état publié : en cours « Les Gaufres – Café à minuit » dans « Matinale », puis « Rita – Tango » dans « Matinale », événement suivant « Matinale »
		Quand l'antenne est lue par Machin cast
		Alors l'antenne est :
			| quoi  | rang | nom                           |
			| event | 0    | Matinale                      |
			| event | -1   | Matinale                      |
			| title | 1    | ♪ Jingle, de Radio            |
			| title | 0    | ♪ Café à minuit, de Les Gaufres |
			| title | -1   | ♪ Tango, de Rita              |

	Scénario: Le format général met en forme les sonores, et laisse son nom public à l'émission
		https://github.com/dascritch/machincast/issues/170

		Étant donné l'émission « Matinale », au nom public « La matinale », de 07:00 à 09:00
		Et le format général « {titre} ({artiste}) »
		Et le passage terminé de « Radio – Jingle » dans « Matinale »
		Et le passage en cours de « Les Gaufres – Café à minuit » dans « Matinale »
		Et l'état publié : en cours « Les Gaufres – Café à minuit » dans « Matinale », puis « Rita – Tango » dans « Matinale », événement suivant « Matinale »
		Quand l'antenne est lue par Machin cast
		Alors l'antenne est :
			| quoi  | rang | nom                         |
			| event | 0    | La matinale                 |
			| event | -1   | La matinale                 |
			| title | 1    | Jingle (Radio)              |
			| title | 0    | Café à minuit (Les Gaufres) |
			| title | -1   | Tango (Rita)                |

	Scénario: Le prochain titre d'une émission qui masque ses sonores ne donne que le nom de l'émission, même prêté par une autre
		Étant donné l'émission « Matinale », au nom public « La matinale », qui masque ses sonores, de 07:00 à 09:00
		Et l'émission « Journal », au nom public « Le journal », de 09:00 à 09:15
		Et le passage en cours de « Les Gaufres – Café à minuit » dans « Journal »
		Et l'état publié : en cours « Les Gaufres – Café à minuit » dans « Journal », puis « Rita – Tango » dans « Matinale », événement suivant « Journal »
		Quand l'antenne est lue par Machin cast
		Alors le titre de rang -1 est « La matinale », sans artiste ni titre
		Étant donné « Matinale » prête son nom au prochain titre, joué par « Journal »
		Quand l'antenne est lue par Machin cast
		Alors le titre de rang -1 est « La matinale », sans artiste ni titre

	Scénario: Les passages successifs d'un même événement n'en font qu'un seul passé
		Étant donné l'émission « Nuit », au nom public « La nuit », de 05:00 à 06:00
		Et l'émission « Aube », au nom public « L'aube », de 06:00 à 07:00
		Et l'émission « Matinale », au nom public « La matinale », de 07:00 à 09:00
		Et le passage terminé de « Rita – Tango » dans « Nuit »
		Et le passage terminé de « Rita – Valse » dans « Nuit »
		Et le passage terminé de « Radio – Jingle » dans « Aube »
		Et le passage terminé de « Radio – Réveil » dans « Aube »
		Et le passage en cours de « Les Gaufres – Café à minuit » dans « Matinale »
		Quand l'antenne est lue par Machin cast
		Alors l'antenne est :
			| quoi  | rang | nom                         |
			| event | 2    | La nuit                     |
			| event | 1    | L'aube                      |
			| event | 0    | La matinale                 |
			| title | 4    | Rita – Tango                |
			| title | 3    | Rita – Valse                |
			| title | 2    | Radio – Jingle              |
			| title | 1    | Radio – Réveil              |
			| title | 0    | Les Gaufres – Café à minuit |

	# ─── Grille antenne (https://github.com/dascritch/machincast/issues/303) ───

	Scénario: Un template donne la grille des émissions et des spéciaux à venir
		Étant donné la grille :
			| nom         | priorité | début            | fin              |
			| La matinale | show     | 2026-12-01 07:00 | 2026-12-01 09:00 |
			| Concert     | special  | 2026-12-02 20:00 | 2026-12-02 22:00 |
		Quand le template est rendu :
			"""
			{% for show in grid() %}{% if not loop.first %}
			{% endif %}{{ show.name }} ({{ show.priority }}) {{ show.start | date }} {{ show.start | hour }}-{{ show.end | hour }}{% endfor %}
			"""
		Alors le document est :
			"""
			La matinale (show) 2026-12-01 07:00-09:00
			Concert (special) 2026-12-02 20:00-22:00
			"""

	Scénario: Un document iCalendar est échappé, daté en UTC, plié à 75 octets, ses lignes finies par CRLF
		Étant donné la grille :
			| nom                                                                  | priorité | début            | fin              |
			| Musiques du monde, de Paris à Dakar ; une émission longue à nommer   | show     | 2026-12-01 07:00 | 2026-12-01 09:00 |
		Quand le document « grille.ics » de type « text/calendar » est rendu :
			"""
			BEGIN:VCALENDAR
			{% for show in grid() %}BEGIN:VEVENT
			UID:{{ show.uid }}
			DTSTART:{{ show.start | ics_date }}
			SUMMARY:{{ show.name | ics }}
			END:VEVENT
			{% endfor %}END:VCALENDAR
			"""
		Alors le document rendu a ses lignes finies par CRLF, et aucune de plus de 75 octets
		Et le document rendu, déplié, contient « DTSTART:20261201T060000Z »
		Et le document rendu, déplié, contient « SUMMARY:Musiques du monde\, de Paris à Dakar \; une émission longue à nommer »
		Et le document rendu, déplié, contient « UID: »

	Scénario: La grille ne publie que les émissions et les spéciaux, sans les sessions annulées
		Étant donné un plugin qui ajoute le mode d'envoi « Tiroir »
		Et la destination « agenda », du mode « tiroir »
		Et la publication « grille », déclenchée par la grille, vers « agenda », avec le document « grille.txt » : « {% for show in grid() %}{{ show.name }} {{ show.start | date }}{{ "\n" }}{% endfor %} »
		Et dans la grille, l'émission « Matinale », au nom public « La matinale », chaque jour de 07:00 à 09:00, depuis le 2026-12-01
		Et dans la grille, l'émission « Matinale » a sa session du 2026-12-02 annulée
		Et dans la grille, le spécial « Concert », le 2026-12-03 de 20:00 à 22:00
		Et dans la grille, le fil musical « Nuit », chaque jour de 00:00 à 06:00
		Quand Machin cast lit la grille, le 2026-12-01 à 08:00
		Alors le tiroir de « agenda » contient bientôt « grille.txt » :
			"""
			La matinale 2026-12-01
			La matinale 2026-12-03
			Concert 2026-12-03
			La matinale 2026-12-04
			La matinale 2026-12-05
			La matinale 2026-12-06
			La matinale 2026-12-07
			La matinale 2026-12-08
			La matinale 2026-12-09
			La matinale 2026-12-10
			La matinale 2026-12-11
			La matinale 2026-12-12
			La matinale 2026-12-13
			La matinale 2026-12-14
			"""

	Scénario: Une publication de la grille ne publie que les jours qu'elle règle
		Étant donné un plugin qui ajoute le mode d'envoi « Tiroir »
		Et la destination « agenda », du mode « tiroir »
		Et la publication « semaine », déclenchée par la grille sur 3 jours, vers « agenda », avec le document « semaine.txt » : « {% for show in grid() %}{{ show.name }} {{ show.start | date }}{{ "\n" }}{% endfor %} »
		Et la publication « mois », déclenchée par la grille sur 28 jours, vers « agenda », avec le document « mois.txt » : « {{ grid() | length }} »
		Et dans la grille, l'émission « Matinale », au nom public « La matinale », chaque jour de 07:00 à 09:00, depuis le 2026-12-01
		Quand Machin cast lit la grille, le 2026-12-01 à 08:00
		Alors le tiroir de « agenda » contient bientôt « semaine.txt » :
			"""
			La matinale 2026-12-01
			La matinale 2026-12-02
			La matinale 2026-12-03
			"""
		Et le tiroir de « agenda » contient bientôt « mois.txt » : « 28 »

	Scénario: Une session de la grille a la couleur que lui donne un plugin, et le texte le plus lisible dessus
		Étant donné un plugin qui ajoute le mode d'envoi « Tiroir »
		Et la destination « agenda », du mode « tiroir »
		Et la publication « grille », déclenchée par la grille, vers « agenda », avec le document « grille.txt » : « {% for show in grid() %}{{ show.name }}:{{ show.colour }}:{{ show.text_colour }}{{ "\n" }}{% endfor %} »
		Et dans la grille, le spécial « Concert », le 2026-12-03 de 20:00 à 22:00
		Et dans la grille, le spécial « Bal », le 2026-12-04 de 20:00 à 22:00
		Et dans la grille, le spécial « Fanfare », le 2026-12-05 de 20:00 à 22:00
		Et un plugin qui colore « Concert » en « #3d3d3d », « Bal » en « #f2c14e », et rien d'autre
		Quand Machin cast lit la grille, le 2026-12-01 à 08:00
		Alors le tiroir de « agenda » contient bientôt « grille.txt » :
			"""
			Concert:#3d3d3d:#ffffff
			Bal:#f2c14e:#000000
			Fanfare::
			"""

	Scénario: Une session de la grille a les métadonnées que lui donne un plugin ; un champ sans valeur est vide
		https://github.com/dascritch/machincast/issues/649 : show.metadata.podcast, par le point « grid.event_metadata ».

		Étant donné un plugin qui ajoute le mode d'envoi « Tiroir »
		Et la destination « agenda », du mode « tiroir »
		Et la publication « grille », déclenchée par la grille, vers « agenda », avec le document « grille.txt » : « {% for show in grid() %}{{ show.name }}:{{ show.metadata.podcast }}:{{ show.metadata.sponsor }}{{ "\n" }}{% endfor %} »
		Et dans la grille, le spécial « Concert », le 2026-12-03 de 20:00 à 22:00
		Et dans la grille, le spécial « Bal », le 2026-12-04 de 20:00 à 22:00
		Et un plugin qui donne à « Concert » le podcast « https://radio.example/concert », et rien d'autre
		Quand Machin cast lit la grille, le 2026-12-01 à 08:00
		Alors le tiroir de « agenda » contient bientôt « grille.txt » :
			"""
			Concert:https://radio.example/concert:
			Bal::
			"""

	Scénario: La grille se pousse en grille horaire, comme l'agenda de l'intranet, aux couleurs et avec les métadonnées
		https://github.com/dascritch/machincast/issues/715 : hour_grid("podcast"), un document HTML autonome, une semaine
		après l'autre, sa feuille de style incluse, sans script.

		Étant donné un plugin qui ajoute le mode d'envoi « Tiroir »
		Et la destination « agenda », du mode « tiroir »
		Et la publication « grille », déclenchée par la grille, vers « agenda », avec le document « grille.html » : « {{ hour_grid("podcast") }} »
		Et dans la grille, le spécial « Concert », le 2026-12-03 de 20:00 à 22:00
		Et un plugin qui colore « Concert » en « #3d3d3d », et rien d'autre
		Et un plugin qui donne à « Concert » le podcast « https://radio.example/concert », et rien d'autre
		Quand Machin cast lit la grille, le 2026-12-01 à 08:00
		Alors le tiroir de « agenda » a bientôt « grille.html », qui contient :
			| extrait                                                                                          |
			| <section class="semaine"><h2>Semaine du 30/11/2026</h2>                                          |
			| <section class="semaine"><h2>Semaine du 14/12/2026</h2>                                          |
			| <span class="summary p-name">Concert</span>                                                      |
			| fill="#3d3d3d"                                                                                   |
			| <div class="details"><a href="https://radio.example/concert">https://radio.example/concert</a></div> |
			| .calendrier { max-height: none; overflow: visible; }                                 |
			| <meta name="viewport" content="width=device-width, initial-scale=1"> |
		Et « grille.html » de « agenda » n'a pas de script

	Scénario: La grille part du lundi de la semaine en cours, et la grille horaire dessine des semaines entières
		https://github.com/dascritch/machincast/issues/760 : la grille horaire, de la semaine en cours à celle du dernier
		jour publié, du lundi au dimanche ; grid(), du lundi de la semaine en cours au dernier jour publié. Les jours
		publiés disent jusqu'où va la grille, pas d'où elle part ; ce qui finit avant ce lundi n'y est pas. Demandée le
		jeudi, la grille garde ce qui a déjà été diffusé depuis lundi.

		Étant donné un plugin qui ajoute le mode d'envoi « Tiroir »
		Et la destination « agenda », du mode « tiroir »
		Et la publication « grille », déclenchée par la grille sur 7 jours, vers « agenda », avec le document « grille.html » : « {{ hour_grid() }} »
		Et la publication « liste », déclenchée par la grille sur 7 jours, vers « agenda », avec le document « liste.txt » : « {% for show in grid() %}{{ show.name }}{{ "\n" }}{% endfor %} »
		Et dans la grille, le spécial « Dimanche d'avant », le 2026-11-29 de 20:00 à 22:00
		Et dans la grille, le spécial « Concert de lundi », le 2026-11-30 de 20:00 à 22:00
		Et dans la grille, le spécial « Bal », le 2026-12-03 de 20:00 à 22:00
		Et dans la grille, le spécial « Fête du dimanche », le 2026-12-13 de 20:00 à 22:00
		Et dans la grille, le spécial « Trop loin », le 2026-12-14 de 20:00 à 22:00
		Quand Machin cast lit la grille, le 2026-12-03 à 08:00
		Alors le tiroir de « agenda » a bientôt « grille.html », qui contient :
			| extrait                                                |
			| <section class="semaine"><h2>Semaine du 30/11/2026</h2> |
			| <section class="semaine"><h2>Semaine du 07/12/2026</h2> |
			| <span class="summary p-name">Concert de lundi</span>   |
			| <span class="summary p-name">Bal</span>                |
			| <span class="summary p-name">Fête du dimanche</span>   |
		Et « grille.html » de « agenda » ne contient pas « Semaine du 14/12/2026 »
		Et « grille.html » de « agenda » ne contient pas « Trop loin »
		Et « grille.html » de « agenda » ne contient pas « Dimanche d'avant »
		Et le tiroir de « agenda » contient bientôt « liste.txt » :
			"""
			Concert de lundi
			Bal
			"""

	Scénario: Une semaine qui commence le dimanche : la grille part du dimanche, et la grille horaire va jusqu'au samedi
		https://github.com/dascritch/machincast/issues/762 : le premier jour de la semaine réglé, [grid] first_day.

		Étant donné la semaine commence le dimanche
		Et un plugin qui ajoute le mode d'envoi « Tiroir »
		Et la destination « agenda », du mode « tiroir »
		Et la publication « grille », déclenchée par la grille sur 7 jours, vers « agenda », avec le document « grille.html » : « {{ hour_grid() }} »
		Et la publication « liste », déclenchée par la grille sur 7 jours, vers « agenda », avec le document « liste.txt » : « {% for show in grid() %}{{ show.name }}{{ "\n" }}{% endfor %} »
		Et dans la grille, le spécial « Samedi d'avant », le 2026-11-28 de 20:00 à 22:00
		Et dans la grille, le spécial « Dimanche », le 2026-11-29 de 20:00 à 22:00
		Et dans la grille, le spécial « Bal », le 2026-12-03 de 20:00 à 22:00
		Et dans la grille, le spécial « Samedi suivant », le 2026-12-12 de 20:00 à 22:00
		Et dans la grille, le spécial « Dimanche suivant », le 2026-12-13 de 20:00 à 22:00
		Quand Machin cast lit la grille, le 2026-12-03 à 08:00
		Alors le tiroir de « agenda » a bientôt « grille.html », qui contient :
			| extrait                                                 |
			| <section class="semaine"><h2>Semaine du 29/11/2026</h2> |
			| <section class="semaine"><h2>Semaine du 06/12/2026</h2> |
			| <span class="summary p-name">Dimanche</span>            |
			| <span class="summary p-name">Samedi suivant</span>      |
		Et « grille.html » de « agenda » ne contient pas « Samedi d'avant »
		Et « grille.html » de « agenda » ne contient pas « Dimanche suivant »
		Et le tiroir de « agenda » contient bientôt « liste.txt » :
			"""
			Dimanche
			Bal
			"""

	Scénario: Un jour qui commence à 4 h : la grille horaire part de 04:00, et une émission de 2 h est dans la colonne de la veille
		https://github.com/dascritch/machincast/issues/817 : l'heure où commence un jour du calendrier, [grid] day_start.

		Étant donné un jour du calendrier commence à 4 h
		Et un plugin qui ajoute le mode d'envoi « Tiroir »
		Et la destination « agenda », du mode « tiroir »
		Et la publication « grille », déclenchée par la grille sur 7 jours, vers « agenda », avec le document « grille.html » : « {{ hour_grid() }} »
		Et dans la grille, le spécial « Aurore », le 2026-12-07 de 02:00 à 03:00
		Quand Machin cast lit la grille, le 2026-12-03 à 08:00
		Alors le tiroir de « agenda » a bientôt « grille.html », qui contient :
			| extrait                                                                   |
			| y="0.0000%" dominant-baseline="hanging" text-anchor="end">04:00</text>    |
			| <svg class="bloc special" x="0.0000%" y="91.6667%"                       |
			| <section class="semaine"><h2>Semaine du 30/11/2026</h2>                   |

	Scénario: Un jour qui commence à 4 h : à 2 h 30 le lundi, la semaine en cours est encore celle qui s'achève
		https://github.com/dascritch/machincast/issues/817

		Étant donné un jour du calendrier commence à 4 h
		Et un plugin qui ajoute le mode d'envoi « Tiroir »
		Et la destination « agenda », du mode « tiroir »
		Et la publication « grille », déclenchée par la grille sur 7 jours, vers « agenda », avec le document « grille.html » : « {{ hour_grid() }} »
		Et dans la grille, le spécial « Veille », le 2026-12-06 de 20:00 à 22:00
		Quand Machin cast lit la grille, le 2026-12-07 à 02:30
		Alors le tiroir de « agenda » a bientôt « grille.html », qui contient :
			| extrait                                                 |
			| <section class="semaine"><h2>Semaine du 30/11/2026</h2> |
			| <span class="summary p-name">Veille</span>              |

	Scénario: Dans la grille horaire, le bloc d'une émission mène à l'adresse que donne un champ de ses métadonnées
		https://github.com/dascritch/machincast/issues/761 : hour_grid(link="site") ; seule une adresse http:// ou
		https:// fait du bloc entier un lien, au nom de l'émission ; une autre valeur est ignorée, sans erreur. Dans un bloc
		qui est un lien, les métadonnées s'écrivent en texte : un lien n'en contient pas d'autre.

		Étant donné un plugin qui ajoute le mode d'envoi « Tiroir »
		Et la destination « agenda », du mode « tiroir »
		Et la publication « grille », déclenchée par la grille, vers « agenda », avec le document « grille.html » : « {{ hour_grid("site", link="site") }} »
		Et dans la grille, le spécial « Concert », le 2026-12-03 de 20:00 à 22:00
		Et dans la grille, le spécial « Bal », le 2026-12-04 de 20:00 à 22:00
		Et dans la grille, le spécial « Fête », le 2026-12-05 de 20:00 à 22:00
		Et un plugin qui donne le champ de métadonnées « site » :
			| événement | valeur                        |
			| Concert   | https://radio.example/concert |
			| Bal       | radio.example/bal             |
		Quand Machin cast lit la grille, le 2026-12-01 à 08:00
		Alors le tiroir de « agenda » a bientôt « grille.html », qui contient :
			| extrait                                                                     |
			| <a class="lien" href="https://radio.example/concert" aria-label="Concert"> |
			| <div class="details">https://radio.example/concert</div>                    |
			| <div class="details">radio.example/bal</div>                                |
			| <span class="summary p-name">Fête</span>                                    |
		Et « grille.html » de « agenda » contient 1 fois « <a class="lien" »
		Et « grille.html » de « agenda » ne contient pas « href="radio.example/bal" »

	Scénario: Dans la grille horaire, un bloc ne dit que son nom, sauf avec hour_grid(details=True)
		https://github.com/dascritch/machincast/issues/717

		Étant donné l'antenne d'exemple
		Quand le template est rendu :
			"""
			{{ "p-category" in hour_grid() }} {{ "p-category" in hour_grid(details=True) }}
			"""
		Alors le document est :
			"""
			False True
			"""

	Scénario: L'antenne d'exemple donne aux événements les valeurs de la radio des métadonnées
		https://github.com/dascritch/machincast/issues/649 : pour essayer un modèle avant l'antenne.

		Étant donné un plugin qui donne à la radio le podcast « https://radio.example/podcasts »
		Et l'antenne d'exemple
		Quand le template est rendu :
			"""
			{{ event(0).metadata.podcast }} {{ grid()[0].metadata.podcast }}
			"""
		Alors le document est :
			"""
			https://radio.example/podcasts https://radio.example/podcasts
			"""

	Scénario: Une publication de la grille peut signaler les rediffusions, que les modèles écrivent
		https://github.com/dascritch/machincast/issues/664 : show.rerun, le début de la session rejouée.

		Étant donné un plugin qui ajoute le mode d'envoi « Tiroir »
		Et la destination « agenda », du mode « tiroir »
		Et la publication « signalee », déclenchée par la grille, qui signale les rediffusions, vers « agenda », avec le document « signalee.txt » : « {% for show in grid() %}{{ show.name }} {{ show.start | date }}{% if show.rerun %} (rediffusion du {{ show.rerun | short_date }}){% endif %}{{ "\n" }}{% endfor %} »
		Et la publication « muette », déclenchée par la grille sur 3 jours, vers « agenda », avec le document « muette.txt » : « {% for show in grid() %}{{ show.name }} {{ show.start | date }}{% if show.rerun %} (rediffusion du {{ show.rerun | short_date }}){% endif %}{{ "\n" }}{% endfor %} »
		Et dans la grille, l'émission « Matinale », au nom public « La matinale », chaque jour de 07:00 à 09:00, depuis le 2026-12-01
		Et dans la grille, le spécial « Rediffusion », le 2026-12-02 de 20:00 à 22:00
		Et un plugin qui fait rejouer à « Rediffusion » la session de « Matinale » de la veille
		Quand Machin cast lit la grille, le 2026-12-01 à 08:00
		Alors le tiroir de « agenda » contient bientôt « muette.txt » :
			"""
			La matinale 2026-12-01
			La matinale 2026-12-02
			La matinale 2026-12-02
			La matinale 2026-12-03
			"""
		Et le document « signalee.txt » du tiroir de « agenda » contient la ligne « La matinale 2026-12-02 (rediffusion du 01/12/2026) »

	Scénario: Une publication de la grille ne part pas aux changements de titre, ni une publication de l'antenne quand la grille se relit
		Étant donné la destination « site », en HTTP, à l'adresse « /site/{filename} »
		Et la publication « antenne », vers « site », avec le document « titre.txt » : « {{ title(0).name }} »
		Et la publication « grille », déclenchée par la grille, vers « site », avec le document « grille.txt » : « {{ grid() | length }} »
		Et l'antenne :
			| quoi  | rang | nom  | début | fin |
			| title | 0    | Café |       |     |
		Quand Machin cast annonce un nouveau titre
		Alors le serveur a reçu « /site/titre.txt » : « Café »
		Quand Machin cast lit la grille, le 2026-12-01 à 08:00
		Alors le serveur a reçu « /site/grille.txt » : « 0 »
		Et le serveur a reçu 2 demandes

	# ─── Fenêtre du plugin ──────────────────────────────────

	Scénario: La fenêtre crée une destination, ses secrets enregistrés chiffrés, jamais réaffichés
		Quand la fenêtre du plugin s'ouvre
		Et je crée la destination « rds_fm »
		Et je règle la destination :
			| champ            | valeur                      |
			| Adresse          | https://rds.example/push    |
			| Authentification | Identifiant et mot de passe |
			| Identifiant      | radio                       |
			| Mot de passe     | secret                      |
		Et j'enregistre la destination
		Alors la destination « rds_fm » est enregistrée, à l'adresse « https://rds.example/push », avec le secret « password » = « secret »
		Quand la fenêtre du plugin s'ouvre
		Et je choisis la destination « rds_fm »
		Alors le champ « Mot de passe » est vide, et dit « enregistré, laisser vide pour le garder »

	Scénario: « Enregistrer » d'une destination est grisé tant qu'un champ n'a pas changé, et le redevient une fois enregistré
		https://github.com/dascritch/machincast/issues/959
		Quand la fenêtre du plugin s'ouvre
		Et je crée la destination « rds_fm »
		Alors le bouton « Enregistrer » de la destination est disponible
		Quand j'enregistre la destination
		Alors le bouton « Enregistrer » de la destination est grisé
		Quand je règle la destination :
			| champ   | valeur                   |
			| Adresse | https://rds.example/push |
		Alors le bouton « Enregistrer » de la destination est disponible
		Quand j'enregistre la destination
		Et je choisis la destination « rds_fm »
		Alors le bouton « Enregistrer » de la destination est grisé

	Scénario: Les alertes viennent d'abord, puis les destinations, puis les publications
		Quand la fenêtre du plugin s'ouvre
		Alors les onglets de la fenêtre sont « Alertes », « Destinations », « Publications »

	Plan du scénario: Rien ne se règle avant d'avoir créé ou choisi une destination, ou une publication
		Quand la fenêtre du plugin s'ouvre
		Alors l'onglet « <onglet> » cache son formulaire, et dit « <phrase> »
		Et un trait vertical y sépare la liste de la phrase
		Quand je crée la <genre> « site »
		Alors l'onglet « <onglet> » montre son formulaire
		Et un trait vertical y sépare la liste du formulaire

		Exemples:
			| onglet       | genre       | phrase                                                                                       |
			| Destinations | destination | Créez une destination par « ➕ Nouvelle destination… », ou choisissez-en une, pour la régler. |
			| Publications | publication | Créez une publication par « ➕ Nouvelle publication… », ou choisissez-en une, pour la régler. |

	Scénario: Les boutons disent par leur signe s'ils ajoutent, retirent ou suppriment
		Quand la fenêtre du plugin s'ouvre
		Alors la fenêtre a les boutons :
			| new_destination    | ➕ Nouvelle destination… |
			| delete_destination | ❌ Supprimer             |
			| new_publication    | ➕ Nouvelle publication… |
			| delete_publication | ❌ Supprimer             |
			| add_document       | ➕ Ajouter un document…  |
			| remove_document    | ➖ Retirer le document   |

	Plan du scénario: Abandonner la saisie d'un nom ne crée rien, et le bouton dit ce qu'il annule
		Quand la fenêtre du plugin s'ouvre
		Et je crée la publication « site »
		Et j'appuie sur « <bouton> », puis j'abandonne la saisie par « <abandon> »
		Alors la fenêtre n'a que la publication « site », et son document « onair.xml »

		Exemples:
			| bouton                   | abandon             |
			| ➕ Nouvelle destination… | Annuler la création |
			| ➕ Nouvelle publication… | Annuler la création |
			| ➕ Ajouter un document…  | Annuler l'ajout     |

	Scénario: Supprimer une destination demande confirmation, et dit les publications qui lui envoient
		Étant donné la destination « site », en HTTP, à l'adresse « /site/{filename} »
		Et la destination « dab », en HTTP, à l'adresse « /dab/{filename} »
		Et la publication « emission », vers « site », « dab », avec le document « emission.txt » : « x »
		Et la publication « titre », vers « site », avec le document « titre.txt » : « x »
		Quand la fenêtre du plugin s'ouvre
		Et je choisis la destination « site »
		Et je supprime la destination choisie, sans confirmer
		Alors la question posée est :
			"""
			Supprimer la destination « site » ?
			Elle ne recevra plus rien, même un envoi qui attend.
			Publications qui lui envoient leurs documents : emission, titre.
			"""
		Et les destinations enregistrées sont « dab », « site »
		Quand je supprime la destination choisie, en confirmant
		Alors les destinations enregistrées sont « dab »

	Scénario: Une destination sans publication se supprime de même, sans rien lister
		Étant donné la destination « site », en HTTP, à l'adresse « /site/{filename} »
		Quand la fenêtre du plugin s'ouvre
		Et je supprime la destination choisie, sans confirmer
		Alors la question posée est :
			"""
			Supprimer la destination « site » ?
			Elle ne recevra plus rien, même un envoi qui attend.
			"""

	Scénario: Supprimer une publication demande confirmation
		Étant donné la destination « site », en HTTP, à l'adresse « /site/{filename} »
		Et la publication « titre », vers « site », avec le document « titre.txt » : « x »
		Quand la fenêtre du plugin s'ouvre
		Et je supprime la publication choisie, sans confirmer
		Alors la question posée est :
			"""
			Supprimer la publication « titre » ?
			Ses documents et leurs templates sont supprimés avec elle, et ne partent plus.
			"""
		Et les publications enregistrées sont « titre »
		Quand je supprime la publication choisie, en confirmant
		Alors aucune publication n'est enregistrée

	Scénario: Une destination a le nom que l'équipe lui donne, sa clé en base en est tirée
		Quand la fenêtre du plugin s'ouvre
		Et je crée la destination « Site web »
		Et j'enregistre la destination
		Alors la destination « site_web » est enregistrée, sous le nom « Site web »
		Et la liste des destinations montre « Site web »
		Quand je crée la publication « emission »
		Alors la publication propose de cocher « Site web »

	Plan du scénario: Une destination ne montre que les champs utiles à son mode d'envoi et à son authentification
		Quand la fenêtre du plugin s'ouvre
		Et je crée la destination « site »
		Et je règle la destination :
			| champ            | valeur             |
			| Mode d'envoi     | <mode>             |
			| Authentification | <authentification> |
		Alors la destination montre les champs « <champs> »

		Exemples:
			| mode        | authentification            | champs                                                                                                                       |
			| HTTP        | Aucune                      | Mode d'envoi, Adresse, Méthode, Authentification, Tentatives, Attente entre les tentatives                                   |
			| HTTP        | Identifiant et mot de passe | Mode d'envoi, Adresse, Méthode, Authentification, Identifiant, Mot de passe, Tentatives, Attente entre les tentatives        |
			| HTTP        | Jeton                       | Mode d'envoi, Adresse, Méthode, Authentification, Jeton, Tentatives, Attente entre les tentatives                             |
			| HTTP        | En-têtes libres             | Mode d'envoi, Adresse, Méthode, Authentification, En-têtes, Tentatives, Attente entre les tentatives                          |

	Plan du scénario: Un document ne montre l'encodage que pour un template rendu en document
		Quand la fenêtre du plugin s'ouvre
		Et je crée la publication « emission »
		Et je règle le document : « Le template donne » vaut « <source> »
		Alors le document montre les champs « <champs> »

		Exemples:
			| source                                             | champs                                                       |
			| Le document                                        | Nom du fichier, Le template donne, Type de contenu, Encodage, Échappement, Template |
			| Le chemin d'un fichier du poste, envoyé tel quel   | Nom du fichier, Le template donne, Type de contenu, Template           |

	Scénario: Le jeu de caractères et l'échappement d'un document se règlent et s'enregistrent
		Quand la fenêtre du plugin s'ouvre
		Et je crée la publication « emission »
		Et je règle le document : « Encodage » vaut « UTF-16 avec BOM »
		Et je règle le document : « Échappement » vaut « Étendu »
		Et j'enregistre la publication
		Alors le document « onair.xml » de la publication « emission » est enregistrée, en « utf-16-bom », échappé « extended »

	Scénario: Un document sans réglage d'échappement est échappé au minimum
		Quand la fenêtre du plugin s'ouvre
		Et je crée la publication « emission »
		Alors le document montre l'échappement « Minimal » et l'encodage « UTF-8 »

	Scénario: La fenêtre crée une publication de plusieurs documents, vers une destination cochée
		Quand la fenêtre du plugin s'ouvre
		Et je crée la destination « site »
		Et j'enregistre la destination
		Et je crée la publication « emission »
		Et je coche la destination « site »
		Et j'ajoute le document « emission.json », au template « {"e": {{ event(0).name | json }}} »
		Et j'enregistre la publication
		Alors la publication « emission » est enregistrée, vers « site », avec les documents « onair.xml », « emission.json »

	Scénario: « Enregistrer » d'une publication est grisé tant qu'un champ n'a pas changé, et le redevient une fois enregistré
		https://github.com/dascritch/machincast/issues/959
		Quand la fenêtre du plugin s'ouvre
		Et je crée la destination « site »
		Et j'enregistre la destination
		Et je crée la publication « emission »
		Alors le bouton « Enregistrer » de la publication est disponible
		Quand je coche la destination « site »
		Et j'enregistre la publication
		Alors le bouton « Enregistrer » de la publication est grisé
		Quand j'ajoute le document « emission.json », au template « {"e": 1} »
		Alors le bouton « Enregistrer » de la publication est disponible
		Quand j'enregistre la publication
		Et je choisis le document « onair.xml » de la publication
		Alors le bouton « Enregistrer » de la publication est grisé

	Plan du scénario: Un document s'ajoute d'un modèle : l'antenne en XML, la grille en iCalendar ou en HTML
		Quand la fenêtre du plugin s'ouvre
		Et je crée la publication « grille »
		Et j'ajoute un document du modèle « <modèle> »
		Et je clique sur « Tester les documents »
		Alors le document ajouté est « <fichier> », de type « <type> »
		Et l'aperçu dit « <extrait> »

		Exemples:
			| modèle                 | fichier     | type                      | extrait                  |
			| Antenne, en XML        | onair.xml   | application/xml           | <event>La matinale</event> |
			| Grille, en iCalendar   | grille.ics  | text/calendar             | SUMMARY:La matinale      |
			| Grille, en HTML        | grille.html | text/html; charset=utf-8  | <td>La matinale</td>     |
			| Grille, en grille horaire (HTML) | grille_horaire.html | text/html; charset=utf-8 | <span class="summary p-name">La matinale</span> |

	Scénario: Signaler les rediffusions ne se règle que pour une publication de la grille, et s'enregistre
		Quand la fenêtre du plugin s'ouvre
		Et je crée la publication « grille »
		Alors la case « Signaler les rediffusions : « (rediffusion du 02/12/2026) » dans les modèles » est masquée
		Quand je règle le déclencheur « À chaque changement de la grille, et chaque heure »
		Et je coche « Signaler les rediffusions : « (rediffusion du 02/12/2026) » dans les modèles »
		Et j'enregistre la publication
		Alors la publication « grille » est enregistrée, et signale les rediffusions

	Plan du scénario: L'aperçu d'un modèle de la grille signale la rediffusion d'exemple, si la publication le demande
		Quand la fenêtre du plugin s'ouvre
		Et je crée la publication « grille »
		Et je règle le déclencheur « À chaque changement de la grille, et chaque heure »
		Et j'ajoute un document du modèle « Grille, en iCalendar »
		Et <case> « Signaler les rediffusions : « (rediffusion du 02/12/2026) » dans les modèles »
		Et je clique sur « Tester les documents »
		Alors l'aperçu <dit> « (rediffusion du »

		Exemples:
			| case       | dit       |
			| je coche   | dit       |
			| je décoche | ne dit pas |

	Scénario: Une publication se déclenche par l'antenne, ou par la grille, dont elle règle les jours publiés
		Quand la fenêtre du plugin s'ouvre
		Et je crée la publication « grille »
		Alors le champ « Grille publiée » est masqué
		Quand je règle le déclencheur « À chaque changement de la grille, et chaque heure »
		Alors le champ « Grille publiée » montre « 14 jours à venir, et la semaine en cours depuis lundi »
		Quand je règle la grille publiée sur 28 jours
		Et j'enregistre la publication
		Alors la publication « grille » est enregistrée, déclenchée par « grid », sur 28 jours

	Scénario: La grille en HTML a chaque ligne à la couleur de son émission
		Étant donné un plugin qui colore les émissions en « #8fd19e » et les spéciaux en « #f08c8c »
		Quand la fenêtre du plugin s'ouvre
		Et je crée la publication « grille »
		Et j'ajoute un document du modèle « Grille, en HTML »
		Et je clique sur « Tester les documents »
		Alors l'aperçu dit « <tr style="background-color: #8fd19e; color: #000000"><td> »

	Scénario: « Tester les documents » montre le document choisi, rendu d'une antenne d'exemple, ou l'erreur de son template
		Quand la fenêtre du plugin s'ouvre
		Et je crée la publication « emission »
		Et je règle le template du document : « <now>{{ event(0).name | xml }}</now> »
		Et je clique sur « Tester les documents »
		Alors l'aperçu montre « <now>La matinale</now> »
		Quand je règle le template du document : « {{ event(0).name »
		Et je clique sur « Tester les documents »
		Alors l'aperçu dit « onair.xml: ligne 1 »

	Scénario: « Tester l'envoi » envoie les documents d'exemple à chaque destination cochée, et dit chaque réponse
		Quand la fenêtre du plugin s'ouvre
		Et je crée la destination « site », à l'adresse du serveur HTTP « /site/{filename} »
		Et je crée la publication « emission »
		Et je coche la destination « site »
		Et je règle le template du document : « {{ event(0).name }} »
		Et je clique sur « Tester l'envoi »
		Alors le résultat dit bientôt « “site”: Envoyé : HTTP 200 »
		Et le serveur a reçu « /site/onair.xml » : « La matinale »

	Scénario: « Tester l'envoi » montre le document tel qu'il est parti, ou pourquoi rien n'est parti
		Quand la fenêtre du plugin s'ouvre
		Et je crée la destination « site », à l'adresse du serveur HTTP « /site/{filename} »
		Et je crée la publication « emission »
		Et je coche la destination « site »
		Et je règle le template du document : « {{ event(0).name }} »
		Et je clique sur « Tester l'envoi »
		Alors le résultat dit bientôt « “site”: Envoyé : HTTP 200 »
		Et l'aperçu montre « La matinale »
		Quand je règle le template du document : « {{ event(0).name »
		Et je clique sur « Tester l'envoi »
		Alors le résultat dit bientôt « Non envoyé : onair.xml: ligne 1 »
		Et le serveur a reçu 1 demandes

	Scénario: Sans Machin cast, un essai ne part pas de l'interface, et la fenêtre dit pourquoi
		(https://github.com/dascritch/machincast/issues/1153)

		Étant donné Machin cast ne tourne pas
		Quand la fenêtre du plugin s'ouvre
		Et je crée la destination « site », à l'adresse du serveur HTTP « /site/{filename} »
		Et je clique sur « Tester la destination »
		Alors le résultat dit bientôt « Non envoyé : Machin cast ne tourne pas »
		Et le serveur a reçu 0 demandes

	Scénario: « Refaire l'envoi » envoie les documents de l'antenne du moment
		Étant donné l'antenne :
			| quoi  | rang | nom         | début | fin |
			| event | 0    | La matinale |       |     |
			| title | 0    | Café        |       |     |
		Quand la fenêtre du plugin s'ouvre
		Et je crée la destination « site », à l'adresse du serveur HTTP « /site/{filename} »
		Et je crée la publication « emission »
		Et je coche la destination « site »
		Et je règle le template du document : « {{ event(0).name }} – {{ title(0).name }} »
		Et je clique sur « Refaire l'envoi »
		Alors le résultat dit bientôt « “site”: Envoyé : HTTP 200 »
		Et le serveur a reçu « /site/onair.xml » : « La matinale – Café »

	Scénario: Sans clé des secrets, la fenêtre refuse un mot de passe, et dit comment créer la clé
		Étant donné aucune clé des secrets
		Quand la fenêtre du plugin s'ouvre
		Et je crée la destination « rds_fm »
		Et je règle la destination :
			| champ            | valeur |
			| Authentification | Jeton  |
			| Jeton            | jeton  |
		Et j'enregistre la destination
		Alors le résultat dit « parameters.key »
		Et la portée « push_destination » n'a aucun paramètre

	# ─── Modes d'envoi (https://github.com/dascritch/machincast/issues/1138) ───

	Scénario: Un plugin ajoute un mode d'envoi, ses champs et ses secrets, sans que « push » les connaisse
		Étant donné un plugin qui ajoute le mode d'envoi « Pigeon », au champ « Volière » et au secret « Bague »
		Quand la fenêtre du plugin s'ouvre
		Et je crée la destination « site »
		Et je règle la destination :
			| champ        | valeur |
			| Mode d'envoi | Pigeon |
			| Volière      | nord   |
			| Bague        | 42     |
		Alors la destination montre les champs « Mode d'envoi, Volière, Bague, Tentatives, Attente entre les tentatives »
		Quand j'enregistre la destination
		Alors la destination « site » garde le mode « pigeon », le réglage « voliere » = « nord » et le secret « bague » = « 42 »
		Quand je clique sur « Tester la destination »
		Alors le résultat dit bientôt « “site”: Envoyé : pigeon 42, volière nord, 1 document. Il est rentré. »

	Scénario: Les envois de l'antenne partent par le mode d'envoi du plugin
		Étant donné un plugin qui ajoute le mode d'envoi « Pigeon », au champ « Volière » et au secret « Bague »
		Et la destination « site », du mode « pigeon », au réglage « voliere » = « nord » et au secret « bague » = « 42 »
		Et la publication « antenne », vers « site », avec le document « titre.txt » : « {{ title(0).name }} »
		Et l'antenne :
			| quoi  | rang | nom  | début | fin |
			| title | 0    | Café |       |     |
		Quand Machin cast annonce un nouveau titre
		Alors le pigeon 42 emporte bientôt « titre.txt » : « Café »
		Et le log n'a aucun incident

	Scénario: Un nom de fichier que le mode d'envoi refuse ne s'enregistre pas
		Étant donné un plugin qui ajoute le mode d'envoi « Pigeon », au champ « Volière » et au secret « Bague »
		Et la destination « site », du mode « pigeon », au réglage « voliere » = « nord » et au secret « bague » = « 42 »
		Quand la fenêtre du plugin s'ouvre
		Et je crée la publication « emission »
		Et je coche la destination « site »
		Et j'ajoute le document « affiche.jpg », au template « x »
		Et j'enregistre la publication
		Alors le résultat dit « affiche.jpg est trop lourd pour un pigeon »
		Et la portée « push_publication » n'a aucun paramètre

	Scénario: Sans le plugin de son mode d'envoi, une destination n'envoie rien et le dit
		Étant donné la destination « site », du mode « pigeon », au réglage « voliere » = « nord » et au secret « bague » = « 42 »
		Et la publication « antenne », vers « site », avec le document « titre.txt » : « {{ title(0).name }} »
		Et l'antenne :
			| quoi  | rang | nom  | début | fin |
			| title | 0    | Café |       |     |
		Quand Machin cast annonce un nouveau titre
		Alors le log a 1 incident « push failed » : « “site”: antenne: le plugin du mode d'envoi « pigeon » n'est pas activé »
		Et le plugin signale « site : le plugin du mode d'envoi « pigeon » n'est pas activé » dans le menu « Plugins »

	Scénario: Sans le plugin de son mode d'envoi, une destination enregistrée ne perd ni ses réglages ni ses secrets
		Étant donné la destination « site », du mode « pigeon », au réglage « voliere » = « nord » et au secret « bague » = « 42 »
		Quand la fenêtre du plugin s'ouvre
		Et je choisis la destination « site »
		Alors le mode d'envoi montré est « pigeon (plugin non activé) »
		Quand je règle la destination :
			| champ | valeur   |
			| Nom   | Site web |
		Et j'enregistre la destination
		Alors la destination « site » est enregistrée, sous le nom « Site web »
		Et la destination « site » garde le mode « pigeon », le réglage « voliere » = « nord » et le secret « bague » = « 42 »

	Scénario: Un mode déclare ses champs, rangés sous son nom, sans se mêler à ceux d'un autre
		(https://github.com/dascritch/machincast/issues/1152)

		Étant donné un plugin qui ajoute le mode d'envoi « Crieur »
		Et la clé des secrets « clé »
		Quand la fenêtre du plugin s'ouvre
		Et je crée la destination « place »
		Et je règle la destination :
			| champ        | valeur      |
			| Mode d'envoi | Crieur      |
			| Place        | du marché   |
			| Voix         | Grave       |
			| Cloche       | oui         |
			| Au plus un message par | 45 |
			| Mot de passe | sésame      |
		Alors la destination montre les champs « Mode d'envoi, Place, Voix, Cloche, Au plus un message par, Mot de passe, Tentatives, Attente entre les tentatives »
		Quand j'enregistre la destination
		Alors la destination « place » garde sous « crieur » les réglages {"place": "du marché", "voice": "low", "bell": true, "gap": 45} et les secrets {"password": "sésame"}
		Et la destination « place » n'a aucun réglage d'un autre mode

	Scénario: Un secret laissé vide garde celui qui est enregistré, et ne se réaffiche pas
		Étant donné un plugin qui ajoute le mode d'envoi « Crieur »
		Et la clé des secrets « clé »
		Et la destination « place », du mode « crieur »
		Quand la fenêtre du plugin s'ouvre
		Alors le champ secret « Mot de passe » est vide, et dit « enregistré, laisser vide pour le garder »
		Quand je règle la destination :
			| champ | valeur   |
			| Place | de l'église |
		Et j'enregistre la destination
		Alors la destination « place » garde sous « crieur » les réglages {"place": "de l'église", "voice": "high", "bell": false, "gap": 0} et les secrets {"password": "sésame"}

	# ─── Messages (https://github.com/dascritch/machincast/issues/1152) ───

	Scénario: Un message ne part pas au démarrage de Machin cast, seulement quand son contenu change
		Un fichier renvoyé remplace le même ; un message renvoyé se lirait deux fois.

		Étant donné un plugin qui ajoute le mode d'envoi « Crieur »
		Et la destination « place », du mode « crieur »
		Et la publication « annonce », vers « place », avec le document « message.txt » : « En ce moment : {{ event(0).name }} »
		Quand l'événement « La matinale » passe à l'antenne
		Alors rien n'est crié
		Quand l'événement « Le journal » passe à l'antenne
		Alors le crieur a crié bientôt « En ce moment : Le journal »
		Quand l'événement « Le journal » passe à l'antenne
		Alors le crieur a crié 1 fois

	Scénario: Une destination modifiée ne fait pas répéter un message
		Étant donné un plugin qui ajoute le mode d'envoi « Crieur »
		Et la destination « place », du mode « crieur »
		Et la publication « annonce », vers « place », avec le document « message.txt » : « {{ event(0).name }} »
		Quand l'événement « La matinale » passe à l'antenne
		Et l'événement « Le journal » passe à l'antenne
		Et le crieur a crié bientôt « Le journal »
		Et la destination « place », du mode « crieur », change de place
		Et l'événement « Le journal » passe à l'antenne
		Alors le crieur a crié 1 fois

	Scénario: Un message part avec tous ses documents, même si un seul a changé
		Étant donné un plugin qui ajoute le mode d'envoi « Crieur »
		Et la destination « place », du mode « crieur »
		Et la publication « annonce », vers « place », avec les documents :
			| fichier     | template             |
			| entete.txt  | Radio de test        |
			| message.txt | {{ event(0).name }}  |
		Quand l'événement « La matinale » passe à l'antenne
		Et l'événement « Le journal » passe à l'antenne
		Alors le crieur a crié bientôt « Radio de test / Le journal »

	Scénario: Un message qui n'a pas pu partir n'est pas crié plus tard, quand il est faux
		Étant donné un plugin qui ajoute le mode d'envoi « Crieur »
		Et la destination « place », du mode « crieur »
		Et la publication « annonce », vers « place », avec le document « message.txt » : « {{ event(0).name }} »
		Et le crieur est aphone
		Quand l'événement « La matinale » passe à l'antenne
		Et l'événement « Le journal » passe à l'antenne
		Alors le log a 1 incident « push failed » : « “place”: annonce: aphone »
		Quand le crieur retrouve sa voix
		Et l'événement « Le journal » passe à l'antenne
		Alors rien n'est crié
		Quand l'événement « Concert » passe à l'antenne
		Alors le crieur a crié bientôt « Concert »

	Scénario: Un message dont un document ne se rend pas ne part pas incomplet
		Étant donné un plugin qui ajoute le mode d'envoi « Crieur »
		Et la destination « place », du mode « crieur »
		Et la publication « annonce », vers « place », avec les documents :
			| fichier     | template             |
			| message.txt | {{ event(0).name }}  |
			| suite.txt   | {{ rien }}           |
		Quand l'événement « La matinale » passe à l'antenne
		Et l'événement « Le journal » passe à l'antenne
		Alors rien n'est crié

	Scénario: Le modèle de message dit l'émission et ses heures
		Quand la fenêtre du plugin s'ouvre
		Et je crée la publication « annonce »
		Et j'ajoute un document du modèle « Émission à l'antenne, en message »
		Et je clique sur « Tester les documents »
		Alors l'aperçu montre « 📻 La matinale, 08:00 → 09:00 »

	Scénario: Un template vide ne publie rien, sans incident
		Il sert à ne pas annoncer un événement, comme le fil musical.

		Étant donné un plugin qui ajoute le mode d'envoi « Crieur »
		Et la destination « place », du mode « crieur »
		Et la publication « annonce », vers « place », avec le document « message.txt » : « {% if event(0).name != "Nuit" %}{{ event(0).name }}{% endif %} »
		Quand l'événement « La matinale » passe à l'antenne
		Et l'événement « Nuit » passe à l'antenne
		Alors rien n'est crié
		Et le log n'a aucun incident

	Scénario: Au plus un message par intervalle : ceux d'entre-temps ne partent pas
		Étant donné un plugin qui ajoute le mode d'envoi « Crieur »
		Et la destination « place », du mode « crieur », au plus un message par 60 minutes
		Et la publication « annonce », vers « place », avec le document « message.txt » : « {{ event(0).name }} »
		Quand l'événement « La matinale » passe à l'antenne
		Et l'événement « Le journal » passe à l'antenne
		Alors le crieur a crié bientôt « Le journal »
		Quand 59 minutes passent pour le crieur
		Et l'événement « Concert » passe à l'antenne
		Alors le crieur a crié 1 fois
		Quand 1 minutes passent pour le crieur
		Et l'événement « La nuit » passe à l'antenne
		Alors le crieur a crié bientôt « La nuit »
		Et le crieur a crié 2 fois

	Scénario: Une image part avec sa description, le document texte du même nom
		Étant donné un plugin qui ajoute le mode d'envoi « Crieur »
		Quand la destination « place », du mode « crieur », reçoit les documents :
			| fichier      | contenu                  |
			| message.txt  | En ce moment             |
			| affiche.jpg  | image                    |
			| affiche.txt  | Deux micros sur un bureau |
		Alors le crieur a crié « En ce moment », avec l'image « affiche.jpg » : « Deux micros sur un bureau »

	Scénario: Un essai vérifie le compte, sans rien publier
		Étant donné un plugin qui ajoute le mode d'envoi « Crieur »
		Et la destination « place », du mode « crieur »
		Et la publication « annonce », vers « place », avec le document « message.txt » : « {{ event(0).name }} »
		Quand la fenêtre du plugin s'ouvre
		Et je clique sur « Tester la destination »
		Alors le résultat dit bientôt « “place”: Envoyé : crieur assermenté ; un essai ne publie rien »
		Quand je clique sur « Tester l'envoi »
		Alors le résultat dit bientôt « “place”: Envoyé : crieur assermenté ; un essai ne publie rien »
		Et rien n'est crié

	Scénario: Un document qu'un message ne peut porter ne s'enregistre pas
		Étant donné un plugin qui ajoute le mode d'envoi « Crieur »
		Et la destination « place », du mode « crieur »
		Quand la fenêtre du plugin s'ouvre
		Et je crée la publication « emission »
		Et je coche la destination « place »
		Et j'enregistre la publication
		Alors le résultat dit « « place » publie des textes, en .txt, et des images, en .jpg, .jpeg, .png ou .webp : onair.xml »

	Scénario: Un changement de titre sans base joignable n'envoie rien, et n'arrête pas les suivants
		Étant donné la destination « site », en HTTP, à l'adresse « /site/{filename} »
		Et la publication « antenne », vers « site », avec le document « titre.txt » : « {{ title(0).name }} »
		Et l'antenne :
			| quoi  | rang | nom  | début | fin |
			| title | 0    | Café |       |     |
		Et une base injoignable
		Quand Machin cast annonce un nouveau titre
		Alors le journal dit, en une ligne, « push : l'antenne n'a pu être lue : connexion refusée »
		Quand la base répond de nouveau
		Et Machin cast annonce un nouveau titre
		Alors le serveur a reçu « /site/titre.txt » : « Café »
		Et le serveur a reçu 1 demandes

	Scénario: Sans base, la fenêtre s'ouvre et le dit, et le plugin ne signale rien
		Étant donné une base injoignable
		Quand la fenêtre du plugin s'ouvre
		Alors le résultat dit « connexion refusée »
		Et le plugin ne signale rien dans le menu « Plugins »

	Scénario: Une base perdue avant d'enregistrer le dit, et la destination reste à enregistrer
		Quand la fenêtre du plugin s'ouvre
		Et je crée la destination « RDS »
		Et la base devient injoignable
		Et j'enregistre la destination
		Alors le résultat dit « La destination ne peut être enregistrée : connexion refusée »
		Quand la base répond de nouveau
		Et j'enregistre la destination
		Alors les destinations enregistrées sont « rds »

	Scénario: La fenêtre ne connaît aucun secret enregistré, même pour essayer la destination
		(https://github.com/dascritch/machincast/issues/1153)

		Étant donné la clé des secrets « une-cle-de-chiffrement-de-32-caracteres »
		Et la destination « site », en HTTP, à l'adresse « /site », de jeton « jeton-enregistré »
		Quand la fenêtre du plugin s'ouvre
		Alors « jeton-enregistré » n'est nulle part dans la fenêtre
		Et aucun secret n'a été déchiffré
		Quand je clique sur « Tester la destination »
		Alors le résultat dit bientôt « “site”: Envoyé : HTTP 200 »
		Et le serveur a reçu l'en-tête « Authorization » valant « Bearer jeton-enregistré »
		Et « jeton-enregistré » n'est dans aucun ordre de la fenêtre

	Scénario: Un secret tapé s'essaie avant d'être enregistré, avec ceux qui le sont déjà
		Étant donné la clé des secrets « une-cle-de-chiffrement-de-32-caracteres »
		Et la destination « site », en HTTP, à l'adresse « /site », de jeton « ancien »
		Quand la fenêtre du plugin s'ouvre
		Et je règle la destination :
			| champ | valeur  |
			| Jeton | nouveau |
		Et je clique sur « Tester la destination »
		Alors le résultat dit bientôt « “site”: Envoyé : HTTP 200 »
		Et le serveur a reçu l'en-tête « Authorization » valant « Bearer nouveau »

	Scénario: Un envoi ne déchiffre que les secrets de sa destination
		Étant donné la clé des secrets « une-cle-de-chiffrement-de-32-caracteres »
		Et la destination « site », en HTTP, à l'adresse « /site », de jeton « jeton »
		Et la destination « autre », en HTTP, à l'adresse « /autre », de jeton « autre-jeton »
		Et la publication « antenne », vers « site », avec le document « titre.txt » : « x »
		Quand Machin cast annonce un nouveau titre
		Alors le serveur a reçu « /site » : « x »
		Et seuls les secrets de « site » ont été déchiffrés

	Scénario: Changer seulement un secret fait renvoyer les documents
		Étant donné la clé des secrets « une-cle-de-chiffrement-de-32-caracteres »
		Et la destination « site », en HTTP, à l'adresse « /site », de jeton « ancien »
		Et la publication « antenne », vers « site », avec le document « titre.txt » : « x »
		Quand Machin cast annonce un nouveau titre
		Alors le serveur a reçu 1 demandes
		Quand le jeton de « site » devient « nouveau »
		Et Machin cast annonce un nouveau titre
		Alors le serveur a reçu 2 demandes

	Scénario: Un en-tête libre retiré emporte sa valeur
		Étant donné la clé des secrets « une-cle-de-chiffrement-de-32-caracteres »
		Quand la fenêtre du plugin s'ouvre
		Et je crée la destination « site »
		Et je règle la destination :
			| champ            | valeur          |
			| Authentification | En-têtes libres |
		Et je règle ses en-têtes « X-Cle: un » et « X-Autre: deux »
		Et j'enregistre la destination
		Et je règle ses en-têtes « X-Cle: » et « X-Nouveau: trois »
		Et j'enregistre la destination
		Alors les en-têtes secrets de « site » sont {"X-Cle": "un", "X-Nouveau": "trois"}

	Scénario: Une adresse qui contient un mot de passe ne s'enregistre pas
		Quand la fenêtre du plugin s'ouvre
		Et je crée la destination « site »
		Et je règle la destination :
			| champ   | valeur                              |
			| Adresse | https://radio:sésame@radio.example/ |
		Et j'enregistre la destination
		Alors le résultat dit « L'adresse contient un mot de passe, qui serait enregistré en clair »
		Et la portée « push_destination » n'a aucun paramètre

	Scénario: Une autre clé que celle des secrets ne les déchiffre pas, et la fenêtre le dit
		Étant donné la destination « site », en HTTP, à l'adresse « /site », de jeton « secret »
		Et la clé des secrets « une-autre-cle-de-chiffrement-de-32-car »
		Quand la fenêtre du plugin s'ouvre
		Alors le résultat dit « ne déchiffre pas les secrets de « push_destination » »

	Scénario: Une autre clé que celle des secrets n'envoie rien, et n'arrête pas les envois suivants
		Étant donné la destination « site », en HTTP, à l'adresse « /site », de jeton « secret »
		Et la publication « antenne », vers « site », avec le document « titre.txt » : « {{ title(0).name }} »
		Et la clé des secrets « une-autre-cle-de-chiffrement-de-32-car »
		Quand Machin cast annonce un nouveau titre
		Alors le log a un incident « push failed » de « site »
		Et le serveur a reçu 0 demandes

	Scénario: Un envoi qui attend part à sa destination connue, si la base ne répond plus
		https://github.com/dascritch/machincast/issues/788 : l'envoi ne dépend pas d'une relecture de la base.

		Étant donné la destination « site », en HTTP, à l'adresse « /site/{filename} », 2 tentatives
		Et la publication « antenne », vers « site », avec le document « titre.txt » : « {{ title(0).name }} »
		Et l'antenne :
			| quoi  | rang | nom  | début | fin |
			| title | 0    | Café |       |     |
		Et le serveur répond 503 à la première demande
		Et pendant l'attente d'une deuxième tentative, la base deviendra injoignable
		Quand Machin cast annonce un nouveau titre
		Alors la file de la destination a fini son envoi
		Et le serveur a reçu 2 demandes
