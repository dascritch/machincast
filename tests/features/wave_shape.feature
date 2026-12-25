# language: fr
Fonctionnalité: Règles du calcul d'une forme d'onde
	En tant que programmateur musical,
	je veux que la forme d'onde d'un sonore se calcule sans gêner l'interface,
	afin de régler ses fondus pendant qu'elle apparaît.

	https://github.com/dascritch/machincast/issues/1015 : ces règles se vérifient sans GStreamer, sur un décodage en
	mémoire, qui donne tout de suite ses mesures. timeline.feature et waveform_cache.feature décodent de vrais fichiers.

	Contexte:
		Étant donné un sonore, au décodage en mémoire

	Plan du scénario: Le pas des mesures suit la durée du sonore : 1500 mesures, d'au moins 10 ms chacune
		Étant donné le décodage dit que le fichier dure <lue>
		Quand la forme d'onde est calculée, pour une durée en base <en base>
		Alors elle est complète, avec <mesures> mesures de <pas> secondes
		Et son décodage est fermé

		Exemples:
			| en base       | lue           | mesures | pas  |
			| de 30 s       | 30 s          | 1500    | 0,02 |
			| de 2 s        | 2 s           | 200     | 0,01 |
			| inconnue      | 30 s          | 1500    | 0,02 |
			| inconnue      | rien de connu | 20      | 0,05 |

	Scénario: Un décodage qui échoue rend la forme d'onde indisponible, et dit pourquoi
		Étant donné le décodage échoue en disant « fichier tronqué »
		Quand la forme d'onde est calculée, pour une durée en base de 30 s
		Alors elle est indisponible : « fichier tronqué »
		Et son décodage est fermé

	Scénario: Un fichier disparu ne se décode pas
		Étant donné le fichier du sonore a disparu
		Quand la forme d'onde est calculée, pour une durée en base de 30 s
		Alors elle est indisponible, et aucun décodage n'a été lancé

	Scénario: Une forme d'onde dont l'écran n'a plus besoin ferme son décodage
		Quand la forme d'onde est lancée, puis arrêtée
		Alors son décodage est fermé
