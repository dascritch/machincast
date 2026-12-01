# language: fr
Fonctionnalité: Paramètres en base, secrets chiffrés
	En tant qu'administrateur de la station,
	je veux que les réglages des plugins soient en base, leurs secrets chiffrés par une clé qui reste dans machincast.toml,
	afin de déployer les postes par Ansible sans laisser un mot de passe en clair, ni dans la base, ni dans le fichier.

	https://github.com/dascritch/machincast/issues/123 : la table parameters a une ligne par portée (le plugin) et par
	nom (le canal), ses réglages en clair (public) et ses secrets, chiffrés par pgcrypto (secret). La clé est
	parameters.key, dans machincast.toml. L'installation y importe les sections [parameters.<portée>.<nom>] du
	fichier, puis en retire les secrets.

	# ─── La table ────────────────────────────────────────────

	Scénario: Les secrets d'un paramètre sont chiffrés en base, lisibles avec la clé
		Étant donné une base de test vide
		Quand l'interface enregistre le paramètre « push »/« rds_fm » avec la clé « une-cle-de-chiffrement-de-32-caracteres » :
			| partie | clé      | valeur                   |
			| public | url      | https://rds.example/push |
			| secret | password | motdepasse-tres-secret   |
		Alors la colonne secret de « push »/« rds_fm » ne contient pas « motdepasse-tres-secret »
		Et la diffusion lit le paramètre « push »/« rds_fm » avec la clé « une-cle-de-chiffrement-de-32-caracteres » :
			| partie | clé      | valeur                   |
			| public | url      | https://rds.example/push |
			| secret | password | motdepasse-tres-secret   |

	Scénario: Une autre clé ne lit pas les secrets
		Étant donné une base de test vide
		Et le paramètre « push »/« rds_fm » enregistré avec la clé « une-cle-de-chiffrement-de-32-caracteres », et le secret « password » = « motdepasse »
		Quand la diffusion lit le paramètre « push »/« rds_fm » avec la clé « une-autre-cle-de-chiffrement-de-32-car »
		Alors la lecture échoue : la clé de chiffrement ne lit pas les secrets

	Scénario: Un nouvel enregistrement garde les secrets qu'il ne change pas, et retire ceux qu'il vide
		Étant donné une base de test vide
		Et le paramètre « push »/« rds_fm » enregistré avec la clé « une-cle-de-chiffrement-de-32-caracteres », et le secret « password » = « motdepasse »
		Quand l'interface enregistre le paramètre « push »/« rds_fm » avec la clé « une-cle-de-chiffrement-de-32-caracteres » :
			| partie | clé   | valeur |
			| secret | token | jeton  |
		Alors la diffusion lit le paramètre « push »/« rds_fm » avec la clé « une-cle-de-chiffrement-de-32-caracteres » :
			| partie | clé      | valeur     |
			| secret | password | motdepasse |
			| secret | token    | jeton      |
		Quand l'interface retire le secret « password » du paramètre « push »/« rds_fm » avec la clé « une-cle-de-chiffrement-de-32-caracteres »
		Alors la diffusion lit le paramètre « push »/« rds_fm » avec la clé « une-cle-de-chiffrement-de-32-caracteres » :
			| partie | clé   | valeur |
			| secret | token | jeton  |

	Scénario: Sans clé, un secret ne s'enregistre pas ; un paramètre sans secret, si
		Étant donné une base de test vide
		Quand l'interface enregistre, sans clé, le paramètre « push »/« rds_fm » avec le secret « password » = « motdepasse »
		Alors l'enregistrement est refusé : il manque la clé parameters.key de machincast.toml
		Quand l'interface enregistre, sans clé, le paramètre « push »/« rds_fm » avec l'adresse « https://rds.example/push »
		Alors la diffusion lit, sans clé, le paramètre « push »/« rds_fm » avec l'adresse « https://rds.example/push », sans secret

	Plan du scénario: La table refuse une portée ou un nom invalide, et des réglages qui ne sont pas un objet
		Étant donné une base de test vide
		Alors la base refuse le paramètre de portée « <portée> », de nom « <nom> », aux réglages <réglages>

		Exemples:
			| portée   | nom        | réglages |
			| push     | rds fm     | {}       |
			| pu/sh    | rds_fm     | {}       |
			| push     | rds_fm     | []       |
			| push     | rds_fm     | "texte"  |

	Scénario: L'interface supprime un paramètre
		Étant donné une base de test vide
		Et le paramètre « push »/« rds_fm » enregistré avec la clé « une-cle-de-chiffrement-de-32-caracteres », et le secret « password » = « motdepasse »
		Quand l'interface supprime le paramètre « push »/« rds_fm »
		Alors la portée « push » n'a plus de paramètre

	# ─── Import à l'installation ─────────────────────────────

	Scénario: L'installation importe les paramètres de machincast.toml, puis en retire les secrets, ses commentaires gardés
		Étant donné une base de test vide
		Et le jour du « 2026-12-01 »
		Et un fichier de configuration valide, complété de :
			"""
			[parameters]
			key = "une-cle-de-chiffrement-de-32-caracteres"

			[parameters.push.rds_fm]
			# Le prestataire du RDS.
			url = "https://rds.example/push"
			attempts = 3

			[parameters.push.rds_fm.secret]
			# Fourni par le prestataire.
			password = "motdepasse-tres-secret"
			"""
		Quand l'installation importe les paramètres du fichier dans la base de test
		Alors la diffusion lit le paramètre « push »/« rds_fm » avec la clé « une-cle-de-chiffrement-de-32-caracteres » :
			| partie | clé      | valeur                   |
			| public | attempts | 3                        |
			| public | url      | https://rds.example/push |
			| secret | password | motdepasse-tres-secret   |
		Et le fichier ne contient plus « motdepasse-tres-secret »
		Et la section [parameters.push.rds_fm.secret] du fichier est :
			"""
			[parameters.push.rds_fm.secret]
			# Fourni par le prestataire.
			# password : enregistré chiffré en base le 2026-12-01, retiré de ce fichier
			"""
		Et le fichier contient « # Le prestataire du RDS. »
		Et le fichier est dans la liste des fichiers de MachinCast

	Scénario: Un nouvel import garde en base les secrets déjà retirés du fichier, et reprend ses réglages en clair
		Étant donné une base de test vide
		Et le jour du « 2026-12-01 »
		Et un fichier de configuration valide, complété de :
			"""
			[parameters]
			key = "une-cle-de-chiffrement-de-32-caracteres"

			[parameters.push.rds_fm]
			url = "https://rds.example/push"

			[parameters.push.rds_fm.secret]
			password = "motdepasse-tres-secret"
			"""
		Et l'installation a importé les paramètres du fichier dans la base de test
		Et la clé "parameters.push.rds_fm.url" du fichier vaut "https://rds.example/v2"
		Quand l'installation importe les paramètres du fichier dans la base de test
		Alors la diffusion lit le paramètre « push »/« rds_fm » avec la clé « une-cle-de-chiffrement-de-32-caracteres » :
			| partie | clé      | valeur                 |
			| public | url      | https://rds.example/v2 |
			| secret | password | motdepasse-tres-secret |

	Scénario: Sans clé dans le fichier, l'installation en crée une, au hasard, avant d'importer
		Étant donné une base de test vide
		Et un fichier de configuration valide, complété de :
			"""
			[parameters.push.rds_fm.secret]
			token = "jeton"
			"""
		Quand l'installation importe les paramètres du fichier dans la base de test
		Alors le fichier a une clé parameters.key de 64 caractères
		Et la diffusion lit le paramètre « push »/« rds_fm » avec la clé du fichier :
			| partie | clé   | valeur |
			| secret | token | jeton  |

	# ─── Relecture au démarrage ─────────────────────────────

	Plan du scénario: Au démarrage, Machin player et Machin interface relisent un paramètre du fichier plus récent que sa ligne en base
		Étant donné une base de test vide
		Et le jour du « 2026-12-01 »
		Et un fichier de configuration valide, complété de :
			"""
			[parameters]
			key = "une-cle-de-chiffrement-de-32-caracteres"

			[parameters.push.rds_fm]
			url = "https://rds.example/v2"

			[parameters.push.rds_fm.secret]
			token = "nouveau-jeton"
			"""
		Et le paramètre « push »/« rds_fm » enregistré avec la clé « une-cle-de-chiffrement-de-32-caracteres », et le secret « password » = « motdepasse »
		Et la ligne de « push »/« rds_fm » date d'avant le fichier
		Quand <programme> démarre avec ce fichier
		Alors la diffusion lit le paramètre « push »/« rds_fm » avec la clé « une-cle-de-chiffrement-de-32-caracteres » :
			| partie | clé      | valeur                 |
			| public | url      | https://rds.example/v2 |
			| secret | password | motdepasse             |
			| secret | token    | nouveau-jeton          |
		Et le fichier ne contient plus « nouveau-jeton »
		Quand <programme> démarre avec ce fichier
		Alors la ligne de « push »/« rds_fm » n'a pas été réécrite

		Exemples:
			| programme        |
			| Machin player    |
			| Machin interface |

	Scénario: Un paramètre enregistré en base après le fichier n'est pas remplacé par le fichier
		https://github.com/dascritch/machincast/issues/123 : un canal réglé dans l'interface garde ses réglages, tant que
		le fichier ne change pas après lui.

		Étant donné une base de test vide
		Et un fichier de configuration valide, complété de :
			"""
			[parameters]
			key = "une-cle-de-chiffrement-de-32-caracteres"

			[parameters.push.rds_fm]
			url = "https://rds.example/fichier"
			"""
		Et le fichier date d'hier
		Et l'interface enregistre le paramètre « push »/« rds_fm » avec la clé « une-cle-de-chiffrement-de-32-caracteres » :
			| partie | clé | valeur                      |
			| public | url | https://rds.example/fenetre |
		Quand Machin player démarre avec ce fichier
		Et l'installation importe les paramètres du fichier dans la base de test
		Alors la diffusion lit le paramètre « push »/« rds_fm » avec la clé « une-cle-de-chiffrement-de-32-caracteres » :
			| partie | clé | valeur                      |
			| public | url | https://rds.example/fenetre |

	Scénario: Au démarrage, un fichier que le programme ne peut pas écrire garde ses secrets, et le journal dit de lancer ./install.sh
		Étant donné une base de test vide
		Et un fichier de configuration valide, complété de :
			"""
			[parameters]
			key = "une-cle-de-chiffrement-de-32-caracteres"

			[parameters.push.rds_fm.secret]
			token = "jeton"
			"""
		Et le fichier ne peut pas être écrit par le programme
		Quand Machin player démarre avec ce fichier
		Alors la diffusion lit le paramètre « push »/« rds_fm » avec la clé « une-cle-de-chiffrement-de-32-caracteres » :
			| partie | clé   | valeur |
			| secret | token | jeton  |
		Et le fichier contient « token = "jeton" »
		Et le journal avertit : « encore dans » et « ./install.sh »

	Scénario: Au démarrage, sans clé des secrets, seuls les réglages en clair sont relus, et le journal le dit
		Étant donné une base de test vide
		Et un fichier de configuration valide, complété de :
			"""
			[parameters.push.rds_fm]
			url = "https://rds.example/push"

			[parameters.push.rds_fm.secret]
			token = "jeton"
			"""
		Quand Machin player démarre avec ce fichier
		Alors la diffusion lit, sans clé, le paramètre « push »/« rds_fm » avec l'adresse « https://rds.example/push », sans secret
		Et le fichier contient « token = "jeton" »
		Et le journal avertit : « parameters.key » et « ./install.sh »
