# language: fr
Fonctionnalité: Diffusion des streams
	En tant que programmateur de l'antenne,
	je veux qu'un stream programmé soit relayé, interrompu au bon moment et remplacé s'il tombe,
	afin qu'un direct extérieur puisse passer à l'antenne sans intervention.

	https://github.com/dascritch/machincast/issues/16, spec § 4.7. Un serveur HTTP local envoie le flux au rythme du
	temps réel, comme un serveur Icecast, en commençant par un MP3 tagué : ses tags ne doivent jamais remplacer les
	métadonnées de la base. La diffusion tourne en temps réel sur la sortie factice ; l'horloge du binaire suit le
	temps réel, et les scénarios la font sauter à l'heure d'un événement. Les tentatives de reconnexion sont espacées
	de 0,2 seconde.

	Contexte:
		Étant donné le poste à l'heure de Paris
		Et l'horloge du binaire au « 2026-10-14 19:59:50 »
		Et un serveur de flux local, avec le flux « studio » en ligne
		Et le fil musical permanent « Continue », avec les sonores « f1 », « f2 »

	# ─── Relais ────────────────────────────────────────────────

	Scénario: Un stream à adresse directe est relayé, avec les métadonnées de la base
		Étant donné le stream « Direct studio » à l'adresse du flux « studio »
		Et l'émission « Direct » de 19:59:50 à 20:30:00, avec le sonore « Direct studio »
		Quand la diffusion démarre en temps réel
		Et la diffusion tourne pendant 1,5 seconde en temps réel
		Et la diffusion s'arrête
		Alors l'airplay montre les passages « Direct studio »
		Et le passage « Direct studio » a pour emplacement l'adresse du flux « studio »
		Et aucun passage ne porte l'artiste ou le titre des tags du flux
		Et chaque passage a sa ligne de fin, sans incident

	Scénario: Un stream sur un feed est relayé à l'adresse du feed
		Étant donné le stream « Direct mobile » sur le feed « Studio mobile » du flux « studio »
		Et l'émission « Direct » de 19:59:50 à 20:30:00, avec le sonore « Direct mobile »
		Quand la diffusion démarre en temps réel
		Et la diffusion tourne pendant 1,5 seconde en temps réel
		Et la diffusion s'arrête
		Alors l'airplay montre les passages « Direct mobile »
		Et le passage « Direct mobile » a pour emplacement l'adresse du flux « studio »

	Scénario: Le stream d'un feed s'authentifie comme son feed le règle
		https://github.com/dascritch/machincast/issues/804 : le serveur exige un compte, que Machin player donne à la source
		HTTP, son mot de passe déchiffré par la clé parameters.key.
		Étant donné le stream « Direct mobile » sur le feed « Studio mobile » du flux « studio »
		Et le flux « studio » du serveur local exige l'en-tête « Authorization » à « Basic cmFkaW86aGFja21l »
		Et le feed « Studio mobile » qui s'authentifie par le compte « radio » et le mot de passe « hackme »
		Et l'émission « Direct » de 19:59:50 à 20:30:00, avec le sonore « Direct mobile »
		Quand la diffusion démarre en temps réel
		Et la diffusion tourne pendant 1,5 seconde en temps réel
		Et la diffusion s'arrête
		Alors l'airplay montre les passages « Direct mobile »
		Et chaque passage a sa ligne de fin, sans incident

	Scénario: Une adresse de feed sans son laisse la place à son adresse de secours, que le log note
		https://github.com/dascritch/machincast/issues/805 : les adresses de secours du feed sont essayées dans l'ordre,
		et le stream reste sur la première qui donne du son.
		Étant donné le stream « Direct mobile » sur le feed « Studio mobile » du flux « studio »
		Et le feed « Studio mobile » a pour adresses de secours les flux « panne », « relais »
		Et le flux « relais » du serveur local est en ligne
		Et le flux « studio » est hors ligne
		Et l'émission « Direct » de 19:59:50 à 20:30:00, avec le sonore « Direct mobile »
		Quand la diffusion démarre en temps réel
		Et la diffusion tourne pendant 2 secondes en temps réel
		Et la diffusion s'arrête
		Alors l'airplay montre les passages « Direct mobile »
		Et chaque passage a sa ligne de fin, sans incident
		Et le log note en alerte « adresse de flux sans son » les adresses des flux « studio », « panne »
		Et le log contient 0 incident « flux tombé », qui donne l'adresse du flux « studio »

	Scénario: Un feed dont aucune adresse ne donne de son est un flux tombé
		https://github.com/dascritch/machincast/issues/805
		Étant donné le stream « Direct mobile » sur le feed « Studio mobile » du flux « studio »
		Et le feed « Studio mobile » a pour adresses de secours les flux « panne »
		Et le flux « studio » est hors ligne
		Et l'émission « Direct » de 19:59:50 à 20:30:00, avec le sonore « Direct mobile »
		Quand la diffusion démarre en temps réel
		Et la diffusion tourne pendant 1,5 seconde en temps réel
		Et la diffusion s'arrête
		Alors l'airplay montre « Direct mobile », puis des sonores de « Continue »
		Et le premier passage « Direct mobile » a fini en incident
		Et le log contient 1 incident « flux tombé », qui donne l'adresse du flux « studio »
		Et le log contient 1 alerte « adresse de flux sans son », qui donne l'adresse du flux « studio »

	Scénario: Le stream d'un feed attend que sa mémoire tampon soit pleine pour jouer
		https://github.com/dascritch/machincast/issues/351 : le serveur envoie d'abord une avance de 2,5 secondes, puis le
		son en temps réel ; 6 secondes de mémoire tampon se remplissent en 3,5 secondes.
		Étant donné le stream « Direct mobile » sur le feed « Studio mobile » du flux « studio »
		Et le feed « Studio mobile » a une mémoire tampon de 6 secondes
		Et l'émission « Direct » de 19:59:50 à 20:30:00, avec le sonore « Direct mobile »
		Quand la diffusion démarre en temps réel
		Et la diffusion tourne pendant 6 secondes en temps réel
		Et la diffusion s'arrête
		Alors la voie du flux « studio » a rempli sa mémoire tampon de 6 secondes, en attendant au moins 2 secondes avant de jouer

	Scénario: Le stream d'un feed se charge, muet, 30 secondes avant de prendre l'antenne, pour la prendre sans blanc
		https://github.com/dascritch/machincast/issues/351 : sa mémoire tampon est pleine quand il commence.
		Étant donné le stream « Direct mobile » sur le feed « Studio mobile » du flux « studio »
		Et l'émission « Direct » de 20:00:30 à 20:30:00, avec le sonore « Direct mobile »
		Et chaque sonore dure 20 secondes
		Quand la diffusion démarre sur un moteur simulé
		Et la diffusion avance de 50 secondes
		Et la diffusion s'arrête
		Alors le flux « studio » s'est ouvert une seule fois, muet, à 20:00:00
		Et l'airplay montre les passages « f1 », « f2 », « Direct mobile »

	Scénario: Le stream préchargé prend l'antenne aussitôt, sur sa seule connexion
		Étant donné le stream « Direct mobile » sur le feed « Studio mobile » du flux « studio »
		Et le feed « Studio mobile » a une mémoire tampon de 6 secondes
		Et l'émission « Direct » de 19:59:55 à 20:30:00, avec le sonore « Direct mobile »
		Quand la diffusion démarre en temps réel
		Et la diffusion tourne pendant 4,5 secondes en temps réel
		Et l'horloge du binaire passe au « 2026-10-14 19:59:55 »
		Et la diffusion tourne pendant 2 secondes en temps réel
		Et la diffusion s'arrête
		Alors le serveur de flux n'a reçu qu'une connexion
		Et la voie du flux « studio » a joué dès sa prise d'antenne, à plein volume

	# ─── Arrêt du stream ───────────────────────────────────────

	Scénario: Le début d'un événement de priorité supérieure coupe net le stream
		Étant donné le stream « Direct studio » à l'adresse du flux « studio »
		Et l'émission « Direct » de 19:59:50 à 20:30:00, avec le sonore « Direct studio »
		Et le spécial « Flash » de 19:59:52 à 19:59:59, avec le sonore « m »
		Quand la diffusion démarre en temps réel
		Et la diffusion tourne pendant 1 seconde en temps réel
		Et l'horloge du binaire passe au « 2026-10-14 19:59:52 »
		Et la diffusion tourne 1 pas de 0,3 seconde
		Et la diffusion s'arrête
		Alors l'airplay montre les passages « Direct studio », « m »
		Et le passage « Direct studio » a été coupé net au « 2026-10-14 19:59:52 »
		Et le log contient 1 info « coupure nette »

	Scénario: À la fin de son événement, le stream s'éteint pendant son crossfade de fin, sous le sonore suivant
		Étant donné le stream « Direct studio » à l'adresse du flux « studio »
		Et l'émission « Direct » de 19:59:50 à 19:59:52, avec le sonore « Direct studio »
		Et le sonore « Direct studio » a 0,5 seconde de crossfade de fin
		Et le sonore « f1 » a 0,5 seconde de crossfade de début
		Quand la diffusion démarre en temps réel
		Et la diffusion tourne pendant 1 seconde en temps réel
		Et l'horloge du binaire passe au « 2026-10-14 19:59:52 »
		Et la diffusion tourne pendant 1 seconde en temps réel
		Et la diffusion s'arrête
		Alors l'airplay montre les passages « Direct studio », « f1 »
		Et le passage « f1 » a commencé avant la fin du passage « Direct studio »
		Et chaque passage a sa ligne de fin, sans incident
		Et le log contient 0 info « coupure nette »

	Scénario: Sans crossfade de début du sonore suivant, il attend la fin du fondu du stream
		Étant donné le stream « Direct studio » à l'adresse du flux « studio »
		Et l'émission « Direct » de 19:59:50 à 19:59:52, avec le sonore « Direct studio »
		Et le sonore « Direct studio » a 0,5 seconde de crossfade de fin
		Quand la diffusion démarre en temps réel
		Et la diffusion tourne pendant 1 seconde en temps réel
		Et l'horloge du binaire passe au « 2026-10-14 19:59:52 »
		Et la diffusion tourne pendant 1 seconde en temps réel
		Et la diffusion s'arrête
		Alors l'airplay montre les passages « Direct studio », « f1 »
		Et le passage « f1 » a commencé après la fin du passage « Direct studio »
		Et chaque passage a sa ligne de fin, sans incident

	# ─── Flux tombé ────────────────────────────────────────────

	Scénario: Un flux qui s'arrête est un flux tombé : le fil musical joue en attendant, puis le stream reprend
		Étant donné le stream « Direct studio » à l'adresse du flux « studio »
		Et l'émission « Direct » de 19:59:50 à 20:30:00, avec le sonore « Direct studio »
		Quand la diffusion démarre en temps réel
		Et la diffusion tourne pendant 1 seconde en temps réel
		Et le flux « studio » tombe
		Et la diffusion tourne pendant 3 seconde en temps réel
		Et le flux « studio » revient
		Et la diffusion tourne pendant 1,5 seconde en temps réel
		Alors le stream repris joue à plein volume
		Quand la diffusion s'arrête
		Alors l'airplay montre « Direct studio », puis des sonores de « Continue », puis « Direct studio »
		Et le premier passage « Direct studio » a fini en incident
		Et le log contient 1 incident « flux tombé », qui donne l'adresse du flux « studio »
		Et le log contient 1 incident « reprise du flux », qui donne l'adresse du flux « studio »
		Et le log contient 0 incident « lecture interrompue »
		Et l'incident « reprise du flux » suit l'incident « flux tombé »
		Et le sonore joué avant la reprise a fini au début de la reprise

	Scénario: Un flux qui gèle, sa connexion ouverte, est un flux tombé au bout du délai de garde, puis reprend
		https://github.com/dascritch/machincast/issues/278 : le flux ne donne plus rien, sans fermer sa connexion, comme un
		réseau coupé. Un flux en ligne n'est jamais gelé, même passé le délai de garde. Gelé, le stream joue encore le son
		qu'il a reçu d'avance, puis il est tombé au bout du délai de garde, le même que pour une lecture bloquée, sans
		attendre l'erreur du lecteur, qui peut ne jamais venir. Sa sonde, gelée de même, est reprise aussitôt. Le délai de
		garde, de 10 secondes, est réduit à 2 secondes pour le scénario ; le lecteur, lui, ne signale jamais le gel,
		comme libsoup en HTTP/2.

		Étant donné un délai de garde de 2 secondes, et un lecteur qui ne signale pas un flux muet
		Et le stream « Direct studio » à l'adresse du flux « studio »
		Et l'émission « Direct » de 19:59:50 à 20:30:00, avec le sonore « Direct studio »
		Quand la diffusion démarre en temps réel
		Et la diffusion tourne pendant 4 seconde en temps réel
		Alors le log contient 0 incident « flux tombé », qui donne l'adresse du flux « studio »
		Quand le flux « studio » gèle, sans fermer sa connexion
		Et la diffusion tourne pendant 6 seconde en temps réel
		Alors l'airplay montre « Direct studio », puis des sonores de « Continue »
		Et le log contient 1 incident « flux tombé », qui donne l'adresse du flux « studio »
		Et l'incident « flux tombé » dit « sans erreur du lecteur »
		Quand le flux « studio » dégèle
		Et la diffusion tourne pendant 4,5 seconde en temps réel
		Et la diffusion s'arrête
		Alors l'airplay montre « Direct studio », puis des sonores de « Continue », puis « Direct studio »
		Et le log contient 1 incident « reprise du flux », qui donne l'adresse du flux « studio »

	Scénario: Un flux qui ne donne plus qu'un blanc laisse l'antenne à son secours, et la reprend quand son son revient
		https://github.com/dascritch/machincast/issues/122 : le flux envoie du silence numérique, sa connexion ouverte,
		comme un studio qui ne transmet plus rien. Avec le passage au secours d'un blanc, le stream laisse l'antenne au
		secours, mais sa voie reste ouverte, muette : sans nouvelle connexion, il reprend l'antenne en fondu dès que son
		son revient. La durée d'un blanc, de 10 secondes, est réduite à 2 secondes pour le scénario.

		Étant donné un blanc dans un sonore réglé à 2 secondes sous -90 dB, qui fait passer au secours
		Et le stream « Direct studio » à l'adresse du flux « studio »
		Et l'événement de secours « Secours direct », avec les sonores « s1 », « s2 »
		Et le stream « Direct studio » est secouru par « Secours direct »
		Et le sonore « Direct studio » a 0,5 seconde de crossfade de début
		Et l'émission « Direct » de 19:59:50 à 20:30:00, avec le sonore « Direct studio »
		Quand la diffusion démarre en temps réel
		Et la diffusion tourne pendant 1 seconde en temps réel
		Et le flux « studio » devient muet, sa connexion ouverte
		Et la diffusion tourne pendant 6 seconde en temps réel
		Alors l'airplay montre « Direct studio », puis des sonores de « Secours direct »
		Et le log contient 1 incident « blanc dans un sonore », qui donne l'adresse du flux « studio »
		Et le log contient 0 incident « reprise du flux », qui donne l'adresse du flux « studio »
		Et la voie du flux « studio » est muette
		Quand le flux « studio » retrouve son son
		Et la diffusion tourne pendant 4 seconde en temps réel
		Alors le stream repris joue à plein volume
		Quand la diffusion s'arrête
		Alors l'airplay montre « Direct studio », puis des sonores de « Secours direct », puis « Direct studio »
		Et le log contient 1 incident « reprise du flux », qui donne l'adresse du flux « studio »
		Et le log contient 0 incident « flux tombé », qui donne l'adresse du flux « studio »
		Et le serveur de flux n'a reçu qu'une connexion

	Scénario: Les flux se lisent en HTTP/1.1
		https://github.com/dascritch/machincast/issues/278 : en HTTP/2, libsoup 3 ne signale pas un flux qui ne donne plus
		rien. libsoup force HTTP/1.1 dès que SOUP_FORCE_HTTP1 existe, quelle que soit sa valeur. Le scénario qui le
		vérifie sur un vrai serveur HTTP/2 se lance à part, avant une version : voir TROUBLESHOOTING.md.

		Alors un programme de MachinCast demande HTTP/1.1 à libsoup

	Scénario: Un stream secouru joue la liste de son événement de secours en attendant, puis reprend en fondu
		Étant donné le stream « Direct studio » à l'adresse du flux « studio »
		Et l'événement de secours « Secours direct », avec les sonores « s1 », « s2 »
		Et le stream « Direct studio » est secouru par « Secours direct »
		Et le sonore « Direct studio » a 0,5 seconde de crossfade de début
		Et l'émission « Direct » de 19:59:50 à 20:30:00, avec le sonore « Direct studio »
		Quand la diffusion démarre en temps réel
		Et la diffusion tourne pendant 1 seconde en temps réel
		Et le flux « studio » tombe
		Et la diffusion tourne pendant 3 seconde en temps réel
		Et le flux « studio » revient
		Et la diffusion tourne pendant 1,5 seconde en temps réel
		Alors le stream repris joue à plein volume
		Quand la diffusion s'arrête
		Alors l'airplay montre « Direct studio », puis des sonores de « Secours direct », puis « Direct studio »
		Et le sonore joué avant la reprise a fini après le début de la reprise
		Et le log contient 1 incident « flux tombé », qui donne l'adresse du flux « studio »
		Et le log contient 1 incident « reprise du flux », qui donne l'adresse du flux « studio »

	Scénario: Le secours d'un stream tombé choisi dans l'événement l'emporte sur celui du stream
		https://github.com/dascritch/machincast/issues/350

		Étant donné le stream « Direct studio » à l'adresse du flux « studio »
		Et l'événement de secours « Secours direct », avec les sonores « s1 »
		Et l'événement de secours « Secours émission », avec les sonores « e1 »
		Et le stream « Direct studio » est secouru par « Secours direct »
		Et l'émission « Direct » de 19:59:50 à 20:30:00, avec le sonore « Direct studio »
		Et l'événement « Direct » a pour secours d'un stream tombé « Secours émission »
		Et le flux « studio » est hors ligne
		Quand la diffusion démarre en temps réel
		Et la diffusion tourne pendant 1,5 seconde en temps réel
		Et le flux « studio » revient
		Et la diffusion tourne pendant 1,5 seconde en temps réel
		Et la diffusion s'arrête
		Alors l'airplay montre « Direct studio », puis des sonores de « Secours émission », puis « Direct studio »

	Scénario: Un stream de secours qui tombe aussi ferme la sonde du premier, et le dit
		https://github.com/dascritch/machincast/issues/565 : quand le réseau tombe, un secours qui est lui-même un
		stream tombe aussi ; la nouvelle suspension remplaçait la sonde du premier stream sans fermer sa voie, ni le
		dire.
		Étant donné le stream « Direct studio » à l'adresse du flux « studio »
		Et le stream « Relais » à l'adresse du flux « relais »
		Et l'événement de secours « Secours relais », avec les sonores « Relais »
		Et le stream « Direct studio » est secouru par « Secours relais »
		Et l'émission « Direct » de 19:59:50 à 20:30:00, avec le sonore « Direct studio »
		Et le flux « studio » est hors ligne
		Et le flux « relais » est hors ligne
		Quand la diffusion démarre en temps réel
		Et la diffusion tourne pendant 1,5 seconde en temps réel
		Et la diffusion s'arrête
		Alors le log contient au moins une info « reconnexion abandonnée », qui donne l'adresse du flux « studio »

	Scénario: Un flux injoignable dès le début de son événement est remplacé de même
		Étant donné le stream « Direct studio » à l'adresse du flux « studio »
		Et l'événement de secours « Secours direct », avec les sonores « s1 »
		Et le stream « Direct studio » est secouru par « Secours direct »
		Et l'émission « Direct » de 19:59:50 à 20:30:00, avec le sonore « Direct studio »
		Et le flux « studio » est hors ligne
		Quand la diffusion démarre en temps réel
		Et la diffusion tourne pendant 1,5 seconde en temps réel
		Et le flux « studio » revient
		Et la diffusion tourne pendant 1,5 seconde en temps réel
		Et la diffusion s'arrête
		Alors l'airplay montre « Direct studio », puis des sonores de « Secours direct », puis « Direct studio »
		Et le premier passage « Direct studio » a fini en incident
		Et le log contient 1 incident « flux tombé », qui donne l'adresse du flux « studio »
		Et le log contient 1 incident « reprise du flux », qui donne l'adresse du flux « studio »

	Scénario: Un stream tombé dans une séquence est secouru comme ailleurs : la séquence ne passe pas à sa suite
		Étant donné le stream « Direct studio » à l'adresse du flux « studio »
		Et l'événement de secours « Secours direct », avec les sonores « s1 »
		Et le stream « Direct studio » est secouru par « Secours direct »
		Et l'émission « Direct » de 19:59:50 à 20:30:00, avec la séquence des sonores « avant », « Direct studio », « après »
		Et le flux « studio » est hors ligne
		Quand la diffusion démarre en temps réel
		Et la diffusion tourne pendant 1,5 seconde en temps réel
		Et le flux « studio » revient
		Et la diffusion tourne pendant 1,5 seconde en temps réel
		Et la diffusion s'arrête
		Alors l'airplay montre « avant », « Direct studio », puis des sonores de « Secours direct », puis « Direct studio »
		Et l'airplay montre 0 passage « après »

	Scénario: À la fin de l'événement du stream, la reconnexion est abandonnée
		Étant donné le stream « Direct studio » à l'adresse du flux « studio »
		Et l'événement de secours « Secours direct », avec les sonores « s1 »
		Et le stream « Direct studio » est secouru par « Secours direct »
		Et l'émission « Direct » de 19:59:50 à 19:59:53, avec le sonore « Direct studio »
		Et le flux « studio » est hors ligne
		Quand la diffusion démarre en temps réel
		Et la diffusion tourne pendant 1 seconde en temps réel
		Et l'horloge du binaire passe au « 2026-10-14 19:59:53 »
		Et le flux « studio » revient
		Et la diffusion tourne pendant 2 seconde en temps réel
		Et la diffusion s'arrête
		Alors l'airplay montre 1 passage « Direct studio »
		Et le log contient 1 incident « flux tombé », qui donne l'adresse du flux « studio »
		Et le log contient 0 incident « reprise du flux »
		Et le log contient 1 info « reconnexion abandonnée »

	Scénario: Un événement de secours n'est jamais à l'antenne par la grille
		Étant donné l'événement de secours « Secours direct », avec les sonores « s1 »
		Et le fil musical « Continue » est supprimé
		Quand la diffusion démarre au plus vite
		Et la diffusion tourne 2 pas d'une seconde
		Et la diffusion s'arrête
		Alors l'airplay ne montre aucun passage
		Et le log contient 1 alerte « blanc »

	# ─── Coupure par un feed (https://github.com/dascritch/machincast/issues/323) ───

	Scénario: Un feed qui coupe l'antenne et tombe la rend à la grille, sans reconnexion
		Étant donné le stream « Direct mobile » sur le feed « Studio mobile » du flux « studio »
		Quand la diffusion démarre en temps réel
		Et la diffusion tourne pendant 1 seconde en temps réel
		Et je coupe l'antenne par le feed « Studio mobile »
		Et la diffusion tourne pendant 1,5 seconde en temps réel
		Et le flux « studio » tombe
		Et la diffusion tourne pendant 2 seconde en temps réel
		Et le flux « studio » revient
		Et la diffusion tourne pendant 1,5 seconde en temps réel
		Et la diffusion s'arrête
		Alors l'airplay montre des sonores de « Continue », puis « Direct mobile », puis des sonores de « Continue »
		Et le log contient 1 incident « flux tombé », qui donne l'adresse du flux « studio »
		Et le log contient 0 incident « reprise du flux »
