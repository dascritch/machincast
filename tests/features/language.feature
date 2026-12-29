# language: fr
Fonctionnalité: Langue des messages
	En tant qu'opérateur d'une radio, francophone ou non,
	je veux que MachinCast me parle dans la langue de ma session,
	afin de comprendre ses messages, son aide et son interface sans traduire moi-même
	(https://github.com/dascritch/machincast/issues/360).

	Le code écrit ses messages en anglais ; le catalogue français les traduit. Les scénarios se jouent en français.

	Plan du scénario: La langue est celle de la session, l'anglais à défaut
		Étant donné les variables de langue « <variables> »
		Alors la langue des messages est « <langue> »

		Exemples:
			| variables                          | langue |
			| LANG=fr_FR.UTF-8                   | fr     |
			| LANG=en_GB.UTF-8                   | en     |
			| LANG=de_DE.UTF-8                   | en     |
			| LANG=C.UTF-8                       | en     |
			|                                    | en     |
			| LC_ALL=fr_CA.UTF-8 LANG=en_US.UTF-8 | fr     |
			| LC_MESSAGES=fr_BE LANG=en_US        | fr     |
			| LANGUAGE=de:fr LANG=en_US.UTF-8     | fr     |
			| LANGUAGE=en LANG=fr_FR.UTF-8        | en     |

	Plan du scénario: Un binaire parle la langue de sa session
		Quand je demande l'aide de Machin_player dans une session « <variables> »
		Alors l'aide commence par « <début> »

		Exemples:
			| variables        | début                                                                   |
			| LANG=fr_FR.UTF-8 | Lit les événements programmés et les diffuse sur la sortie audio       |
			| LANG=en_US.UTF-8 | Reads the programmed events and broadcasts them on the configured audio |
			| LANG=es_ES.UTF-8 | Reads the programmed events and broadcasts them on the configured audio |

	Plan du scénario: L'interface traduit ses écrans dans la langue de la session
		Quand j'ouvre les préférences de l'interface dans une session « <variables> »
		Alors leur titre est « <titre> »

		Exemples:
			| variables        | titre       |
			| LANG=fr_FR.UTF-8 | Préférences |
			| LANG=en_US.UTF-8 | Preferences |

	Plan du scénario: Les états d'un sonore se nomment dans la langue de la session, au journal comme dans la liste
		https://github.com/dascritch/machincast/issues/567 : « actif » était écrit en français, sans traduction.
		Quand je demande les noms des états d'un sonore dans une session « <variables> »
		Alors l'indexeur et la liste des sonores les nomment <noms>

		Exemples:
			| variables        | noms                                                                                                           |
			| LANG=en_US.UTF-8 | « preview », « scheduled », « active », « disabled », « expired », « corrupt », « unsupported », « missing »   |
			| LANG=fr_FR.UTF-8 | « aperçu », « programmé », « actif », « désactivé », « expiré », « erroné », « non supporté », « introuvable » |

	Plan du scénario: Les libellés et les nombres de l'interface suivent la langue de la session
		https://github.com/dascritch/machincast/issues/768 : « fichier », « secours », « commence » et les nombres à la
		française restaient tels quels dans l'interface en anglais, comme « G » et « D » sous le VU-mètre.
		Quand je demande les libellés et les nombres de l'interface dans une session « <variables> »
		Alors les types d'un sonore se nomment <types>
		Et la priorité de secours se nomme « <secours> »
		Et le fondu qui commence au silence détecté se dit « <commence> »
		Et 10 secondes s'écrivent « <champ> » dans un champ de durée
		Et 40 secondes s'écrivent « <frise> » sur une frise
		Et 44100 Hz s'écrivent « <fréquence> » dans la pré-écoute
		Et les canaux du VU-mètre se nomment « <canaux> »

		Exemples:
			| variables        | types                  | secours  | commence | champ | frise   | fréquence | canaux |
			| LANG=en_US.UTF-8 | « file », « stream »    | fallback | starts   | 10.0  | 0:40.00 | 44,100 Hz | L, R   |
			| LANG=fr_FR.UTF-8 | « fichier », « stream » | secours  | commence | 10,0  | 0:40,00 | 44 100 Hz | G, D   |

	Plan du scénario: L'aide et la documentation que MachinCast ouvre sont dans la langue de la session
		https://github.com/dascritch/machincast/issues/769 : l'interface ouvrait toujours la documentation française.
		Quand je demande l'aide et la documentation que MachinCast ouvre dans une session « <variables> »
		Alors le guide de l'antenne est « <guide> »
		Et la page d'aide de la liste des banques est « <aide> »
		Et l'aide contextuelle de l'heure dit « <infobulle> »
		Et la spécification de l'intranet est « <spécification> »
		Et la case des rediffusions du plugin push se nomme « <case> »

		Exemples:
			| variables        | guide                        | aide                                     | infobulle                                                           | spécification                       | case                                                                  |
			| LANG=en_US.UTF-8 | doc/en/utilisateur/README.md | doc/en/utilisateur/aide/liste-banques.md | the time of the computer, to the second, in display digits; its tooltip gives the date. | doc/en/spec/13-intranet-et-api.md   | Mark the reruns: “(rerun of 02/12/2026)” in the models               |
			| LANG=fr_FR.UTF-8 | doc/fr/utilisateur/README.md | doc/fr/utilisateur/aide/liste-banques.md | l'heure du poste, à la seconde, en chiffres d'afficheur ; son infobulle donne la date.       | doc/fr/spec/13-intranet-et-api.md   | Signaler les rediffusions : « (rediffusion du 02/12/2026) » dans les modèles |

	Scénario: Un message du log, gardé en anglais, se traduit à l'affichage
		Alors le message « dropped stream » du log s'affiche « flux tombé »
		Et le message « No stream follows it. » du log s'affiche « Aucun stream ne le suit. »
		Et le message « purge of database radio, beyond 30 days (before 2026-10-20 12:00): 2 plays of the airplay, 1 line of the log, 0 sound erased » du log s'affiche « purge de la base radio, au-delà de 30 jours (avant le 20/10/2026 à 12:00) : 2 passages de l'airplay, 1 ligne du log, 0 sonore effacés »
		Et le message « a message that no catalogue knows » du log s'affiche « a message that no catalogue knows »

	Scénario: Un message qui envoie vers une entrée de menu cite une entrée qui existe
		https://github.com/dascritch/machincast/issues/975 : « Maintenance → Exporter la base… » cite l'entrée telle que le menu
		l'écrit, dans chaque langue ; sinon, qui lit le message cherche une entrée introuvable.
		Alors chaque entrée de menu que cite un message existe, sous le même nom, dans chaque langue

	Scénario: Le catalogue français est à jour et complet
		Quand je vérifie les catalogues de traduction
		Alors la vérification réussit
		Et chaque traduction garde les champs de son message

	Plan du scénario: Un message qui passe au pluriel, ou au singulier, compte aussitôt comme non traduit
		https://github.com/dascritch/machincast/issues/1240. Sa traduction, d'une autre forme, ne lui sert plus.
		Étant donné un catalogue français où « {count} sound » est traduit <avant>
		Quand l'outil met à jour ce catalogue, le message étant <maintenant> dans le code
		Alors l'outil compte <non_traduits> message non traduit
		Quand l'outil met à jour ce catalogue, le message étant <maintenant> dans le code
		Alors l'outil compte <non_traduits> message non traduit

		Exemples:
			| avant        | maintenant   | non_traduits |
			| au singulier | au pluriel   | 1            |
			| au pluriel   | au singulier | 1            |
			| au singulier | au singulier | 0            |
			| au pluriel   | au pluriel   | 0            |

	# ─── Langue des services (https://github.com/dascritch/machincast/issues/855) ───

	Plan du scénario: Machin player et Machin webserver se relancent dans la langue du service, quand elle diffère de celle de leur session
		https://github.com/dascritch/machincast/issues/855. Le technicien radio a pu installer le poste en anglais : la
		clé service.language de la configuration, réglée dans le Paramètres du service, donne la langue de leurs messages,
		de l'intranet et des envois des plugins, sans toucher à la locale du poste. Les textes traduits à l'import des
		modules se lisent avant la configuration : le service se relance, une fois, avec LANGUAGE.

		Étant donné les variables de langue « <session> »
		Quand <binaire> se lance avec la clé service.language à « <réglage> »
		Alors <résultat>

		Exemples:
			| session          | binaire           | réglage | résultat                                                       |
			| LANG=en_US.UTF-8 | Machin_player     | fr      | il se relance avec LANGUAGE=fr                                 |
			| LANG=en_US.UTF-8 | Machin_webserver  | fr      | il se relance avec LANGUAGE=fr                                 |
			| LANG=fr_FR.UTF-8 | Machin_player     | en      | il se relance avec LANGUAGE=en                                 |
			| LANG=en_US.UTF-8 | Machin_player     | system  | il ne se relance pas                                           |
			| LANG=fr_FR.UTF-8 | Machin_player     | fr      | il ne se relance pas                                           |
			| LANG=en_US.UTF-8 | Machin_interface  | fr      | il ne se relance pas                                           |
			| LANG=en_US.UTF-8 | Machin_indexer    | fr      | il ne se relance pas                                           |

	Scénario: Un service déjà relancé pour sa langue ne se relance jamais une seconde fois
		Étant donné les variables de langue « LANG=en_US.UTF-8 LANGUAGE=fr »
		Quand Machin_player se lance avec la clé service.language à « fr »
		Alors il ne se relance pas


	Scénario: Un message se retrouve sous son nom anglais et sous sa traduction dans chaque langue
		https://github.com/dascritch/machincast/issues/825 : un élément créé dans une langue se reconnaît dans une autre.

		Quand je cherche les noms du message « Station identifier »
		Alors les noms trouvés sont « Station identifier » et « Identifiant station »
