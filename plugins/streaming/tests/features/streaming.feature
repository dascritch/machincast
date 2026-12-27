# language: fr
Fonctionnalité: La diffusion de l'antenne en stream, vers un relais Icecast
	En tant que responsable technique,
	je veux envoyer le son de l'antenne, et ses informations publiques, à un relais Icecast,
	afin que les auditeurs écoutent la radio sur le relais, sans se connecter à la machine de diffusion.

	https://github.com/dascritch/machincast/issues/386. Chaque destination a une adresse, http(s)://relais:port/point,
	un compte et un mot de passe, un format, MP3, Ogg Vorbis ou AAC, un mode, débit constant (CBR) ou variable borné
	(VBR, en Ogg Vorbis seulement : LAME et l'encodeur AAC de GStreamer ne bornent pas un débit variable), et un débit,
	en kb/s. Ce sont des paramètres de la table parameters du cœur, le mot de passe chiffré. Machin cast capte le
	port de monitoring de la carte de l'antenne, comme le VU-mètre, l'encode, et l'envoie au relais, comme un client
	source Icecast (HTTP PUT). Le texte public de chaque sonore, masquage appliqué, devient le titre du flux : par
	l'interface d'administration du relais en MP3 et en AAC, dans le flux lui-même en Ogg, qui commence alors un
	nouveau flux chaîné. La pré-écoute ne part jamais en stream. Les scénarios jouent sur la sortie factice, dont le
	port de monitoring est un signal de test, vers un relais Icecast imité sur 127.0.0.1.

	Les règles, l'envoi et la fenêtre se jouent sans base dans streaming_rules.feature
	(https://github.com/dascritch/machincast/issues/920).

	Contexte:
		Étant donné la base de test
		Et un relais Icecast imité, au mot de passe « hackme »

	Plan du scénario: Le plugin s'abonne aux points du binaire qui le charge
		Quand le plugin de diffusion en stream s'enregistre dans « <binaire> »
		Alors il s'abonne seulement à <points>

		Exemples:
			| binaire          | points                                                                              |
			| Machin_cast      | « cast.air_start », « cast.air_back », « cast.air_stop », « cast.sound_start », « cast.order » |
			| Machin_player    |                                                                                     |
			| Machin_interface | « interface.launched », « interface.on_air_outputs », « interface.banners », « interface.plugin_window » |
			| Machin_webserver |                                                                                     |

	Scénario: Sans destination, la fiche d'une nouvelle s'ouvre au lancement de l'interface
		https://github.com/dascritch/machincast/issues/372

		Quand le plugin de diffusion en stream s'enregistre dans « Machin_interface »
		Et l'interface est lancée
		Alors la fiche d'une nouvelle destination est ouverte

	Scénario: Avec une destination, rien ne s'ouvre au lancement de l'interface
		https://github.com/dascritch/machincast/issues/372

		Étant donné la destination « principal », MP3, en CBR à 128 kb/s, vers « https://relais.example:8443/radio.mp3 »
		Quand le plugin de diffusion en stream s'enregistre dans « Machin_interface »
		Et l'interface est lancée
		Alors aucune fiche de destination n'est ouverte

	Scénario: Le lancement de l'interface ne déchiffre aucun mot de passe
		https://github.com/dascritch/machincast/issues/1153

		Étant donné la destination « principal », MP3, en CBR à 128 kb/s, vers « https://relais.example:8443/radio.mp3 »
		Et une autre clé que celle de « machincast.toml » chiffre le mot de passe de « principal »
		Quand le plugin de diffusion en stream s'enregistre dans « Machin_interface »
		Et l'interface est lancée
		Alors aucune fiche de destination n'est ouverte
		Et aucun point d'extension n'est en échec

	Scénario: Chargé dans Machin cast, le plugin envoie l'antenne au relais, et écrit l'état du flux
		Étant donné la destination « principal », MP3, en CBR à 128 kb/s, vers le point « /radio.mp3 » du relais
		Quand le plugin de diffusion en stream s'enregistre dans « Machin_cast »
		Et Machin cast dit au plugin que l'antenne commence
		Alors le relais reçoit sur « /radio.mp3 » un flux « audio/mpeg », au compte « source », mot de passe « hackme »
		Et l'état du flux « principal » est bientôt « live », à la tentative 0 sur 3
		Quand Machin cast dit au plugin que l'antenne est finie
		Alors le relais n'a plus de source
		Et l'état du flux « principal » est bientôt « stopped », à la tentative 0 sur 3

	Scénario: Chargé dans Machin cast, le plugin note au log un relais qui refuse la source
		Étant donné la destination « principal », MP3, en CBR à 128 kb/s, vers le point « /radio.mp3 » du relais
		Et la destination « principal » se reconnecte jusqu'à 1 fois
		Et le relais refuse les sources, « 401 Unauthorized »
		Quand le plugin de diffusion en stream s'enregistre dans « Machin_cast »
		Et Machin cast dit au plugin que l'antenne commence
		Alors l'état du flux « principal » est bientôt « failed », à la tentative 1 sur 1
		Et le log a bientôt l'incident « stream failed » : « Impossible de se connecter au serveur de streaming pour principal : le relais refuse la source : 401 Unauthorized »

	Scénario: La fiche, au rôle de l'interface, enregistre une destination, son mot de passe chiffré, toujours en débit constant
		Quand la fenêtre de la diffusion en stream s'ouvre
		Et j'ajoute une destination
		Et je règle la fiche : « principal », vers « https://relais.example:8443/radio.mp3 », compte « source », mot de passe « hackme », Ogg Vorbis, 160 kb/s
		Et j'enregistre la fiche, sans tester la connexion
		Alors la fiche a proposé de tester la connexion
		Et la destination « principal » est enregistrée : {"address": "https://relais.example:8443/radio.mp3", "user": "source", "format": "ogg", "mode": "cbr", "bitrate": 160, "active": true, "stream_name": "", "latin1_titles": false, "output_url": "https://relais.example:8443/radio.mp3", "retry_delay": 30, "max_attempts": 3, "alert": true, "outage_delay": 60}
		Et son mot de passe est chiffré en base
		Et la fenêtre montre la destination « principal », vers « https://relais.example:8443/radio.mp3 », en « Ogg Vorbis », « CBR 160 kb/s »
		Quand j'ouvre la fiche de « principal »
		Alors le mot de passe de la fiche est vide, marqué « inchangé »

	Scénario: Une destination renommée, puis retirée, dans la base de test
		Étant donné la destination « principal », MP3, en CBR à 128 kb/s, vers le point « /radio.mp3 » du relais
		Quand la fenêtre de la diffusion en stream s'ouvre
		Et j'ouvre la fiche de « principal »
		Et je renomme la fiche « direct »
		Et j'enregistre la fiche, sans tester la connexion
		Alors les destinations enregistrées sont « direct », au mot de passe « hackme »
		Quand je retire la destination « direct », en confirmant
		Alors la destination « direct » n'est pas enregistrée
