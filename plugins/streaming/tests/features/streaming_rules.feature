# language: fr
Fonctionnalité: Les règles de la diffusion en stream, sans base
	En tant que responsable technique,
	je veux envoyer le son de l'antenne, et ses informations publiques, à un relais Icecast,
	afin que les auditeurs écoutent la radio sur le relais, sans se connecter à la machine de diffusion.

	https://github.com/dascritch/machincast/issues/920 : l'envoi au relais, la fenêtre du plugin, ses fiches et le bandeau, sur
	des destinations en mémoire, vers un relais Icecast imité. streaming.feature les décrit, et montre le plugin dans
	MachinCast, sur la base de test.

	Contexte:
		Étant donné un relais Icecast imité, au mot de passe « hackme »

	# ─── L'envoi au relais ─────────────────────────────────

	Plan du scénario: Machin cast envoie l'antenne au relais, encodée dans le format de la destination
		Étant donné la destination « principal », <format>, en CBR à 128 kb/s, vers le point « /<point> » du relais
		Quand la diffusion démarre
		Alors le relais reçoit sur « /<point> » un flux « <type> », au compte « source », mot de passe « hackme »
		Et le flux reçu commence par <début>
		Quand la diffusion s'arrête
		Alors le relais n'a plus de source

		Exemples:
			| format     | point     | type            | début                        |
			| MP3        | radio.mp3 | audio/mpeg      | une trame MP3                |
			| Ogg Vorbis | radio.ogg | application/ogg | un en-tête Ogg Vorbis        |
			| AAC        | radio.aac | audio/aac       | une trame AAC ADTS           |

	Scénario: Le flux garde le débit de l'antenne, même quand Machin cast occupe Python
		Un morceau encodé recueilli par du Python dans le fil du son attendait le verrou global de Python : la capture
		prenait du retard, et le flux sautait des morceaux, haché. L'appsink les garde, et le fil de la destination vient
		les prendre.
		Étant donné la destination « principal », MP3, en CBR à 128 kb/s, vers le point « /radio.mp3 » du relais
		Et 4 fils Python qui occupent le processeur, comme un autre envoi chargé
		Quand la diffusion démarre
		Et le relais reçoit un flux sur « /radio.mp3 », dont je compte les octets pendant 5 secondes
		Alors il en a compté au moins 95 % de 5 secondes à 128 kb/s

	Plan du scénario: La capture, en direct, et l'encodage, qui ne l'est pas, sont deux pipelines
		https://github.com/dascritch/machincast/issues/811 : sous GStreamer 1.28 et PipeWire 1.6, un élément qui accumule
		les tampons dans le pipeline en direct, l'encodeur ou un découpage en morceaux, faisait perdre jusqu'à 50 % du son
		à la capture elle-même ; relié par proxysink et proxysrc, l'encodage reçoit tout. GStreamer 1.24 ne le fait pas :
		le scénario vérifie la séparation. Le flux encodé sort par un tube, sans Python.
		Étant donné la destination « principal », <format>, en CBR à 128 kb/s, vers le point « /<point> » du relais
		Quand l'encodage de la destination « principal » démarre
		Alors la capture passe par « audioconvert », « audioresample », « capsfilter », « proxysink », sans encodeur
		Et l'encodage, à part, passe par « proxysrc », « queue », « audioconvert », « <encodeur> », jusqu'à « fdsink »

		Exemples:
			| format     | point     | encodeur   |
			| MP3        | radio.mp3 | lamemp3enc |
			| Ogg Vorbis | radio.ogg | vorbisenc  |
			| AAC        | radio.aac | voaacenc   |

	Scénario: Chaque destination active a son flux ; une destination inactive n'en a pas
		Étant donné la destination « principal », MP3, en CBR à 128 kb/s, vers le point « /radio.mp3 » du relais
		Et la destination « mobile », AAC, en CBR à 48 kb/s, vers le point « /mobile.aac » du relais
		Et la destination « essai », Ogg Vorbis, inactive, vers le point « /essai.ogg » du relais
		Quand la diffusion démarre
		Alors le relais reçoit sur « /radio.mp3 » un flux « audio/mpeg », au compte « source », mot de passe « hackme »
		Et le relais reçoit sur « /mobile.aac » un flux « audio/aac », au compte « source », mot de passe « hackme »
		Et le relais ne reçoit rien sur « /essai.ogg »

	# ─── Les titres ────────────────────────────────────────

	Plan du scénario: En MP3 et en AAC, le titre du flux suit le texte public du sonore, par l'administration du relais
		Étant donné la destination « principal », <format>, en CBR à 128 kb/s, vers le point « /<point> » du relais
		Quand la diffusion démarre
		Et un sonore commence, au texte public « Daft Punk – Around the World »
		Alors le relais reçoit pour « /<point> » le titre « Daft Punk – Around the World », au compte « source », mot de passe « hackme »

		Exemples:
			| format | point     |
			| MP3    | radio.mp3 |
			| AAC    | radio.aac |

	Plan du scénario: Une destination MP3 ou AAC peut envoyer ses titres translittérés en ISO-8859-1
		https://github.com/dascritch/machincast/issues/813 : Icecast donne le titre d'un flux MP3 ou AAC aux auditeurs
		dans le jeu de caractères du point de montage, ISO-8859-1 par défaut, et y remplace « – » par « &#8211; ».
		Étant donné la destination « principal », <format>, en CBR à 128 kb/s, vers le point « /<point> » du relais, ses titres en ISO-8859-1
		Quand la diffusion démarre
		Et un sonore commence, au texte public « Daft Punk – Around the World »
		Alors le relais reçoit pour « /<point> » le titre « Daft Punk - Around the World », au compte « source », mot de passe « hackme »

		Exemples:
			| format | point     |
			| MP3    | radio.mp3 |
			| AAC    | radio.aac |

	Plan du scénario: La translittération en ISO-8859-1 garde ce qui y est, accents compris, et remplace le reste
		Quand le titre « <titre> » est translittéré en ISO-8859-1
		Alors il devient « <résultat> »

		Exemples:
			| titre                         | résultat                      |
			| Café « Noël » à l’été         | Café « Noël » à l'été         |
			| “Œuvre” … Łódź                | "OEuvre" ... Lódz             |
			| Dvořák – Symphonie n° 9       | Dvorák - Symphonie n° 9       |
			| 日本                          | ??                            |

	Scénario: En Ogg, le titre est dans le flux : chaque sonore commence un nouveau flux chaîné, sans demander l'administration du relais
		Étant donné la destination « principal », Ogg Vorbis, en VBR jusqu'à 160 kb/s, vers le point « /radio.ogg » du relais
		Quand la diffusion démarre
		Alors le relais reçoit sur « /radio.ogg » un flux « application/ogg », au compte « source », mot de passe « hackme »
		Quand un sonore commence, au texte public « Daft Punk – Around the World »
		Alors le flux reçu sur « /radio.ogg » a bientôt un nouveau flux Ogg Vorbis au titre « Daft Punk – Around the World »
		Et le relais n'a reçu aucune demande d'administration

	# ─── Les incidents ─────────────────────────────────────

	Scénario: Un relais qui refuse la source est un incident, noté une fois ; l'envoi reprend quand il l'accepte
		Étant donné la destination « principal », MP3, en CBR à 128 kb/s, vers le point « /radio.mp3 » du relais
		Et la destination « principal » se reconnecte jusqu'à 50 fois
		Et le relais refuse les sources, « 401 Unauthorized »
		Et un nouvel essai de la destination toutes les 0,2 seconde
		Quand la diffusion démarre
		Alors le log a bientôt l'incident « stream failed » : « « principal » : le relais refuse la source : 401 Unauthorized »
		Quand le relais accepte de nouveau les sources
		Alors le relais reçoit sur « /radio.mp3 » un flux « audio/mpeg », au compte « source », mot de passe « hackme »
		Et le log n'a qu'un incident « stream failed »

	Scénario: Une antenne sur une sortie ALSA, sans port de monitoring, ne part pas en stream, et le dit
		Étant donné la destination « principal », MP3, en CBR à 128 kb/s, vers le point « /radio.mp3 » du relais
		Et l'antenne sur la sortie ALSA
		Quand la diffusion démarre
		Alors le log a bientôt l'incident « stream failed » : « « principal » : Indisponible avec la sortie ALSA, qui n'a pas de port de monitoring. »
		Et le relais ne reçoit rien sur « /radio.mp3 »

	Scénario: Une destination changée dans la fenêtre du plugin est relue par Machin cast, sans relancer la diffusion
		Étant donné la destination « principal », MP3, en CBR à 128 kb/s, vers le point « /radio.mp3 » du relais
		Et une relecture des destinations toutes les 0,2 seconde
		Quand la diffusion démarre
		Alors le relais reçoit sur « /radio.mp3 » un flux « audio/mpeg », au compte « source », mot de passe « hackme »
		Quand la destination « principal » passe au point « /direct.mp3 »
		Alors le relais reçoit sur « /direct.mp3 » un flux « audio/mpeg », au compte « source », mot de passe « hackme »
		Et le relais n'a plus de source sur « /radio.mp3 »

	# ─── La fenêtre du plugin, dans Machin interface ───────
	# https://github.com/dascritch/machincast/issues/797 : chaque destination se règle dans sa fiche, plutôt que dans
	# le tableau ; la fiche propose de tester la connexion au relais avant d'enregistrer.

	Scénario: La fiche d'une nouvelle destination guide sa saisie
		Quand la fenêtre de la diffusion en stream s'ouvre
		Et j'ajoute une destination
		Alors la fiche propose le compte « source »
		Et l'adresse de la fiche attend « https://relais.example:8000/radio.mp3 »
		Et la fiche propose les formats « MP3 », « Ogg Vorbis », « AAC »
		Et la fiche propose les débits « 64 kb/s », « 80 kb/s », « 96 kb/s », « 112 kb/s », « 128 kb/s », « 160 kb/s », « 192 kb/s », « 224 kb/s », « 128 kb/s » choisi
		Et le nom public de la fiche attend « Par défaut : Radio de test »
		Et la case « Active » de la fiche est cochée
		Et le mot de passe de la fiche est masqué

	# ─── La reprise de la connexion (https://github.com/dascritch/machincast/issues/822) ───

	Scénario: Un relais qui refuse la source est retenté après le délai de la destination, jusqu'à son nombre maximum de tentatives, puis le flux renonce
		Étant donné la destination « principal », MP3, en CBR à 128 kb/s, vers le point « /radio.mp3 » du relais
		Et la destination « principal » se reconnecte jusqu'à 3 fois
		Et le relais refuse les sources, « 401 Unauthorized »
		Et un nouvel essai de la destination toutes les 0,2 seconde
		Quand la diffusion démarre
		Alors l'état du flux « principal » est bientôt « failed », à la tentative 3 sur 3
		Et le relais a refusé 3 sources
		Et le log a bientôt l'incident « stream failed » : « Impossible de se connecter au serveur de streaming pour principal : le relais refuse la source : 401 Unauthorized »
		Et le relais n'a pas refusé de source de plus après une demi-seconde

	Plan du scénario: Un relais en panne, <panne>, est retenté sans limite, et l'envoi reprend de lui-même
		https://github.com/dascritch/machincast/issues/1115 : le flux ne repartait qu'à la prochaine diffusion.

		Étant donné la destination « principal », MP3, en CBR à 128 kb/s, vers le point « /radio.mp3 » du relais
		Et la destination « principal » se reconnecte jusqu'à 2 fois
		Et le relais refuse les sources, « <réponse> »
		Et un nouvel essai de la destination toutes les 0,2 seconde
		Quand la diffusion démarre
		Alors le relais refuse encore au moins 5 sources
		Et le log n'a qu'un incident « stream failed »
		Quand le relais accepte de nouveau les sources
		Alors le relais reçoit sur « /radio.mp3 » un flux « audio/mpeg », au compte « source », mot de passe « hackme »
		Et l'état du flux « principal » est bientôt « live », à la tentative 0 sur 2

		Exemples:
			| panne            | réponse                 |
			| erreur 5xx       | 503 Service Unavailable |
			| sans réponse     | sans réponse            |

	Scénario: Après une panne, un relais qui refuse la source a droit à toutes ses tentatives
		Étant donné la destination « principal », MP3, en CBR à 128 kb/s, vers le point « /radio.mp3 » du relais
		Et la destination « principal » se reconnecte jusqu'à 3 fois
		Et le relais refuse les sources, « 503 Service Unavailable »
		Et un nouvel essai de la destination toutes les 0,2 seconde
		Quand la diffusion démarre
		Alors le relais refuse encore au moins 3 sources
		Quand le relais refuse désormais les sources, « 401 Unauthorized »
		Alors le relais refuse encore 3 sources, puis plus aucune
		Et le log a bientôt l'incident « stream failed » : « Impossible de se connecter au serveur de streaming pour principal : le relais refuse la source : 401 Unauthorized »

	Plan du scénario: Par défaut, <échec> attend <délai> secondes avant l'essai suivant
		Étant donné la destination « principal », MP3, en CBR à 128 kb/s, vers le point « /radio.mp3 » du relais
		Et le relais refuse les sources, « <réponse> »
		Et les délais de la destination
		Quand la diffusion démarre
		Alors le flux « principal » attend bientôt <délai> secondes avant l'essai suivant

		Exemples:
			| échec            | réponse                 | délai |
			| un refus         | 403 Forbidden           | 30    |
			| une erreur 5xx   | 500 Internal Server Error | 60  |
			| une coupure      | sans réponse            | 60    |

	Scénario: Un stream coupé en pleine diffusion se reconnecte aussitôt
		Étant donné la destination « principal », MP3, en CBR à 128 kb/s, vers le point « /radio.mp3 » du relais
		Et les délais de la destination
		Quand la diffusion démarre
		Alors l'état du flux « principal » est bientôt « live », à la tentative 0 sur 3
		Quand le relais coupe le flux « principal », en cours depuis 60 secondes
		Alors le relais reçoit bientôt une 2e source sur « /radio.mp3 »
		Et l'état du flux « principal » est bientôt « live », à la tentative 0 sur 3
		Et le log n'a qu'un incident « stream failed »

	Scénario: Un relais qui accepte puis coupe aussitôt n'est pas rappelé sans relâche
		Étant donné la destination « principal », MP3, en CBR à 128 kb/s, vers le point « /radio.mp3 » du relais
		Et les délais de la destination
		Quand la diffusion démarre
		Alors l'état du flux « principal » est bientôt « live », à la tentative 0 sur 3
		Quand le relais coupe le flux « principal », en cours depuis 50 secondes
		Alors le flux « principal » attend bientôt 60 secondes avant l'essai suivant

	Scénario: Plus aucun son capté, sans erreur : un incident le dit, et la capture repart
		https://github.com/dascritch/machincast/issues/1115 : le flux restait « en direct », sans rien envoyer.

		Étant donné la destination « principal », MP3, en CBR à 128 kb/s, vers le point « /radio.mp3 » du relais
		Et un nouvel essai de la destination toutes les 0,2 seconde
		Et un flux sans aucun son est en échec après une demi-seconde
		Quand la diffusion démarre
		Alors l'état du flux « principal » est bientôt « live », à la tentative 0 sur 3
		Quand la capture du son se bloque, sans erreur
		Alors le log a bientôt l'incident « stream failed » : « « principal » : plus aucun son capté depuis 0.5 secondes »
		Et l'état du flux « principal » est bientôt « live », à la tentative 0 sur 3
		Et le log n'a qu'un incident « stream failed »

	Scénario: Une capture qui perd du son est rouverte, sans couper les auditeurs
		https://github.com/dascritch/machincast/issues/1123 : sous PipeWire, une écoute de l'antenne qui
		se ferme peut faire perdre du son aux autres captures de sa carte ; le flux restait « en direct », haché.
		Étant donné la destination « principal », MP3, en CBR à 128 kb/s, vers le point « /radio.mp3 » du relais
		Et le débit de la capture se mesure sur une seconde
		Quand la diffusion démarre
		Alors l'état du flux « principal » est bientôt « live », à la tentative 0 sur 3
		Quand la capture en cours perd la moitié du son
		Alors une autre capture prend bientôt sa place, et une seule
		Et le flux « principal » garde sa connexion au relais
		Et le log n'a aucun incident « stream failed »

	Scénario: Une capture qui perd toujours du son est rouverte trois fois, puis le log le dit
		Étant donné la destination « principal », MP3, en CBR à 128 kb/s, vers le point « /radio.mp3 » du relais
		Et le débit de la capture se mesure sur une seconde
		Quand la diffusion démarre
		Alors l'état du flux « principal » est bientôt « live », à la tentative 0 sur 3
		Quand chaque capture perd la moitié du son
		Alors le log a bientôt l'incident « stream failed » : « « principal » : la capture de l'antenne perd du son, même rouverte »
		Et la capture a été rouverte 3 fois
		Et le flux « principal » garde sa connexion au relais
		Et le log n'a qu'un incident « stream failed »

	Plan du scénario: Au retour de Machin player, un flux qui <échec> repart aussitôt, sans attendre son délai
		https://github.com/dascritch/machincast/issues/1123 : la sortie virtuelle disparaît avec Machin player, et la capture avec elle.
		Étant donné la destination « principal », MP3, en CBR à 128 kb/s, vers le point « /radio.mp3 » du relais
		Et la destination « principal » se reconnecte jusqu'à 1 fois
		Et le relais refuse les sources, « <réponse> »
		Et les délais de la destination
		Quand la diffusion démarre
		Alors l'état du flux « principal » est bientôt « <état> », à la tentative 1 sur 1
		Quand le relais accepte de nouveau les sources
		Et Machin player revient
		Alors le relais reçoit sur « /radio.mp3 » un flux « audio/mpeg », au compte « source », mot de passe « hackme »

		Exemples:
			| échec              | réponse                 | état   |
			| attend son essai   | 503 Service Unavailable | retry  |
			| a renoncé          | 401 Unauthorized        | failed |

	Scénario: Au retour de Machin player, un flux coupé peu après son ouverture repart aussitôt
		Étant donné la destination « principal », MP3, en CBR à 128 kb/s, vers le point « /radio.mp3 » du relais
		Et les délais de la destination
		Quand la diffusion démarre
		Alors l'état du flux « principal » est bientôt « live », à la tentative 0 sur 3
		Quand le relais coupe le flux « principal », en cours depuis 50 secondes
		Alors l'état du flux « principal » est bientôt « retry », à la tentative 0 sur 3
		Quand Machin player revient
		Alors le relais reçoit bientôt une 2e source sur « /radio.mp3 »

	Scénario: Au retour de Machin player, un flux sans son depuis son absence reprend, sur la même connexion
		La sortie virtuelle disparaît avec Machin player : la capture doit repartir sur la nouvelle, sans que les
		auditeurs soient déconnectés.
		Étant donné la destination « principal », MP3, en CBR à 128 kb/s, vers le point « /radio.mp3 » du relais
		Et les délais de la destination
		Quand la diffusion démarre
		Alors l'état du flux « principal » est bientôt « live », à la tentative 0 sur 3
		Quand Machin player s'absente
		Et la capture du son se bloque, sans erreur
		Et Machin player revient aussitôt
		Alors le relais reçoit de nouveau du son en moins de 2 secondes, sur la même connexion
		Et le log n'a aucun incident « stream failed »

	Plan du scénario: Sans Machin player, un flux sans son envoie un blanc, sur la même connexion, puis reprend l'antenne à son retour
		https://github.com/dascritch/machincast/issues/1254 : la sortie virtuelle disparaît avec Machin player. Le relais
		couperait une source muette, et ses auditeurs avec elle.
		Étant donné la destination « principal », <format>, en CBR à 128 kb/s, vers le point « /radio » du relais
		Et les délais de la destination
		Quand la diffusion démarre
		Alors l'état du flux « principal » est bientôt « live », à la tentative 0 sur 3
		Quand Machin player s'absente
		Et la capture du son se bloque, sans erreur
		Alors le flux capte bientôt un blanc
		Et le relais reçoit de nouveau du son, sur la même connexion
		Quand Machin player revient
		Alors le flux capte bientôt l'antenne
		Et le relais reçoit de nouveau du son, sur la même connexion
		Et le log n'a aucun incident « stream failed »

		Exemples:
			| format     |
			| MP3        |
			| Ogg Vorbis |

	Scénario: Sans Machin player, un flux que le relais coupe attend son retour, sans incident
		L'arrêt de la diffusion, voulu, n'est pas une panne du stream.
		Étant donné la destination « principal », MP3, en CBR à 128 kb/s, vers le point « /radio.mp3 » du relais
		Et les délais de la destination
		Quand la diffusion démarre
		Alors l'état du flux « principal » est bientôt « live », à la tentative 0 sur 3
		Quand Machin player s'absente
		Et le relais coupe le flux « principal », en cours depuis 50 secondes
		Alors l'état du flux « principal » est bientôt « stopped », à la tentative 0 sur 3
		Quand Machin player revient
		Alors le relais reçoit bientôt une 2e source sur « /radio.mp3 »
		Et le log n'a aucun incident « stream failed »

	Scénario: Au retour de Machin player, un flux ouvert garde sa connexion
		https://github.com/dascritch/machincast/issues/1123 : ses auditeurs ont entendu un silence, ils ne sont pas déconnectés.
		Étant donné la destination « principal », MP3, en CBR à 128 kb/s, vers le point « /radio.mp3 » du relais
		Quand la diffusion démarre
		Alors l'état du flux « principal » est bientôt « live », à la tentative 0 sur 3
		Quand Machin player revient
		Alors le flux « principal » garde sa connexion au relais

	Scénario: La diffusion arrêtée pendant un échec, le flux est à l'arrêt, et le bandeau ne dit plus rien
		Étant donné la destination « principal », MP3, en CBR à 128 kb/s, vers le point « /radio.mp3 » du relais
		Et la destination « principal » se reconnecte jusqu'à 1 fois
		Et le relais refuse les sources, « 401 Unauthorized »
		Quand la diffusion démarre
		Alors l'état du flux « principal » est bientôt « failed », à la tentative 1 sur 1
		Quand la diffusion s'arrête
		Alors l'état du flux « principal » est bientôt « stopped », à la tentative 1 sur 1
		Et le plugin répond au bandeau : aucun message

	Scénario: Un flux qui s'ouvre est en cours, et ses tentatives repartent de zéro
		Étant donné la destination « principal », MP3, en CBR à 128 kb/s, vers le point « /radio.mp3 » du relais
		Et le relais refuse les sources, « 401 Unauthorized »
		Et un nouvel essai de la destination toutes les 0,2 seconde
		Quand la diffusion démarre
		Alors l'état du flux « principal » est bientôt « retry », à la tentative 1 sur 3
		Quand le relais accepte de nouveau les sources
		Alors l'état du flux « principal » est bientôt « live », à la tentative 0 sur 3

	Scénario: Un point de diffusion refusé en 403 se vérifie sur l'URL de sortie : déjà occupé
		Étant donné la destination « principal », MP3, en CBR à 128 kb/s, vers le point « /radio.mp3 » du relais
		Et la destination « principal » se reconnecte jusqu'à 1 fois
		Et l'URL de sortie de « principal » est celle du point « /radio.mp3 » du relais
		Et le relais refuse les sources, « 403 Forbidden »
		Et une autre source occupe le point « /radio.mp3 » du relais
		Quand la diffusion démarre
		Alors le log a bientôt l'incident « stream failed » : « Impossible de se connecter au serveur de streaming pour principal : le relais refuse la source : 403 Forbidden — le point de diffusion est déjà pris par une autre source : il est à l'antenne sur http://127.0.0.1:{port}/radio.mp3 »

	Plan du scénario: Le bandeau de l'interface dit l'échec, la reconnexion et l'abandon, seulement si la destination alerte
		Quand l'état du flux « principal » est « <état> », tentative <tentative> sur 3, raison « 401 Unauthorized », reconnexion dans 65 secondes, <alerte>
		Alors le message du bandeau est <message>

		Exemples:
			| état       | tentative | alerte             | message                                                                                                      |
			| retry      | 1         | alertant           | « Connexion au serveur de streaming pour principal refusé : 401 Unauthorized. Reconnexion dans 1:05 »        |
			| connecting | 2         | alertant           | « Tentative de connexion au serveur de streaming pour principal »                                            |
			| connecting | 1         | alertant           | aucun                                                                                                        |
			| failed     | 3         | alertant           | « Impossible de se connecter au serveur de streaming pour principal : 401 Unauthorized »                     |
			| live       | 0         | alertant           | aucun                                                                                                        |
			| retry      | 1         | sans alerter       | aucun                                                                                                        |

	Scénario: Le bandeau de l'interface ne montre pas l'état d'un Machin cast qui ne tourne plus
		Quand l'état du flux « principal » est « failed », tentative 3 sur 3, raison « 401 Unauthorized », reconnexion dans 0 secondes, alertant, écrit il y a 5 minutes
		Alors le plugin répond au bandeau : aucun message

	# ─── Les témoins du tableau, et son menu ──────────────────

	Plan du scénario: La colonne « live » du tableau montre le témoin du flux, celui du titre de la fenêtre de l'interface
		Étant donné <service>
		Et la destination « principal », MP3, en CBR à 128 kb/s, vers le point « /radio.mp3 » du relais
		Et <activité>
		Et l'état du flux « principal » est « <état> », tentative 1 sur 3, raison « refus », reconnexion dans 5 secondes, alertant
		Quand la fenêtre de la diffusion en stream s'ouvre
		Alors la colonne « live » de « principal » montre <témoin>

		Exemples:
			| service                                | activité                  | état   | témoin |
			| le service de diffusion est installé   | la destination est active | live   | « 🟥 » |
			| le service de diffusion n'est pas installé | la destination est active | live   | « 🟩 » |
			| le service de diffusion est installé   | la destination est active | retry  | « ⚠ »  |
			| le service de diffusion est installé   | la destination est active | failed | « ⚠ »  |
			| le service de diffusion est installé   | la destination est active | stopped | rien   |
			| le service de diffusion est installé   | la destination est inactive | live | rien   |

	Scénario: Le menu d'une ligne copie l'URL de sortie, ou l'ouvre dans l'application de l'environnement
		Étant donné la destination « principal », MP3, en CBR à 128 kb/s, vers le point « /radio.mp3 » du relais
		Et l'URL de sortie de « principal » est celle du point « /radio.mp3 » du relais
		Quand la fenêtre de la diffusion en stream s'ouvre
		Alors le menu de la ligne « principal » propose « Copier l'URL de sortie » et « Ouvrir l'URL de sortie », actifs
		Quand je choisis « Copier l'URL de sortie » dans le menu de la ligne « principal »
		Alors le presse-papiers contient l'URL de sortie du point « /radio.mp3 » du relais
		Quand je choisis « Ouvrir l'URL de sortie » dans le menu de la ligne « principal »
		Alors l'application de l'environnement a ouvert l'URL de sortie du point « /radio.mp3 » du relais

	Scénario: Sans URL de sortie, les entrées du menu de la ligne sont grisées
		Étant donné la destination « principal », MP3, en CBR à 128 kb/s, vers le point « /radio.mp3 » du relais
		Quand la fenêtre de la diffusion en stream s'ouvre
		Alors le menu de la ligne « principal » propose « Copier l'URL de sortie » et « Ouvrir l'URL de sortie », grisés

	# ─── L'URL de sortie et le test de diffusion ──────────────

	Scénario: L'URL de sortie de la fiche suit l'adresse d'envoi, aux réglages par défaut d'Icecast, tant qu'on n'y a pas touché
		Quand la fenêtre de la diffusion en stream s'ouvre
		Et j'ajoute une destination
		Et j'écris l'adresse « http://relais.example/radio.ogg » dans la fiche
		Alors l'URL de sortie de la fiche est « http://relais.example:8000/radio.ogg »
		Quand j'écris l'URL de sortie « https://ecoute.example/radio » dans la fiche
		Et j'écris l'adresse « http://autre.example:8100/direct.mp3 » dans la fiche
		Alors l'URL de sortie de la fiche est « https://ecoute.example/radio »

	Plan du scénario: « Tester la diffusion » est grisé sans URL de sortie valable
		Quand la fenêtre de la diffusion en stream s'ouvre
		Et j'ajoute une destination
		Et j'écris l'URL de sortie « <url> » dans la fiche
		Alors « Tester la diffusion » est <état>

		Exemples:
			| url                       | état   |
			|                           | grisé  |
			| radio.example/direct      | grisé  |
			| https://radio.example/a   | actif  |

	Scénario: « Tester la diffusion » ouvre l'application d'écoute quand le flux est déjà à l'antenne
		Étant donné la destination « principal », MP3, en CBR à 128 kb/s, vers le point « /radio.mp3 » du relais
		Et une autre source occupe le point « /radio.mp3 » du relais
		Quand la fenêtre de la diffusion en stream s'ouvre
		Et j'ouvre la fiche de « principal »
		Et j'écris l'URL de sortie du point « /radio.mp3 » du relais dans la fiche
		Et je teste la diffusion de la fiche
		Alors l'application de l'environnement a bientôt ouvert l'URL de sortie du point « /radio.mp3 » du relais
		Et le relais n'a reçu aucune source

	Plan du scénario: « Tester la diffusion » envoie un blanc et le titre « Test de diffusion », et vérifie qu'ils arrivent à l'écoute
		https://github.com/dascritch/machincast/issues/1188 : le relais ne donne le titre qu'après 16 000 octets de son

		Étant donné la destination « principal », <format>, en CBR à <débit> kb/s, vers le point « /radio » du relais
		Quand la fenêtre de la diffusion en stream s'ouvre
		Et j'ouvre la fiche de « principal »
		Et j'écris l'URL de sortie du point « /radio » du relais dans la fiche
		Et je teste la diffusion de la fiche
		Alors la fiche dit bientôt « Diffusion réussie : le flux s'ouvre sur l'URL de sortie, avec un blanc et le titre « Test de diffusion ». »
		Et l'administration du relais a reçu pour « /radio » le titre « <titre> »
		Et le relais n'a plus de source

		Exemples:
			| format     | débit | titre             |
			| MP3        | 64    | Test de diffusion |
			| AAC        | 224   | Test de diffusion |
			| Ogg Vorbis | 128   |                   |

	Scénario: « Tester la diffusion » dit le titre que donne le relais, quand ce n'est pas celui du test
		https://github.com/dascritch/machincast/issues/1188

		Étant donné la destination « principal », MP3, en CBR à 224 kb/s, vers le point « /radio.mp3 » du relais
		Et le relais garde le titre « Autre radio » pour « /radio.mp3 »
		Quand la fenêtre de la diffusion en stream s'ouvre
		Et j'ouvre la fiche de « principal »
		Et j'écris l'URL de sortie du point « /radio.mp3 » du relais dans la fiche
		Et je teste la diffusion de la fiche, en n'attendant que 3 secondes
		Alors la fiche dit bientôt « Diffusion en échec : le flux est ouvert sur http://127.0.0.1:{port}/radio.mp3, mais son titre est « Autre radio » et non « Test de diffusion » »
		Et le relais n'a plus de source

	Scénario: « Tester la diffusion » dit pourquoi le flux n'arrive pas à l'écoute
		Étant donné la destination « principal », MP3, en CBR à 128 kb/s, vers le point « /radio.mp3 » du relais
		Quand la fenêtre de la diffusion en stream s'ouvre
		Et j'ouvre la fiche de « principal »
		Et j'écris l'URL de sortie « http://127.0.0.1:{port}/autre.mp3 » dans la fiche
		Et je teste la diffusion de la fiche, en n'attendant que 1 seconde
		Alors la fiche dit bientôt « Diffusion en échec : le flux n'est pas ouvert sur http://127.0.0.1:{port}/autre.mp3 : le relais ne le redonne pas »

	Scénario: L'enregistrement propose de tester la connexion, ou de ne pas la tester : le bouton ne dit pas « Annuler »
		Quand la fenêtre de la diffusion en stream s'ouvre
		Et j'ajoute une destination
		Et je règle la fiche : « principal », vers « https://relais.example:8443/radio.mp3 », compte « source », mot de passe « hackme », MP3, 128 kb/s
		Et j'enregistre la fiche, sans tester la connexion
		Alors la fiche a proposé de tester la connexion, avec le bouton « Ne pas tester »

	Scénario: La fiche enregistre une destination, avec son mot de passe, toujours en débit constant
		Quand la fenêtre de la diffusion en stream s'ouvre
		Et j'ajoute une destination
		Et je règle la fiche : « principal », vers « https://relais.example:8443/radio.mp3 », compte « source », mot de passe « hackme », Ogg Vorbis, 160 kb/s
		Et j'enregistre la fiche, sans tester la connexion
		Alors la fiche a proposé de tester la connexion
		Et la destination « principal » est enregistrée : {"address": "https://relais.example:8443/radio.mp3", "user": "source", "format": "ogg", "mode": "cbr", "bitrate": 160, "active": true, "stream_name": "", "latin1_titles": false, "output_url": "https://relais.example:8443/radio.mp3", "retry_delay": 30, "max_attempts": 3, "alert": true, "outage_delay": 60}
		Et son mot de passe est gardé
		Et la fenêtre montre la destination « principal », vers « https://relais.example:8443/radio.mp3 », en « Ogg Vorbis », « CBR 160 kb/s »
		Quand j'ouvre la fiche de « principal »
		Alors le mot de passe de la fiche est vide, marqué « inchangé »

	Plan du scénario: La case des titres en ISO-8859-1 ne se montre qu'en MP3 et en AAC, et s'enregistre
		https://github.com/dascritch/machincast/issues/813 : en Ogg Vorbis, le titre est dans le flux, en UTF-8.
		Quand la fenêtre de la diffusion en stream s'ouvre
		Et j'ajoute une destination
		Et je règle la fiche : « principal », vers « https://relais.example:8443/radio », compte « source », mot de passe « hackme », <format>, 128 kb/s
		Alors la case « Titres » de la fiche est <visibilité>
		Quand je coche la case « Titres » de la fiche
		Et j'enregistre la fiche, sans tester la connexion
		Alors la destination « principal » envoie ses titres en ISO-8859-1 : <enregistré>

		Exemples:
			| format     | visibilité | enregistré |
			| MP3        | visible    | oui     |
			| AAC        | visible    | oui     |
			| Ogg Vorbis | cachée     | non     |

	Plan du scénario: La fiche refuse une destination mal réglée
		Étant donné la destination « secours », MP3, en CBR à 128 kb/s, vers le point « /secours.mp3 » du relais
		Quand la fenêtre de la diffusion en stream s'ouvre
		Et j'ajoute une destination
		Et je règle la fiche : « <nom> », vers « <adresse> », compte « source », mot de passe « hackme », MP3, 128 kb/s
		Et j'enregistre la fiche, sans tester la connexion
		Alors la fiche refuse : « <raison> »
		Et la fiche n'a pas proposé de tester la connexion

		Exemples:
			| nom       | adresse                         | raison                                                                                                         |
			| principal | ftp://relais.example/radio.mp3  | Destination « principal » : l'adresse commence par http:// ou https://, puis le relais et le point de montage. |
			| principal | http://relais.example           | Destination « principal » : l'adresse commence par http:// ou https://, puis le relais et le point de montage. |
			| radio fm  | http://relais.example/radio.mp3 | Destination « radio fm » : un nom n'a que des lettres sans accent, des chiffres, - et _.                       |
			| secours   | http://relais.example/radio.mp3 | Deux destinations s'appellent « secours ».                                                                     |

	Scénario: Tester la connexion ouvre une source sur le relais, avec le mot de passe enregistré, puis la ferme
		Étant donné la destination « principal », MP3, en CBR à 128 kb/s, vers le point « /radio.mp3 » du relais
		Quand la fenêtre de la diffusion en stream s'ouvre
		Et j'ouvre la fiche de « principal »
		Et je teste la connexion de la fiche
		Alors la fiche dit bientôt « Connexion réussie : le relais accepte la source. »
		Et le relais a reçu sur « /radio.mp3 » une source « audio/mpeg », au compte « source », mot de passe « hackme », sans son
		Et le relais n'a plus de source sur « /radio.mp3 »

	Scénario: Le mot de passe enregistré n'est lu que par Machin cast, même pour une fiche renommée
		https://github.com/dascritch/machincast/issues/1157

		Étant donné la destination « principal », MP3, en CBR à 128 kb/s, vers le point « /radio.mp3 » du relais
		Quand la fenêtre de la diffusion en stream s'ouvre
		Et j'ouvre la fiche de « principal »
		Et je renomme la fiche « direct »
		Et je teste la connexion de la fiche
		Alors la fiche dit bientôt « Connexion réussie : le relais accepte la source. »
		Et le relais a reçu sur « /radio.mp3 » une source « audio/mpeg », au compte « source », mot de passe « hackme », sans son
		Et le mot de passe « hackme » n'est dans aucun ordre de la fiche

	Scénario: Un mot de passe tapé, pas encore enregistré, s'essaie à la place de celui de la base
		https://github.com/dascritch/machincast/issues/1157

		Étant donné la destination « principal », MP3, en CBR à 128 kb/s, vers le point « /radio.mp3 » du relais
		Quand la fenêtre de la diffusion en stream s'ouvre
		Et j'ouvre la fiche de « principal »
		Et je tape le mot de passe « nouveau » dans la fiche
		Et je teste la connexion de la fiche
		Alors la fiche dit bientôt « Connexion réussie : le relais accepte la source. »
		Et le relais a reçu sur « /radio.mp3 » une source « audio/mpeg », au compte « source », mot de passe « nouveau », sans son

	Plan du scénario: Machin cast arrêté : la fiche dit que le test n'est pas fait
		https://github.com/dascritch/machincast/issues/1157

		Étant donné la destination « principal », MP3, en CBR à 128 kb/s, vers le point « /radio.mp3 » du relais
		Et Machin cast ne tourne pas
		Quand la fenêtre de la diffusion en stream s'ouvre
		Et j'ouvre la fiche de « principal »
		Et j'écris l'URL de sortie du point « /radio.mp3 » du relais dans la fiche
		Et je teste la <test> de la fiche
		Alors la fiche dit bientôt « <début> : Machin cast ne tourne pas »
		Et le relais n'a reçu aucune source

		Exemples:
			| test      | début                  |
			| connexion | Échec de la connexion  |
			| diffusion | Diffusion en échec     |

	Scénario: Une clé qui ne déchiffre pas le mot de passe : la fiche dit pourquoi le test n'est pas fait
		https://github.com/dascritch/machincast/issues/1157

		Étant donné la destination « principal », MP3, en CBR à 128 kb/s, vers le point « /radio.mp3 » du relais
		Et une autre clé que celle de « machincast.toml » chiffre le mot de passe de « principal »
		Quand la fenêtre de la diffusion en stream s'ouvre
		Et j'ouvre la fiche de « principal »
		Et je teste la connexion de la fiche
		Alors la fiche dit bientôt un message qui commence par « Échec de la connexion : la clé parameters.key de machincast.toml ne déchiffre pas »
		Et le relais n'a reçu aucune source

	Plan du scénario: Un relais qui refuse la source : la fiche dit l'erreur, et ce qu'elle veut dire
		Étant donné la destination « principal », MP3, en CBR à 128 kb/s, vers le point « /radio.mp3 » du relais
		Et le relais refuse les sources, « <réponse> »
		Quand la fenêtre de la diffusion en stream s'ouvre
		Et j'ouvre la fiche de « principal »
		Et je teste la connexion de la fiche
		Alors la fiche dit bientôt « Échec de la connexion : le relais refuse la source : <réponse>\n<conseil> »

		Exemples:
			| réponse          | conseil                                                                                                       |
			| 401 Unauthorized | Vérifiez le compte et le mot de passe de la source.                                                           |
			| 403 Forbidden    | Le point de montage est peut-être déjà pris, par MachinCast lui-même si la destination est active et à l'antenne. |

	Scénario: Un relais injoignable : la fiche le dit
		Quand la fenêtre de la diffusion en stream s'ouvre
		Et j'ajoute une destination
		Et je règle la fiche : « principal », vers « http://127.0.0.1:1/radio.mp3 », compte « source », mot de passe « hackme », MP3, 128 kb/s
		Et je teste la connexion de la fiche
		Alors la fiche dit bientôt un message qui commence par « Échec de la connexion : le relais ne se joint pas : »

	Scénario: Accepter le test proposé à l'enregistrement teste sans enregistrer ; testée, la fiche s'enregistre sans redemander
		Quand la fenêtre de la diffusion en stream s'ouvre
		Et j'ajoute une destination
		Et je règle la fiche : « principal », vers le point « /radio.mp3 » du relais, compte « source », mot de passe « hackme », MP3, 128 kb/s
		Et j'enregistre la fiche, en testant d'abord la connexion
		Alors la fiche dit bientôt « Connexion réussie : le relais accepte la source. »
		Et la destination « principal » n'est pas enregistrée
		Quand j'enregistre la fiche, sans tester la connexion
		Alors la fiche n'a proposé qu'une fois de tester la connexion
		Et la destination « principal » est enregistrée

	Scénario: Une destination réglée hors de la fiche garde son débit, mais la fiche l'enregistre en débit constant
		Étant donné la destination « principal », Ogg Vorbis, en VBR jusqu'à 150 kb/s, vers le point « /radio.ogg » du relais
		Quand la fenêtre de la diffusion en stream s'ouvre
		Et j'ouvre la fiche de « principal »
		Alors la fiche propose le débit « 150 kb/s », choisi
		Quand j'enregistre la fiche, sans tester la connexion
		Alors la destination « principal » est enregistrée, en « cbr » à 150 kb/s

	Scénario: Une destination renommée dans sa fiche garde son mot de passe
		Étant donné la destination « principal », MP3, en CBR à 128 kb/s, vers le point « /radio.mp3 » du relais
		Quand la fenêtre de la diffusion en stream s'ouvre
		Et j'ouvre la fiche de « principal »
		Et je renomme la fiche « direct »
		Et j'enregistre la fiche, sans tester la connexion
		Alors les destinations enregistrées sont « direct », au mot de passe « hackme »

	Scénario: Retirer une destination, une fois confirmé, la retire de la base
		Étant donné la destination « principal », MP3, en CBR à 128 kb/s, vers le point « /radio.mp3 » du relais
		Quand la fenêtre de la diffusion en stream s'ouvre
		Et je retire la destination « principal », en confirmant
		Alors la fenêtre a demandé « Retirer la destination « principal » ? MachinCast cesse de l'envoyer en moins d'une minute. »
		Et la destination « principal » n'est pas enregistrée

	# ─── Révéler le mot de passe ───────────────────────────

	Scénario: Sans le service installé, l'œil révèle le mot de passe enregistré sans rien demander
		Étant donné la destination « principal », MP3, en CBR à 128 kb/s, vers le point « /radio.mp3 » du relais
		Et le service de diffusion n'est pas installé
		Quand la fenêtre de la diffusion en stream s'ouvre
		Et j'ouvre la fiche de « principal »
		Et je clique sur l'œil du mot de passe
		Alors le mot de passe de la fiche montre « hackme »
		Et la fiche n'a rien demandé
		Quand je clique sur l'œil du mot de passe
		Alors le mot de passe de la fiche est masqué
		Et le mot de passe de la fiche est vide, marqué « inchangé »

	Scénario: Le mot de passe que l'œil a montré n'est ni envoyé avec un test, ni enregistré de nouveau
		https://github.com/dascritch/machincast/issues/1157

		Étant donné la destination « principal », MP3, en CBR à 128 kb/s, vers le point « /radio.mp3 » du relais
		Et le service de diffusion n'est pas installé
		Quand la fenêtre de la diffusion en stream s'ouvre
		Et j'ouvre la fiche de « principal »
		Alors le mot de passe de la fiche est vide, marqué « inchangé »
		Quand je clique sur l'œil du mot de passe
		Et je teste la connexion de la fiche
		Alors la fiche dit bientôt « Connexion réussie : le relais accepte la source. »
		Et le mot de passe « hackme » n'est dans aucun ordre de la fiche
		Quand j'enregistre la fiche, sans tester la connexion
		Alors les destinations enregistrées sont « principal », au mot de passe « hackme »

	Scénario: Un mot de passe tapé reste dans la fiche quand l'œil se referme
		https://github.com/dascritch/machincast/issues/1157

		Étant donné la destination « principal », MP3, en CBR à 128 kb/s, vers le point « /radio.mp3 » du relais
		Et le service de diffusion n'est pas installé
		Quand la fenêtre de la diffusion en stream s'ouvre
		Et j'ouvre la fiche de « principal »
		Et je clique sur l'œil du mot de passe
		Et je tape le mot de passe « nouveau » dans la fiche
		Et je clique sur l'œil du mot de passe
		Et j'enregistre la fiche, sans tester la connexion
		Alors les destinations enregistrées sont « principal », au mot de passe « nouveau »

	Scénario: Le service installé, l'œil explique qu'il faut le mot de passe de la session, puis le demande à polkit
		Étant donné la destination « principal », MP3, en CBR à 128 kb/s, vers le point « /radio.mp3 » du relais
		Et le service de diffusion est installé
		Et polkit, qui autorise l'action
		Quand la fenêtre de la diffusion en stream s'ouvre
		Et j'ouvre la fiche de « principal »
		Et je clique sur l'œil du mot de passe
		Alors la fiche a expliqué « Pour révéler le mot de passe du stream, tapez le mot de passe de votre session, celui qui ouvre ce poste, dans la fenêtre qui s'ouvre ensuite : pas le mot de passe du stream. »
		Et polkit a vérifié l'action « org.machincast.reveal-secret » pour l'interface, en demandant l'authentification
		Et le mot de passe de la fiche montre bientôt « hackme »

	Scénario: Le service installé, sans le mot de passe de la session, le mot de passe reste masqué
		Étant donné la destination « principal », MP3, en CBR à 128 kb/s, vers le point « /radio.mp3 » du relais
		Et le service de diffusion est installé
		Et polkit, qui refuse l'action
		Quand la fenêtre de la diffusion en stream s'ouvre
		Et j'ouvre la fiche de « principal »
		Et je clique sur l'œil du mot de passe
		Alors la fiche dit bientôt « Mot de passe non révélé : le mot de passe de la session n'a pas été donné. »
		Et le mot de passe de la fiche est masqué

	Scénario: Les destinations actives se montrent sous la carte de l'antenne
		Étant donné la destination « principal », MP3, en CBR à 128 kb/s, vers « https://relais.example:8443/radio.mp3 »
		Et la destination « essai », Ogg Vorbis, inactive, vers le point « /essai.ogg » du relais
		Quand le plugin de diffusion en stream répond aux sorties de l'antenne
		Alors il répond la ligne « Stream » : « relais.example (MP3, CBR 128 kb/s) »

	# ─── Sans base ─────────────────────────────────────────

	Scénario: Une base injoignable laisse les flux en cours, et une destination changée est reprise à son retour
		Étant donné la destination « principal », MP3, en CBR à 128 kb/s, vers le point « /radio.mp3 » du relais
		Et une relecture des destinations toutes les 0,2 seconde
		Quand la diffusion démarre
		Alors le relais reçoit sur « /radio.mp3 » un flux « audio/mpeg », au compte « source », mot de passe « hackme »
		Quand la destination « principal » passe au point « /direct.mp3 », et la base devient injoignable
		Alors le relais reçoit toujours sur « /radio.mp3 » après une demi-seconde
		Quand la base répond de nouveau
		Alors le relais reçoit sur « /direct.mp3 » un flux « audio/mpeg », au compte « source », mot de passe « hackme »

	Scénario: Le relais refuse pendant que la base est injoignable : les tentatives continuent, et l'envoi reprend
		https://github.com/dascritch/machincast/issues/1073

		Étant donné la destination « principal », MP3, en CBR à 128 kb/s, vers le point « /radio.mp3 » du relais
		Et la destination « principal » se reconnecte jusqu'à 100 fois
		Et le relais refuse les sources, « 401 Unauthorized »
		Et un nouvel essai de la destination toutes les 0,2 seconde
		Quand la diffusion démarre, et la base devient injoignable dès les destinations lues
		Alors le relais refuse encore au moins 3 sources
		Et le log n'a aucun incident « stream failed »
		Quand le relais accepte de nouveau les sources
		Alors le relais reçoit sur « /radio.mp3 » un flux « audio/mpeg », au compte « source », mot de passe « hackme »

	Scénario: Un échec resté sans incident, faute de base, est noté une fois à la tentative qui suit son retour
		Étant donné la destination « principal », MP3, en CBR à 128 kb/s, vers le point « /radio.mp3 » du relais
		Et la destination « principal » se reconnecte jusqu'à 100 fois
		Et le relais refuse les sources, « 401 Unauthorized »
		Et un nouvel essai de la destination toutes les 0,2 seconde
		Quand la diffusion démarre, et la base devient injoignable dès les destinations lues
		Alors le relais refuse encore au moins 3 sources
		Quand la base répond de nouveau
		Alors le log a bientôt l'incident « stream failed » : « « principal » : le relais refuse la source : 401 Unauthorized »
		Et le relais refuse encore au moins 3 sources
		Et le log n'a qu'un incident « stream failed »

	Scénario: Les tentatives épuisées sans base, la destination renonce, et son état s'écrit au retour de la base
		Étant donné la destination « principal », MP3, en CBR à 128 kb/s, vers le point « /radio.mp3 » du relais
		Et la destination « principal » se reconnecte jusqu'à 2 fois
		Et une relecture des destinations toutes les 0,2 seconde
		Et le relais refuse les sources, « 401 Unauthorized »
		Et un nouvel essai de la destination toutes les 0,2 seconde
		Quand la diffusion démarre, et la base devient injoignable dès les destinations lues
		Alors le relais a refusé 2 sources
		Quand la base répond de nouveau
		Alors l'état du flux « principal » est bientôt « failed », à la tentative 2 sur 2

	Scénario: Sans base, la fenêtre le dit, le bandeau et la carte de l'antenne ne montrent rien
		Étant donné la destination « principal », MP3, en CBR à 128 kb/s, vers le point « /radio.mp3 » du relais
		Et une base injoignable
		Quand la fenêtre de la diffusion en stream s'ouvre
		Alors la fenêtre dit « Sans base : connexion refusée »
		Et le plugin répond au bandeau : aucun message
		Et il ne répond aucune ligne aux sorties de l'antenne

	Scénario: Une base perdue avant d'enregistrer la fiche le dit, et la fiche reste ouverte
		Quand la fenêtre de la diffusion en stream s'ouvre
		Et j'ajoute une destination
		Et je règle la fiche : « principal », vers « https://relais.example:8443/radio.mp3 », compte « source », mot de passe « hackme », MP3, 128 kb/s
		Et la base devient injoignable
		Et j'enregistre la fiche, sans tester la connexion
		Alors la fiche refuse : « Sans base : connexion refusée »
		Quand la base répond de nouveau
		Et j'enregistre la fiche, sans tester la connexion
		Alors la destination « principal » est enregistrée

	Scénario: Le bandeau donne un message par flux en échec, dans l'ordre des noms, et seulement ceux qui alertent
		Quand l'état du flux « secours » est « failed », tentative 3 sur 3, raison « refus », reconnexion dans 0 secondes, alertant
		Et l'état du flux « mobile » est « failed », tentative 3 sur 3, raison « refus », reconnexion dans 0 secondes, sans alerter
		Et l'état du flux « principal » est « failed », tentative 3 sur 3, raison « refus », reconnexion dans 0 secondes, alertant
		Alors le plugin répond au bandeau : « principal », « secours »
