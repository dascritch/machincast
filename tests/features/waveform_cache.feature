# language: fr
Fonctionnalité: Cache disque des formes d'onde
	En tant qu'opérateur de la station,
	je veux que la forme d'onde d'un sonore déjà décodé s'affiche aussitôt à la réouverture de l'interface, sans que
	MachinCast ne décode encore le fichier,
	afin que les frises apparaissent vite, y compris sur un Raspberry Pi, sans manger la place du disque.

	https://github.com/dascritch/machincast/issues/945. Le cache garde les mesures de la forme d'onde sur 8 bits, pas
	des images : `ab/cd/<sha256 du chemin du sonore>.npz`, dans le cache de l'utilisateur
	(`$XDG_CACHE_HOME/machincast/waveforms`). Une entrée n'est reprise que si la taille et la date du fichier, son pas
	de mesure et sa teinte sont les mêmes. Le cache tient dans un plafond en Mo et laisse toujours 10 % d'espace libre
	sur son point de montage ; les entrées les moins récemment lues partent d'abord. Absent, illisible ou plein, il ne
	gêne rien : le sonore est décodé comme sans cache.

	# ─── Garder et reprendre ───────────────────────────────────

	Scénario: Une forme d'onde décodée est gardée sous un nom tiré du chemin complet du sonore, en deux niveaux de sous-répertoires
		Étant donné un cache des formes d'onde de 10 Mo, dans un répertoire vide
		Et la forme d'onde du fichier de test « silences.flac », de 2 secondes, décodée avec ce cache
		Alors le cache contient une seule entrée, nommée d'après le sha256 du chemin du fichier, sous ses deux premiers niveaux de quatre caractères
		Et cette entrée pèse moins de 8 Ko

	Scénario: Redemandée, la forme d'onde vient du cache, aussitôt et sans décodage
		Étant donné un cache des formes d'onde de 10 Mo, dans un répertoire vide
		Et la forme d'onde du fichier de test « silences.flac », de 2 secondes, décodée avec ce cache
		Quand la forme d'onde du même fichier est redemandée avec ce cache
		Alors elle est complète sans avoir lancé de décodage
		Et ses mesures sont celles du décodage, à 1/255 près
		Et elle est lancée et finie, pour que la forme d'onde suivante de l'Antenne ne l'attende pas

	Scénario: Redemandée sans durée, la forme d'onde la lit dans le fichier et reprend ses mesures du cache
		https://github.com/dascritch/machincast/issues/951 : le sonore d'une base sans sa durée avait un pas de 50 ms,
		donc pas de cache.
		Étant donné un cache des formes d'onde de 10 Mo, dans un répertoire vide
		Et la forme d'onde du fichier de test « silences.flac », de 2 secondes, décodée avec ce cache
		Quand la forme d'onde du même fichier est redemandée avec ce cache, sans durée
		Alors elle a lu la durée dans le fichier, et repris les mesures du décodage sans les mesurer

	Scénario: Un fichier modifié est décodé de nouveau, et son entrée remplacée
		Étant donné un cache des formes d'onde de 10 Mo, dans un répertoire vide
		Et la forme d'onde du fichier de test « silences.flac », de 2 secondes, décodée avec ce cache
		Quand le fichier change de date de modification
		Et la forme d'onde du même fichier est redemandée avec ce cache
		Alors elle se décode de nouveau, et le cache ne contient toujours qu'une entrée, à la nouvelle date

	Scénario: Un autre pas de mesure, donc une autre durée connue, décode de nouveau
		Étant donné un cache des formes d'onde de 10 Mo, dans un répertoire vide
		Et la forme d'onde du fichier de test « silences.flac », de 2 secondes, décodée avec ce cache
		Quand la forme d'onde du même fichier est redemandée avec ce cache, pour une durée de 60 secondes
		Alors elle se décode de nouveau, et le cache ne contient toujours qu'une entrée, à la nouvelle date

	Scénario: Une entrée illisible est décodée de nouveau, et remplacée
		Étant donné un cache des formes d'onde de 10 Mo, dans un répertoire vide
		Et la forme d'onde du fichier de test « silences.flac », de 2 secondes, décodée avec ce cache
		Quand l'entrée du cache est abîmée
		Et la forme d'onde du même fichier est redemandée avec ce cache
		Alors elle se décode de nouveau, et le cache ne contient toujours qu'une entrée, à la nouvelle date

	Scénario: Une lecture de l'entrée met à jour sa date, pour qu'elle parte la dernière
		Étant donné un cache des formes d'onde de 10 Mo, dans un répertoire vide
		Et la forme d'onde du fichier de test « silences.flac », de 2 secondes, décodée avec ce cache
		Quand l'entrée du cache date d'il y a 10 jours
		Et la forme d'onde du même fichier est redemandée avec ce cache
		Alors l'entrée du cache date d'à l'instant

	# ─── Plafond et espace libre ───────────────────────────────

	Scénario: Au-dessus du plafond, les entrées les moins récemment lues partent d'abord
		Étant donné un cache des formes d'onde de 1 Mo, dans un répertoire vide
		Et 4 entrées de 400 Ko, de la plus ancienne « a » à la plus récente « d »
		Quand le cache est élagué
		Alors il ne reste que les entrées « c » et « d »

	Scénario: Le cache laisse toujours 10 % d'espace libre sur son point de montage
		Étant donné un cache des formes d'onde de 100 Mo, dans un répertoire vide
		Et un disque de 1000 Mo dont 110 Mo sont libres
		Et 4 entrées de 5 Mo, de la plus ancienne « a » à la plus récente « d »
		Quand le cache est élagué
		Alors il ne reste que les entrées « c » et « d »

	Scénario: Sans espace libre à rendre, rien n'est écrit
		Étant donné un cache des formes d'onde de 10 Mo, dans un répertoire vide
		Et un disque de 1000 Mo dont 50 Mo sont libres
		Et la forme d'onde du fichier de test « silences.flac », de 2 secondes, décodée avec ce cache
		Alors le cache ne contient aucune entrée
		Et la forme d'onde est complète

	# ─── Repli ─────────────────────────────────────────────────

	Scénario: Un cache qui ne peut pas s'écrire ne gêne pas le décodage
		Étant donné un cache des formes d'onde de 10 Mo, dont le répertoire ne peut pas être créé
		Et la forme d'onde du fichier de test « silences.flac », de 2 secondes, décodée avec ce cache
		Alors la forme d'onde est complète

	Scénario: Un plafond de 0 Mo désactive le cache
		Étant donné les préférences avec un cache des formes d'onde de 0 Mo
		Alors il n'y a pas de cache des formes d'onde

	Scénario: Par défaut, le cache est celui de l'utilisateur, dans XDG_CACHE_HOME
		Étant donné les préférences avec un cache des formes d'onde de 200 Mo, et XDG_CACHE_HOME dans un répertoire vide
		Alors le cache des formes d'onde est dans « machincast/waveforms » sous ce répertoire

	Scénario: Élaguer en tâche de fond rend la main aussitôt, et élague
		Étant donné un cache des formes d'onde de 1 Mo, dans un répertoire vide
		Et 4 entrées de 400 Ko, de la plus ancienne « a » à la plus récente « d »
		Quand le cache est élagué en tâche de fond
		Alors il ne reste bientôt que les entrées « c » et « d »
