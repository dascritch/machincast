# language: fr
Fonctionnalité: L'enregistrement d'une source en direct
	En tant que technicien radio,
	je veux enregistrer une source live (feed streamé ou entrée audio de carte son) durant sa diffusion à sa source,
	afin de remonter ou rediffuser sans réappliquer les traitements sonores après le machincast.

	https://github.com/dascritch/machincast/issues/733. Machin cast ouvre lui-même la source, qu'un serveur de flux du poste
	imite ici ; les enregistrements se font vraiment, dans le répertoire du scénario.

	Contexte:
		Étant donné l'enregistrement du direct réglé sur un répertoire vide, en « .flac »
		Et le feed « Studio », en ligne, coché
		Et il est « 2026-10-20 20:00:00 »

	# ─── Ce qui s'enregistre ───────────────────────────────────

	Plan du scénario: Un feed coché s'enregistre tant qu'il est à l'antenne, dans le format choisi
		Étant donné l'enregistrement se fait en « <format> »
		Quand « Direct studio », qui suit « Studio », prend l'antenne
		Et 2 secondes de son s'enregistrent
		Et un fichier prend l'antenne
		Alors le répertoire contient « 2026-10-20 20h00m00 Direct studio<format> »
		Et chaque enregistrement donne du son, au moins 2 secondes
		Et aucun incident n'est noté

		Exemples:
			| format |
			| .flac  |
			| .ogg   |
			| .mp3   |

	Scénario: Un feed protégé par un mot de passe s'enregistre avec le sien
		Étant donné le serveur de « Studio » demande le compte « radio » et le mot de passe « cafe »
		Et le feed « Studio » a le compte « radio » et le mot de passe « cafe »
		Quand « Direct studio », qui suit « Studio », prend l'antenne
		Et 1 seconde de son s'enregistre
		Et un fichier prend l'antenne
		Alors le répertoire contient « 2026-10-20 20h00m00 Direct studio.flac »
		Et aucun incident n'est noté

	Plan du scénario: Un mot de passe refusé, ou qui manque, est un incident qui ne le montre pas
		Étant donné le serveur de « Studio » demande le compte « radio » et le mot de passe « cafe »
		Et le feed « Studio » a <accès>
		Quand « Direct studio », qui suit « Studio », prend l'antenne
		Et l'enregistrement essaie 2 fois
		Et un fichier prend l'antenne
		Alors le répertoire est vide
		Et un seul incident dit « HTTP 401 »
		Et aucun incident ne dit « faux mot »

		Exemples:
			| accès                                             |
			| le compte « radio » et le mot de passe « faux mot » |
			| aucun mot de passe                                |

	Scénario: Une entrée audio s'enregistre par une capture à elle
		Étant donné l'entrée audio « Table de mixage », cochée
		Quand « Plateau », qui suit « Table de mixage », prend l'antenne
		Et 2 secondes de son s'enregistrent
		Et un fichier prend l'antenne
		Alors le répertoire contient « 2026-10-20 20h00m00 Plateau.flac »
		Et chaque enregistrement donne du son, au moins 2 secondes

	Scénario: Un feed qui n'est pas coché, et un stream sans feed, ne s'enregistrent pas
		Étant donné le feed « Réseau », en ligne
		Quand « Journal », qui suit « Réseau », prend l'antenne
		Alors rien ne s'enregistre
		Quand « Direct », un stream sans feed, prend l'antenne
		Alors rien ne s'enregistre

	Scénario: Un blanc, que ne suit aucun sonore, finit l'enregistrement
		Quand « Direct studio », qui suit « Studio », prend l'antenne
		Et 1 seconde de son s'enregistre
		Et un blanc suit le direct
		Alors le répertoire contient « 2026-10-20 20h00m00 Direct studio.flac »
		Et plus rien ne s'enregistre

	Scénario: Une relance de Machin player ne coupe pas l'enregistrement
		Quand « Direct studio », qui suit « Studio », prend l'antenne
		Et 1 seconde de son s'enregistre
		Et Machin player ne donne plus de nouvelles
		Et 1 seconde de plus s'enregistre dans le même fichier
		Et un fichier prend l'antenne
		Alors le répertoire contient « 2026-10-20 20h00m00 Direct studio.flac »

	Scénario: La fin de l'antenne finit le fichier avant que Machin cast ne s'arrête
		Quand « Direct studio », qui suit « Studio », prend l'antenne
		Et 1 seconde de son s'enregistre
		Et l'antenne finit
		Alors le répertoire contient aussitôt « 2026-10-20 20h00m00 Direct studio.flac »

	Scénario: Deux directs qui se suivent font deux fichiers
		Quand « Matinale », qui suit « Studio », prend l'antenne
		Et 1 seconde de son s'enregistre
		Et il est « 2026-10-20 21:00:00 »
		Et « Entretien », qui suit « Studio », prend l'antenne
		Et 1 seconde de son s'enregistre
		Et un fichier prend l'antenne
		Alors le répertoire contient « 2026-10-20 20h00m00 Matinale.flac », « 2026-10-20 21h00m00 Entretien.flac »

	# ─── Quand la source ou le disque manque ───────────────────

	Scénario: Un flux qui tombe finit son fichier, et l'enregistrement reprend dans un autre
		Quand « Direct studio », qui suit « Studio », prend l'antenne
		Et 1 seconde de son s'enregistre
		Et le flux de « Studio » tombe, à « 2026-10-20 20:10:00 »
		Alors le répertoire contient « 2026-10-20 20h00m00 Direct studio.flac »
		Et un incident dit que « Direct studio » ne s'enregistre pas
		Quand le flux de « Studio » revient
		Et 1 seconde de son s'enregistre
		Et un fichier prend l'antenne
		Alors le répertoire contient « 2026-10-20 20h00m00 Direct studio.flac », « 2026-10-20 20h10m00 Direct studio.flac »

	Scénario: Un flux qui ne répond pas se dit une seule fois, et ne laisse aucun fichier
		Étant donné le flux de « Studio » est hors ligne
		Quand « Direct studio », qui suit « Studio », prend l'antenne
		Et l'enregistrement essaie 3 fois
		Et un fichier prend l'antenne
		Alors le répertoire est vide
		Et un seul incident dit « HTTP 503 »

	Scénario: Un flux gelé est perdu, même sans erreur
		Étant donné le flux de « Studio » est gelé
		Quand « Direct studio », qui suit « Studio », prend l'antenne
		Et l'enregistrement essaie 2 fois
		Alors un seul incident dit « aucun son depuis »

	Scénario: Un répertoire disparu se dit une seule fois
		Étant donné le répertoire des enregistrements n'existe plus
		Quand « Direct studio », qui suit « Studio », prend l'antenne
		Et l'enregistrement essaie 2 fois
		Alors un seul incident dit « No such file or directory »

	Scénario: Un encodeur qui échoue ne laisse aucun fichier vide
		Étant donné l'encodeur échoue
		Quand « Direct studio », qui suit « Studio », prend l'antenne
		Et l'enregistrement essaie 2 fois
		Et un fichier prend l'antenne
		Alors le répertoire est vide
		Et un seul incident dit « ne s'enregistre pas »

	Scénario: Sans base, rien ne s'enregistre, et le journal le dit
		Étant donné la base du plugin est injoignable
		Quand « Direct studio », qui suit « Studio », prend l'antenne
		Alors rien ne s'enregistre
		Et le journal dit « réglages illisibles »

	# ─── Les règles ────────────────────────────────────────────

	Plan du scénario: Le nom d'un enregistrement dit l'heure et le titre, sans rien qu'un disque refuse
		Alors l'enregistrement de « <titre> » s'appelle « <nom> »

		Exemples:
			| titre                    | nom                                          |
			| Direct studio            | 2026-10-20 20h00m00 Direct studio.flac       |
			| AC/DC : "live" ?         | 2026-10-20 20h00m00 AC DC live.flac          |
			|                          | 2026-10-20 20h00m00.flac                     |

	Scénario: Un réglage inconnu laisse celui du départ
		Alors des réglages au format « .wma », à 7 kb/s, donnent « .flac » et 192 kb/s

	Plan du scénario: Machin cast dit s'il peut écrire dans le répertoire
		Étant donné un répertoire <état>
		Alors Machin cast répond <réponse>

		Exemples:
			| état                 | réponse                                                |
			| où il peut écrire    | qu'il convient                                         |
			| absent               | « Le service de diffusion ne trouve pas le répertoire » |
			| où il ne peut écrire | « Le service de diffusion n'a pas le droit d'écrire »  |

	# ─── La fenêtre du plugin ──────────────────────────────────

	Scénario: La fenêtre montre ce qui s'enregistre, et la taille d'une heure
		Étant donné le feed « Réseau », en ligne
		Quand la fenêtre du plugin s'ouvre
		Alors les sources sont « Réseau » décoché, « Studio » coché
		Et la taille estimée commence par « 382,5 Mo par heure, pour »
		Et la qualité est grisée
		Et « Enregistrer » est grisé
		Quand je choisis le format « MP3 » et la qualité « 128 kb/s en moyenne »
		Alors la taille estimée commence par « 57,6 Mo par heure, pour »
		Et « Enregistrer » n'est pas grisé

	Scénario: Les réglages s'enregistrent, et la fenêtre se ferme
		Étant donné le feed « Réseau », en ligne
		Quand la fenêtre du plugin s'ouvre
		Et je coche « Réseau », et je décoche « Studio »
		Et je choisis le format « Ogg Vorbis » et la qualité « 256 kb/s en moyenne »
		Et j'enregistre les réglages du plugin
		Alors « Réseau » s'enregistre en « .ogg » à 256 kb/s
		Et Machin cast a vérifié le répertoire
		Et la fenêtre du plugin est fermée

	Plan du scénario: Un répertoire qui ne convient pas ne s'enregistre pas
		Étant donné <condition>
		Quand la fenêtre du plugin s'ouvre
		Et je tape le répertoire « <répertoire> »
		Et j'enregistre les réglages du plugin
		Alors la fenêtre du plugin dit « <message> »
		Et les réglages n'ont pas changé

		Exemples:
			| condition                                   | répertoire           | message                                        |
			| rien de plus                                |                      | Choisissez le répertoire des enregistrements.  |
			| rien de plus                                | enregistrements      | Choisissez le répertoire des enregistrements.  |
			| une banque au répertoire « /srv/musique »   | /srv/musique/directs | MachinCast n'y écrit jamais.                   |
			| Machin cast répond « pas le droit »         | /srv/directs         | pas le droit                                   |

	Scénario: Machin cast arrêté, le répertoire s'enregistre sans vérification
		Étant donné Machin cast est arrêté
		Quand la fenêtre du plugin s'ouvre
		Et je tape le répertoire « /srv/directs »
		Et j'enregistre les réglages du plugin
		Alors la fenêtre du plugin est fermée

	Scénario: Sans base, la fenêtre le dit et ne règle rien
		Étant donné la base du plugin est injoignable
		Quand la fenêtre du plugin s'ouvre
		Alors la fenêtre du plugin dit « Les réglages ne peuvent être lus »
