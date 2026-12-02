# language: fr
Fonctionnalité: La diffusion de l'antenne en stream, vers un relais Icecast
	En tant que responsable technique,
	je veux envoyer le son de l'antenne, et ses informations publiques, à un relais Icecast,
	afin que les auditeurs écoutent la radio sur le relais, sans se connecter à la machine de diffusion.

	https://github.com/dascritch/machincast/issues/386. Chaque destination a une adresse, http(s)://relais:port/point,
	un compte et un mot de passe, un format, MP3, Ogg Vorbis ou AAC, un mode, débit constant (CBR) ou variable borné
	(VBR, en Ogg Vorbis seulement : LAME et l'encodeur AAC de GStreamer ne bornent pas un débit variable), et un débit,
	en kb/s. Ce sont des paramètres de la table parameters du cœur, le mot de passe chiffré. Machin player capte le
	port de monitoring de la carte de l'antenne, comme le VU-mètre, l'encode, et l'envoie au relais, comme un client
	source Icecast (HTTP PUT). Le texte public de chaque sonore, masquage appliqué, devient le titre du flux : par
	l'interface d'administration du relais en MP3 et en AAC, dans le flux lui-même en Ogg, qui commence alors un
	nouveau flux chaîné. La pré-écoute ne part jamais en stream. Les scénarios jouent sur la sortie factice, dont le
	port de monitoring est un signal de test, vers un relais Icecast imité sur 127.0.0.1.

	Contexte:
		Étant donné un relais Icecast imité, au mot de passe « hackme »

	Plan du scénario: Le plugin s'abonne aux points du binaire qui le charge
		Quand le plugin de diffusion en stream s'enregistre dans « <binaire> »
		Alors il s'abonne seulement à <points>

		Exemples:
			| binaire          | points                                                                              |
			| Machin_player    | « player.service_start », « player.service_stop », « player.sound_start »         |
			| Machin_interface | « interface.on_air_outputs », « interface.plugin_window »                         |
			| Machin_webserver |                                                                                     |

	# ─── L'envoi au relais ─────────────────────────────────

	Plan du scénario: Machin player envoie l'antenne au relais, encodée dans le format de la destination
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

	Scénario: En Ogg, le titre est dans le flux : chaque sonore commence un nouveau flux chaîné, sans demander l'administration du relais
		Étant donné la destination « principal », Ogg Vorbis, en VBR jusqu'à 160 kb/s, vers le point « /radio.ogg » du relais
		Quand la diffusion démarre
		Et un sonore commence, au texte public « Daft Punk – Around the World »
		Alors le flux reçu sur « /radio.ogg » a bientôt un nouveau flux Ogg Vorbis au titre « Daft Punk – Around the World »
		Et le relais n'a reçu aucune demande d'administration

	# ─── Les incidents ─────────────────────────────────────

	Scénario: Un relais qui refuse la source est un incident, noté une fois ; l'envoi reprend quand il l'accepte
		Étant donné la destination « principal », MP3, en CBR à 128 kb/s, vers le point « /radio.mp3 » du relais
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

	Scénario: Une destination changée dans la fenêtre du plugin est relue par Machin player, sans relancer la diffusion
		Étant donné la destination « principal », MP3, en CBR à 128 kb/s, vers le point « /radio.mp3 » du relais
		Et une relecture des destinations toutes les 0,2 seconde
		Quand la diffusion démarre
		Alors le relais reçoit sur « /radio.mp3 » un flux « audio/mpeg », au compte « source », mot de passe « hackme »
		Quand la destination « principal » passe au point « /direct.mp3 »
		Alors le relais reçoit sur « /direct.mp3 » un flux « audio/mpeg », au compte « source », mot de passe « hackme »
		Et le relais n'a plus de source sur « /radio.mp3 »

	# ─── La fenêtre du plugin, dans Machin interface ───────

	Scénario: La fenêtre enregistre une destination, son mot de passe chiffré
		Quand la fenêtre de la diffusion en stream s'ouvre
		Et j'y ajoute la destination « principal », vers « https://relais.example:8443/radio.mp3 », compte « source », mot de passe « hackme », MP3, CBR, 128 kb/s
		Et j'enregistre la fenêtre
		Alors la destination « principal » est en base : {"address": "https://relais.example:8443/radio.mp3", "user": "source", "format": "mp3", "mode": "cbr", "bitrate": 128, "active": true, "stream_name": ""}
		Et son mot de passe est chiffré en base
		Quand la fenêtre de la diffusion en stream s'ouvre
		Alors elle montre la destination « principal », vers « https://relais.example:8443/radio.mp3 », sans montrer son mot de passe

	Plan du scénario: La fenêtre refuse une destination mal réglée
		Quand la fenêtre de la diffusion en stream s'ouvre
		Et j'y ajoute la destination « <nom> », vers « <adresse> », compte « source », mot de passe « hackme », <format>, <mode>, 128 kb/s
		Et j'enregistre la fenêtre
		Alors la fenêtre refuse : « <raison> »

		Exemples:
			| nom       | adresse                           | format | mode | raison                                                                                             |
			| principal | ftp://relais.example/radio.mp3    | MP3    | CBR  | Destination « principal » : l'adresse commence par http:// ou https://, puis le relais et le point de montage. |
			| principal | http://relais.example             | MP3    | CBR  | Destination « principal » : l'adresse commence par http:// ou https://, puis le relais et le point de montage. |
			| radio fm  | http://relais.example/radio.mp3   | MP3    | CBR  | Destination « radio fm » : un nom n'a que des lettres sans accent, des chiffres, - et _.                   |
			| principal | http://relais.example/radio.mp3   | MP3    | VBR  | Destination « principal » : un débit variable borné n'est possible qu'en Ogg Vorbis.                |

	Scénario: Les destinations actives se montrent sous la carte de l'antenne
		Étant donné la destination « principal », MP3, en CBR à 128 kb/s, vers « https://relais.example:8443/radio.mp3 »
		Et la destination « essai », Ogg Vorbis, inactive, vers le point « /essai.ogg » du relais
		Quand le plugin de diffusion en stream répond aux sorties de l'antenne
		Alors il répond la ligne « Stream » : « relais.example (MP3, CBR 128 kb/s) »
