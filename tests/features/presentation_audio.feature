# language: fr
Fonctionnalité: Chaque programme de MachinCast se présente au serveur audio sous son nom et l'icône de MachinCast
	En tant qu'administrateur système,
	je veux que le lecteur s'indique correctement dans le réglage du son du poste,
	afin de comprendre qui fait quoi.

	https://github.com/dascritch/machincast/issues/296, https://github.com/dascritch/machincast/issues/343. Sans rien dire, une sortie GStreamer se présente à PipeWire ou à
	PulseAudio sous le nom de l'interpréteur, « Python 3.14 ». machincast.audio.create_output présente donc chaque sortie
	(Presentation) : le nom du programme (client-name, application.name), le nom de son flux (media.name), et l'icône
	« machincast » (application.icon-name pour PipeWire, application.icon_name pour PulseAudio), qu'install.sh installe
	dans le thème d'icônes du compte : le réglage du son de Plasma ne montre qu'une icône du thème. Une sortie ALSA ou
	factice n'a rien à présenter.

	Plan du scénario: La sortie d'un programme se présente sous son nom, celui de son flux, et l'icône de MachinCast
		Quand je crée la sortie « <sortie> » de <programme>
		Alors la sortie se présente comme « <nom> », pour le flux « <flux> », avec l'icône « machincast »

		Exemples:
			| sortie     | programme              | nom                     | flux        |
			| pipewire   | Machin player         | MachinCast lecteur      | Antenne     |
			| pulseaudio | Machin player         | MachinCast lecteur      | Antenne     |
			| pipewire   | la pré-écoute          | MachinCast interface    | Pré-écoute  |
			| pulseaudio | la pré-écoute          | MachinCast interface    | Pré-écoute  |
			| pipewire   | l'essai de la sortie   | MachinCast installation | Son de test |

	Plan du scénario: Une sortie ALSA ou factice n'a rien à présenter
		Quand je crée la sortie « <sortie> » de Machin player
		Alors la sortie est créée, sans présentation

		Exemples:
			| sortie  |
			| alsa    |
			| dummy   |

	Plan du scénario: L'écoute de l'antenne, dans l'interface, se présente sous le nom de l'interface
		https://github.com/dascritch/machincast/issues/343. La source qui relève les niveaux de l'antenne pour le
		vumètre est un flux de l'interface : sans présentation, pw-top la nommait « python3.14 ».

		Quand je crée l'écoute de l'antenne « <sortie> »
		Alors la source se présente comme « MachinCast interface », pour le flux « Écoute de l'antenne », avec l'icône « machincast »

		Exemples:
			| sortie     |
			| pipewire   |
			| pulseaudio |

	Scénario: L'écoute de l'antenne présentée écoute toujours la sortie de l'antenne
		Quand je crée l'écoute de l'antenne « pipewire »
		Alors la source écoute la sortie de son périphérique (stream.capture.sink)

	Plan du scénario: Un binaire se nomme auprès de GLib, pour tout client du serveur audio qu'il crée
		https://github.com/dascritch/machincast/issues/343. Un client que MachinCast ne présente pas lui-même, comme
		celui qui liste les périphériques, prend le nom de l'application de GLib, sinon celui de l'interpréteur.

		Quand <binaire> se nomme
		Alors GLib le nomme « <nom> », du programme « <binaire> »

		Exemples:
			| binaire          | nom                  |
			| Machin_player    | MachinCast lecteur   |
			| Machin_cast      | MachinCast envois    |
			| Machin_interface | MachinCast interface |

	Scénario: Un processus qui se nomme deux fois garde son premier nom d'application, sans avertissement de GLib
		https://github.com/dascritch/machincast/issues/619 : GLib n'accepte qu'un nom d'application par processus, et
		avertit à chaque nouvel essai ; les scénarios lancent plusieurs binaires dans le même processus.

		Quand Machin_player, puis Machin_interface, se nomment dans le même processus
		Alors GLib le nomme « MachinCast lecteur », du programme « Machin_interface »
		Et GLib n'a rien averti

	Scénario: Machin_player, Machin_cast et Machin_interface se nomment dès leur lancement
		Alors la fonction run de Machin_player, de Machin_cast et de Machin_interface commence par se nommer

	Plan du scénario: Le nœud PipeWire d'un flux porte le nom de son programme et de son flux, pas celui de l'interpréteur
		https://github.com/dascritch/machincast/issues/855. PipeWire nomme le nœud d'un flux, et donc ses ports, d'après
		le nom du processus (« python ») tant que node.name n'est pas donné : pw-link et les graphes de connexions
		montraient « python:capture_FL ». Le nom de nœud est celui du programme et de son flux, sans espace ni accent.

		Quand je crée la sortie « pipewire » de <programme>
		Alors le nœud PipeWire du flux se nomme « <nœud> », décrit « <description> »

		Exemples:
			| programme            | nœud                                    | description                                     |
			| Machin player       | MachinCast_lecteur.Antenne              | MachinCast lecteur : Antenne                   |
			| la pré-écoute        | MachinCast_interface.Pre_ecoute         | MachinCast interface : Pré-écoute              |
			| l'essai de la sortie | MachinCast_installation.Son_de_test     | MachinCast installation : Son de test          |

	Scénario: La capture de l'antenne par le streaming a son nœud PipeWire, et ne perd pas son écoute de la sortie
		Quand je crée la capture du streaming « pipewire »
		Alors le nœud PipeWire de la source se nomme « MachinCast_envois.Stream », décrit « MachinCast envois : Stream »
		Et la source écoute la sortie de son périphérique (stream.capture.sink)

	Plan du scénario: Sous PipeWire, <capture> réserve assez de tampons pour ne perdre aucun son
		https://github.com/dascritch/machincast/issues/1248. Le greffon n'en réserve que deux : pendant que la
		sortie attend l'heure de jouer, PipeWire n'a plus où écrire, et jette le son. Une entrée se jouait hachée, un
		quart du son perdu, douze fois par seconde. audio.capture_buffers en règle le nombre
		(https://github.com/dascritch/machincast/issues/1255).

		Quand je crée <capture> sous PipeWire, avec 24 tampons
		Alors la source réserve 24 tampons

		Exemples:
			| capture                                   |
			| l'écoute de l'antenne                     |
			| le VU-mètre et la pré-écoute d'une entrée |
			| la voie d'antenne d'une entrée            |

	Scénario: PipeWire reçoit aussi le nom et l'icône pour le programme, pas seulement pour son flux
		Quand je crée la sortie « pipewire » de Machin player
		Alors les propriétés du client PipeWire de la sortie nomment « MachinCast lecteur », avec l'icône « machincast »

	Scénario: Machin player, la pré-écoute et l'essai de la sortie présentent leurs sorties
		Alors chaque appel à create_output, hors des tests, passe une présentation

	Scénario: install.sh installe l'icône de MachinCast dans le thème d'icônes du compte, sous le nom qu'annoncent les sorties
		Alors install.sh installe l'icône de MachinCast en « icons/hicolor/512x512/apps/machincast.png » du compte

	Plan du scénario: Le réglage du son du poste, déjà ouvert, voit <binaire> sous son nom dès sa connexion
		https://github.com/dascritch/machincast/issues/1113. PipeWire nomme d'abord un client d'après son exécutable,
		« python3.14 », et n'annonce pas qu'il change de nom : Plasma gardait le premier.

		Étant donné un vrai PipeWire, avec la sortie « antenne »
		Et un programme déjà connecté, qui note le nom de chaque client à son arrivée
		Quand <binaire> y joue un son
		Alors il a noté « <nom> », et jamais le nom de l'interpréteur

		Exemples:
			| binaire          | nom                  |
			| Machin_player    | MachinCast lecteur   |
			| Machin_cast      | MachinCast envois    |
			| Machin_interface | MachinCast interface |

	Plan du scénario: La configuration PipeWire de <binaire> garde tout ce que charge celle du système
		Étant donné la configuration des clients de PipeWire du système
		Alors celle de <binaire> charge les mêmes modules et les mêmes greffons, sous le nom « <nom> »

		Exemples:
			| binaire          | nom                  |
			| Machin_player    | MachinCast lecteur   |
			| Machin_cast      | MachinCast envois    |
			| Machin_interface | MachinCast interface |
