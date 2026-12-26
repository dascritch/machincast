# language: fr
Fonctionnalité: Règles du moniteur de l'antenne
	En tant que technicien d'antenne,
	je veux que le VU-mètre se relève seul d'un port qui se fige, ralentit ou se ferme,
	afin de ne jamais croire à un son qui n'est plus celui de l'antenne.

	https://github.com/dascritch/machincast/issues/1015 : ces règles se vérifient sans GStreamer ni carte son. L'écoute est
	une doublure en mémoire, l'horloge est fictive, et le scénario relève le port toutes les 50 ms, comme l'interface.
	vu_meter.feature les montre à l'écran, sur un vrai signal de test.

	Contexte:
		Étant donné un moniteur de l'antenne sur un port en mémoire

	Scénario: Un port qui ne donne plus rien pendant 3 secondes est gelé, et sera rouvert
		https://github.com/dascritch/machincast/issues/311 : il ne dit ni erreur ni fin.

		Quand le port donne tous ses relevés pendant 4 secondes
		Et le port ne donne aucun relevé pendant 2,9 secondes
		Alors le moniteur est disponible, avec 2 canaux
		Quand le port ne donne aucun relevé pendant 0,2 seconde
		Alors le moniteur dit « Indisponible : le port de monitoring ne donne plus rien depuis 3 secondes. »
		Et le moniteur n'a plus de niveaux, et rouvrira le port
		Quand le moniteur rouvre le port
		Et le port donne tous ses relevés pendant 1 seconde
		Alors le moniteur est disponible, avec 2 canaux
		Et 2 écoutes ont été ouvertes, une seule l'est encore

	Plan du scénario: Un port ralenti est remplacé, sans que le VU-mètre s'éteigne
		https://github.com/dascritch/machincast/issues/627, https://github.com/dascritch/machincast/issues/1054 : moins de
		80 % des relevés attendus en 2 secondes. Trois sur cinq, c'est ce qui reste après une pré-écoute de l'antenne. Un
		VU-mètre éteint, même un instant, se lirait comme un blanc à l'antenne.

		Étant donné un prochain port qui tarde à donner du son
		Quand le port donne <rythme> pendant 3 secondes
		Alors 2 écoutes ont été ouvertes, 2 le sont encore
		Quand le prochain port donne du son
		Et le port donne tous ses relevés pendant 3 secondes
		Alors le moniteur est disponible, avec 2 canaux
		Et 2 écoutes ont été ouvertes, une seule l'est encore
		Et le VU-mètre ne s'est jamais éteint

		Exemples:
			| rythme                 |
			| un relevé sur quatre   |
			| trois relevés sur cinq |

	Scénario: Un port ralenti dont le remplaçant se ferme continue de servir
		Étant donné un prochain port qui se ferme en disant « Indisponible : périphérique occupé »
		Quand le port donne trois relevés sur cinq pendant 20 secondes
		Alors le moniteur est disponible, avec 2 canaux
		Et 4 écoutes ont été ouvertes, une seule l'est encore
		Et le VU-mètre ne s'est jamais éteint

	Scénario: Un port ralenti dont le remplaçant ne donne jamais de son continue de servir
		Étant donné un prochain port qui tarde à donner du son
		Quand le port donne trois relevés sur cinq pendant 20 secondes
		Alors le moniteur est disponible, avec 2 canaux
		Et 4 écoutes ont été ouvertes, une seule l'est encore
		Et le VU-mètre ne s'est jamais éteint

	Scénario: Un port ralenti que le poste ne peut pas remplacer continue de servir
		Étant donné un poste qui n'ouvre plus aucun port
		Quand le port donne trois relevés sur cinq pendant 20 secondes
		Alors le moniteur est disponible, avec 2 canaux
		Et 1 écoute a été ouverte
		Et le VU-mètre ne s'est jamais éteint

	Scénario: La veille ferme aussi le remplaçant d'un port ralenti
		Étant donné un prochain port qui tarde à donner du son
		Quand le port donne trois relevés sur cinq pendant 3 secondes
		Et la session se met en veille
		Alors 2 écoutes ont été ouvertes, 0 le sont encore

	Scénario: Un port presque à son rythme n'est pas remplacé
		Quand le port donne neuf relevés sur dix pendant 10 secondes
		Alors le moniteur est disponible, avec 2 canaux
		Et 1 écoute a été ouverte

	Scénario: Un port toujours ralenti n'est remplacé que 3 fois d'affilée
		Quand le port donne un relevé sur quatre pendant 20 secondes
		Alors le moniteur est disponible, avec 2 canaux
		Et 4 écoutes ont été ouvertes, une seule l'est encore
		Et le VU-mètre ne s'est jamais éteint

	Scénario: Un port qui se ferme est dit indisponible, et sera rouvert
		Quand le port se ferme en disant « Indisponible : périphérique débranché »
		Alors le moniteur dit « Indisponible : périphérique débranché »
		Et le moniteur n'a plus de niveaux, et rouvrira le port

	Scénario: Un port qui ne libère pas son périphérique n'en fait ouvrir aucun autre
		https://github.com/dascritch/machincast/issues/346

		Étant donné un serveur audio qui ne libère plus les périphériques
		Quand le port se ferme en disant « Indisponible : périphérique débranché »
		Et le moniteur rouvre le port
		Alors le moniteur dit « Indisponible : le port de monitoring précédent ne s'est pas encore fermé. »
		Et 1 écoute a été ouverte
		Quand le serveur audio libère de nouveau les périphériques
		Et le moniteur rouvre le port
		Alors 2 écoutes ont été ouvertes, une seule l'est encore

	Scénario: En veille, le port reste fermé, sans nouvel essai
		Quand la session se met en veille
		Alors le moniteur dit « En pause : session verrouillée ou économiseur d'écran actif. »
		Et le moniteur ne rouvrira pas le port
		Quand la session revient de veille
		Alors 2 écoutes ont été ouvertes, une seule l'est encore

	Scénario: Une sortie sans port de monitoring n'est pas réessayée
		Quand l'antenne passe à la sortie ALSA
		Alors le moniteur dit « Indisponible avec la sortie ALSA, qui n'a pas de port de monitoring. »
		Et le moniteur ne rouvrira pas le port
