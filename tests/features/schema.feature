# language: fr
Fonctionnalité: Schéma de la base de données
	En tant que développeur de MachinCast,
	je veux que les migrations yoyo créent toutes les tables de la spécification,
	afin que la base de production et la base de test aient un schéma strictement identique.

	Un schéma initial, 0001.initial-schema, aux noms anglais (https://github.com/dascritch/machincast/issues/358), seule
	migration : les migrations 0002 à 0007 l'ont rejointe, MachinCast étant encore en alpha
	(https://github.com/dascritch/machincast/issues/381). Une base de l'ancien schéma, aux noms français, n'est plus
	reconnue (https://github.com/dascritch/machincast/issues/384) : elle se recrée.

	Contexte:
		Étant donné une base de test vide où les migrations sont appliquées

	Scénario: Les migrations créent toutes les tables
		Alors la base contient les tables :
			| table            |
			| sounds           |
			| feeds            |
			| banks            |
			| bank_directories |
			| bank_sounds      |
			| events           |
			| event_items      |
			| event_skips      |
			| sequences        |
			| sequence_items   |
			| airplay          |
			| log              |
			| api_users        |
			| api_browsers     |
			| parameters       |
			| api_sessions     |
			| tag_types        |
			| tags             |
			| sound_tags       |

	Scénario: La purge entre deux scénarios vide chaque table, et remet les identifiants à 1
		https://github.com/dascritch/machincast/issues/280 : la purge vide table par table (tests.database_fixtures.PURGE_ORDER),
		dans un ordre qui respecte les clés étrangères.

		Étant donné les éléments de référence en base
		Quand la base est purgée comme entre deux scénarios
		Alors la purge connaît chaque table de machincast.database.TABLES
		Et chaque table de la base est vide
		Et un nouveau sonore reçoit l'identifiant 1

	Scénario: Chaque type énuméré créé par les migrations est connu de MachinCast
		Alors les types énumérés de la base sont ceux de machincast.database.TYPES

	Scénario: Un sonore peut ne pas avoir de crossfade paramétré, et 0 seconde en est un
		https://github.com/dascritch/machincast/issues/145
		Étant donné les éléments de référence en base
		Quand j'enregistre dans "sounds" : type = 'file', location = '/a.flac'
		Alors le sonore « /a.flac » a ses crossfades non paramétrés
		Quand j'enregistre dans "sounds" : type = 'file', location = '/b.flac', crossfade_start = '0 s', crossfade_end = '0 s'
		Alors le sonore « /b.flac » a ses crossfades de 0 seconde

	Scénario: Les migrations s'annulent proprement
		Quand j'annule toutes les migrations
		Alors la base ne contient plus aucune table ni aucun type de MachinCast

	Scénario: Une base neuve reçoit le schéma initial, puis les migrations qui l'ont suivi
		https://github.com/dascritch/machincast/issues/381 : les migrations 0002 à 0007 ont rejoint 0001.initial-schema.
		Les suivantes s'y ajoutent : une base de production déjà créée ne repasse pas par 0001
		(https://github.com/dascritch/machincast/issues/392).
		Quand j'annule toutes les migrations
		Et j'applique les migrations
		Alors 28 migrations ont été appliquées
		Et les migrations appliquées à la base de test sont « 0001.initial-schema, 0002.bank-directories-scanned-at, 0003.bank-filename-modes, 0004.bank-table-ascending, 0005.api-users, 0006.api-sessions, 0007.intranet-reading, 0008.api-sessions-acceptance, 0009.log-request-origin, 0010.api-sessions-without-code, 0011.api-second-factor, 0012.properties, 0013.airplay-started-ended, 0014.parameters, 0015.parameters-player-import, 0016.migrations-read, 0017.sound-scheduled, 0018.sound-scheduled-data, 0019.views, 0020.indexes, 0021.tags, 0022.cast-role, 0023.encrypted-totp-key, 0024.cast-reads-incidents, 0025.tag-type-rules, 0026.sound-plays, 0027.sound-creation, 0028.cast-reads-feeds »

	Scénario: Annuler les modes dans l'ordre du nom de fichier ramène ces banques au mode séquentiel
		https://github.com/dascritch/machincast/issues/454
		Quand j'enregistre dans "banks" : internal_name = 'Chroniques', mode = 'filename_ascending'
		Et j'enregistre dans "banks" : internal_name = 'Rappels', mode = 'filename_descending'
		Et j'enregistre dans "banks" : internal_name = 'Tubes', mode = 'random'
		Et j'annule les 26 dernières migrations
		Alors les banques « Chroniques », « Rappels », « Tubes » sont en modes « sequential », « sequential », « random »

	Scénario: Annuler l'ordre ascendant du tableau ramène ces banques à l'ordre descendant, le mode séquentiel
		https://github.com/dascritch/machincast/issues/535
		Quand j'enregistre dans "banks" : internal_name = 'Jingles', mode = 'sequential_ascending'
		Et j'enregistre dans "banks" : internal_name = 'Chroniques', mode = 'filename_ascending'
		Et j'annule les 25 dernières migrations
		Alors les banques « Jingles », « Chroniques » sont en modes « sequential », « filename_ascending »

	Scénario: Annuler le statut programmé rend ces sonores actifs
		https://github.com/dascritch/machincast/issues/962
		Quand j'enregistre dans "sounds" : type = 'file', location = '/a.flac', state = 'scheduled', broadcast_start = '2999-01-01'
		Et j'annule les 12 dernières migrations
		Alors le sonore « /a.flac » est à l'état « active »

	Scénario: Un passage de l'airplay, début et fin, devient une ligne, started_at et ended_at
		https://github.com/dascritch/machincast/issues/674 : la fin rejoint son début ; un début sans fin reste un
		passage sans fin ; une fin sans début, son début purgé, devient le passage, commencé à sa fin moins sa durée.

		Quand j'annule les 16 dernières migrations
		Et j'enregistre dans "airplay" : play_id = '00000000-0000-0000-0000-000000000001', line_type = 'start', logged_at = '2026-10-15 20:00', title = 'Fini'
		Et j'enregistre dans "airplay" : play_id = '00000000-0000-0000-0000-000000000001', line_type = 'end', logged_at = '2026-10-15 20:03', title = 'Fini', played_duration = '3 min', without_incident = true
		Et j'enregistre dans "airplay" : play_id = '00000000-0000-0000-0000-000000000002', line_type = 'start', logged_at = '2026-10-15 20:03', title = 'En cours'
		Et j'enregistre dans "airplay" : play_id = '00000000-0000-0000-0000-000000000003', line_type = 'end', logged_at = '2026-10-15 19:59', title = 'Orphelin', played_duration = '2 min', without_incident = false
		Et j'applique les migrations
		Alors l'airplay a les passages :
			| title    | started_at       | ended_at         | played_duration | without_incident |
			| Fini     | 2026-10-15 20:00 | 2026-10-15 20:03 | 0:03:00         | True             |
			| En cours | 2026-10-15 20:03 |                  |                 |                  |
			| Orphelin | 2026-10-15 19:57 | 2026-10-15 19:59 | 0:02:00         | False            |

	Scénario: Les diffusions d'une base déjà installée se comptent dans son airplay, sans dater les sonores
		https://github.com/dascritch/machincast/issues/1301
		Quand j'annule les 3 dernières migrations
		Et j'enregistre dans "sounds" : type = 'file', location = '/a.flac', modified_at = '2026-10-01 12:00'
		Et j'enregistre dans "sounds" : type = 'file', location = '/b.flac', modified_at = '2026-10-01 12:00'
		Et j'enregistre dans "airplay" : play_id = '00000000-0000-0000-0000-000000000001', sound_id = 1
		Et j'enregistre dans "airplay" : play_id = '00000000-0000-0000-0000-000000000002', sound_id = 1
		Et j'applique les migrations
		Alors les sonores ont les diffusions :
			| location | plays | modified_at      |
			| /a.flac  | 2     | 2026-10-01 12:00 |
			| /b.flac  | 0     | 2026-10-01 12:00 |

	Scénario: Un sonore déjà indexé garde sa date d'indexation comme date de création, sans être daté modifié
		https://github.com/dascritch/machincast/issues/1031
		Quand j'annule les 2 dernières migrations
		Et j'enregistre dans "sounds" : type = 'file', location = '/a.flac', indexed_at = '2026-10-01 08:00', modified_at = '2026-10-02 12:00'
		Et j'enregistre dans "sounds" : type = 'file', location = '/b.flac', modified_at = '2026-10-02 12:00'
		Et j'applique les migrations
		Alors les sonores ont les dates :
			| location | created_at       | modified_at      |
			| /a.flac  | 2026-10-01 08:00 | 2026-10-02 12:00 |
			| /b.flac  |                  | 2026-10-02 12:00 |

	Scénario: Un sonore est daté à son arrivée, d'où qu'il vienne
		https://github.com/dascritch/machincast/issues/1031
		Quand j'enregistre dans "sounds" : type = 'file', location = '/a.flac'
		Alors le sonore « /a.flac » est créé à l'instant

	Scénario: Annuler un passage par ligne rend à chaque passage fini sa ligne de fin
		Quand j'enregistre dans "airplay" : play_id = '00000000-0000-0000-0000-000000000001', started_at = '2026-10-15 20:00', ended_at = '2026-10-15 20:03', title = 'Fini', played_duration = '3 min', without_incident = true
		Et j'enregistre dans "airplay" : play_id = '00000000-0000-0000-0000-000000000002', started_at = '2026-10-15 20:03', title = 'En cours'
		Et j'annule les 16 dernières migrations
		Alors l'airplay d'avant a les lignes :
			| title    | line_type | logged_at        | played_duration |
			| Fini     | start     | 2026-10-15 20:00 |                 |
			| En cours | start     | 2026-10-15 20:03 |                 |
			| Fini     | end       | 2026-10-15 20:03 | 0:03:00         |

	# ─── Connexions (https://github.com/dascritch/machincast/issues/78) ───
	# Le ramasse-miettes est suspendu : une connexion qui n'est pas fermée explicitement reste ouverte.

	Scénario: Appliquer les migrations ne laisse aucune connexion ouverte
		Quand j'applique les migrations, ramasse-miettes suspendu
		Alors aucune connexion supplémentaire à la base de test ne reste ouverte

	Scénario: Annuler les migrations ne laisse aucune connexion ouverte
		Quand j'annule toutes les migrations, ramasse-miettes suspendu
		Alors aucune connexion supplémentaire à la base de test ne reste ouverte

	# ─── Sonores ───────────────────────────────────────────

	Plan du scénario: Un sonore cohérent est accepté
		Étant donné les éléments de référence en base
		Quand j'enregistre dans "sounds" : <valeurs>
		Alors la base accepte l'enregistrement

		Exemples:
			| valeurs                                                                                                       |
			| type = 'file', location = '/musique/a.flac'                                                                   |
			| type = 'file', location = '/musique/e.flac', state = 'expired'                                                |
			| type = 'file', location = '/musique/b.flac', duration = '3 min 12 s'                                          |
			| type = 'stream', stream_url = 'https://flux.exemple/direct?SESSIONID=42'                                      |
			| type = 'stream', feed_id = {feed}                                                                             |
			| type = 'file', location = '/c.mp3', broadcast_start = '2026-11-01', broadcast_end = '2026-11-30'              |
			| type = 'file', location = '/d.ogg', music_metadata = '{"year": 1987, "label": "Disques Exemple"}'            |
			| type = 'file', location = '/e.flac', detected_start = '0 s', detected_end = '2.5 s', silence_detection = true |

	Plan du scénario: Un sonore incohérent est refusé
		Étant donné les éléments de référence en base
		Quand j'enregistre dans "sounds" : <valeurs>
		Alors la base refuse l'enregistrement

		Exemples:
			| valeurs                                                                                           |
			| type = 'disque', location = '/musique/a.flac'                                                     |
			| type = 'file', location = '/musique/a.flac', state = 'inactif'                                    |
			| type = 'file'                                                                                     |
			| type = 'file', location = '/a.flac', stream_url = 'https://flux.exemple'                          |
			| type = 'stream'                                                                                   |
			| type = 'stream', stream_url = 'https://flux.exemple', feed_id = {feed}                            |
			| type = 'stream', stream_url = 'https://flux.exemple', location = '/a.flac'                        |
			| type = 'stream', stream_url = 'https://flux.exemple', duration = '1 min'                          |
			| type = 'file', location = '/a.flac', crossfade_start = '-2 s'                                     |
			| type = 'file', location = '/a.flac', max_plays = 0                                                |
			| type = 'file', location = '/a.flac', broadcast_start = '2026-11-30', broadcast_end = '2026-11-01' |
			| type = 'file', location = '/a.flac', music_metadata = '[1987]'                                    |
			| type = 'file', location = '/a.flac', music_metadata = 'null'                                      |
			| type = 'file', location = '/a.flac', detected_start = '-0.1 s'                                    |
			| type = 'file', location = '/a.flac', detected_end = '-1 s'                                        |
			| type = 'file', location = '/a.flac', silence_detection = NULL                                     |
			| type = 'file', location = '/a.flac', audit_requested = NULL                                       |
			| type = 'file', location = '/a.flac', audited_at = now()                                           |
			| type = 'file', location = '/a.flac', audit_threshold = -40                                        |
			| type = 'file', location = '/a.flac', audited_at = now(), audit_threshold = 0                      |
			| type = 'file', location = '/a.flac', audited_at = now(), audit_threshold = -100.5                 |

	Scénario: Deux sonores ne peuvent pas avoir le même emplacement
		Étant donné les éléments de référence en base
		Quand j'enregistre dans "sounds" : type = 'file', location = '/musique/a.flac'
		Et j'enregistre dans "sounds" : type = 'file', location = '/musique/a.flac'
		Alors la base refuse l'enregistrement

	# ─── Suppression différée (https://github.com/dascritch/machincast/issues/267) ───

	Plan du scénario: Un élément supprimé libère son nom, ou son emplacement, pour un nouvel élément
		Quand j'enregistre dans "<table>" : <valeurs>, deleted_at = now()
		Et j'enregistre dans "<table>" : <valeurs>
		Alors la base accepte l'enregistrement
		Quand j'enregistre dans "<table>" : <valeurs>
		Alors la base refuse l'enregistrement

		Exemples:
			| table      | valeurs                                                         |
			| sounds    | type = 'file', location = '/musique/a.flac'                     |
			| banks    | internal_name = 'Jingles', mode = 'random'                      |
			| sequences  | internal_name = 'Ouverture'                                     |
			| events | internal_name = 'Matinale', priority = 'background_programming' |

	Scénario: La date de modification est tenue à jour
		Étant donné les éléments de référence en base
		Quand je modifie le titre du sonore de référence
		Alors sa date de modification a avancé

	# ─── Comptes de l'intranet ─────────────────────────────

	Plan du scénario: Un compte de l'intranet incohérent est refusé
		https://github.com/dascritch/machincast/issues/537 : un nom qui se tape dans une adresse, unique, et une
		empreinte scrypt, jamais un mot de passe.

		Étant donné les éléments de référence en base
		Quand j'enregistre dans "api_users" : name = 'regie', password_hash = 'scrypt$1'
		Et j'enregistre dans "api_users" : <valeurs>
		Alors la base refuse l'enregistrement

		Exemples:
			| valeurs                                                    |
			| name = 'la regie', password_hash = 'scrypt$1'              |
			| name = 'régie', password_hash = 'scrypt$1'                 |
			| name = '', password_hash = 'scrypt$1'                      |
			| name = 'regie', password_hash = 'scrypt$2'                 |
			| name = 'technique', password_hash = 'tisane-au-micro'      |
			| name = 'technique', password_hash = 'scrypt$1', role = 'admin' |

	Scénario: Une session de l'intranet à valider peut n'avoir pas de code, quand le pupitre suffit
		https://github.com/dascritch/machincast/issues/600
		Étant donné les éléments de référence en base
		Quand j'enregistre dans "api_users" : name = 'regie', password_hash = 'scrypt$1'
		Et j'enregistre dans "api_sessions" : user_id = 1, token_hash = repeat('b', 64), validate_before = now()
		Alors la base accepte l'enregistrement

	Scénario: Annuler les sessions sans code rend invalides celles qui attendent encore
		https://github.com/dascritch/machincast/issues/600
		Étant donné les éléments de référence en base
		Quand j'enregistre dans "api_users" : name = 'regie', password_hash = 'scrypt$1'
		Et j'enregistre dans "api_sessions" : user_id = 1, token_hash = repeat('b', 64), validate_before = now()
		Et j'annule les 19 dernières migrations
		Alors la session de l'intranet sans code est invalide

	Plan du scénario: La clé de l'application d'authentification d'un compte ne s'enregistre que chiffrée
		https://github.com/dascritch/machincast/issues/1156
		Quand j'enregistre dans "api_users" : name = 'regie', password_hash = 'scrypt$1', totp_secret = <clé>
		Alors la base <verdict> l'enregistrement

		Exemples:
			| clé                                                                             | verdict |
			| armor(pgp_sym_encrypt('JBSWY3DPEHPK3PXPJBSWY3DPEHPK3PXP', repeat('x', 32)))      | accepte |
			| 'JBSWY3DPEHPK3PXPJBSWY3DPEHPK3PXP'                                              | refuse  |

	Scénario: Les clés en clair d'une base déjà installée sont effacées, et leurs comptes gardés
		https://github.com/dascritch/machincast/issues/1156 : une migration n'a pas la clé qui les chiffrerait.
		Quand j'annule les 6 dernières migrations
		Et j'enregistre dans "api_users" : name = 'regie', password_hash = 'scrypt$1', totp_secret = 'JBSWY3DPEHPK3PXPJBSWY3DPEHPK3PXP'
		Et j'applique les migrations
		Alors le compte « regie » est gardé, sans application d'authentification

	Plan du scénario: Un navigateur connu d'un compte n'en garde que l'empreinte, unique
		https://github.com/dascritch/machincast/issues/601
		Étant donné les éléments de référence en base
		Quand j'enregistre dans "api_users" : name = 'regie', password_hash = 'scrypt$1'
		Et j'enregistre dans "api_browsers" : user_id = 1, token_hash = repeat('a', 64)
		Et j'enregistre dans "api_browsers" : <valeurs>
		Alors la base <verdict> l'enregistrement

		Exemples:
			| valeurs                                       | verdict |
			| user_id = 1, token_hash = repeat('b', 64)     | accepte |
			| user_id = 1, token_hash = repeat('a', 64)     | refuse  |
			| user_id = 1, token_hash = 'jeton-en-clair'    | refuse  |
			| user_id = 2, token_hash = repeat('b', 64)     | refuse  |

	Plan du scénario: Une session de l'intranet incohérente est refusée
		https://github.com/dascritch/machincast/issues/539 : l'empreinte du jeton, unique, un code à 6 chiffres, s'il y en
		a un (https://github.com/dascritch/machincast/issues/600), le délai de la session à valider, et une limite pour la
		session valide, sans code.

		Étant donné les éléments de référence en base
		Quand j'enregistre dans "api_users" : name = 'regie', password_hash = 'scrypt$1'
		Et j'enregistre dans "api_sessions" : user_id = 1, token_hash = repeat('a', 64), code = '123456', validate_before = now()
		Et j'enregistre dans "api_sessions" : <valeurs>
		Alors la base refuse l'enregistrement

		Exemples:
			| valeurs                                                                                         |
			| user_id = 1, token_hash = repeat('a', 64), code = '654321', validate_before = now()             |
			| user_id = 1, token_hash = 'jeton-en-clair', code = '654321', validate_before = now()            |
			| user_id = 1, token_hash = repeat('b', 64), code = '12345', validate_before = now()              |
			| user_id = 1, token_hash = repeat('b', 64), code = '12a456', validate_before = now()             |
			| user_id = 1, token_hash = repeat('b', 64), code = '123456'                                      |
			| user_id = 1, token_hash = repeat('b', 64), state = 'valid', code = '123456', expires_at = now() |
			| user_id = 1, token_hash = repeat('b', 64), state = 'valid'                                      |
			| user_id = 2, token_hash = repeat('b', 64), code = '123456', validate_before = now()             |

	# ─── Banques ───────────────────────────────────────────

	Plan du scénario: Une banque incohérente est refusée
		Quand j'enregistre dans "banks" : <valeurs>
		Alors la base refuse l'enregistrement

		Exemples:
			| valeurs                                                                                    |
			| internal_name = 'Jingles', mode = 'melange'                                                |
			| internal_name = 'Jingles', mode = 'filename'                                               |
			| mode = 'random'                                                                            |
			| internal_name = 'Jingles', mode = 'random', no_repeat = NULL                               |
			| internal_name = 'Jingles', mode = 'random', crossfade_start = '-1 s'                       |
			| internal_name = 'Jingles', mode = 'random', crossfade_end = '-1 s'                         |
			| internal_name = 'Jingles', mode = 'random', crossfade_start = NULL                         |
			| internal_name = 'Jingles', mode = 'random', crossfade_end_rule = 'toujours'                |
			| internal_name = 'Jingles', mode = 'random', crossfade_start_rule = NULL                    |
			| internal_name = 'Jingles', mode = 'random', min_duration = '0 s'                           |
			| internal_name = 'Jingles', mode = 'random', max_duration = '-1 s'                          |
			| internal_name = 'Jingles', mode = 'random', min_duration = '2 min', max_duration = '1 min' |
			| internal_name = 'Jingles', mode = 'random', silence_detection = NULL                       |

	# https://github.com/dascritch/machincast/issues/63

	Scénario: Une banque n'est pas marquée « ne pas répéter » par défaut
		Étant donné les éléments de référence en base
		Alors la banque de référence n'est pas marquée « ne pas répéter »

	# https://github.com/dascritch/machincast/issues/146

	Scénario: La détection de silence n'est activée par défaut ni pour une banque, ni pour un sonore, qui n'ont aucun silence détecté
		Étant donné les éléments de référence en base
		Alors la banque de référence n'active pas la détection de silence
		Et le sonore de référence n'active pas la détection de silence
		Et le sonore de référence n'a ni début ni fin détectés

	# https://github.com/dascritch/machincast/issues/114

	Scénario: Un sonore n'a pas d'audit complet demandé par défaut
		Étant donné les éléments de référence en base
		Alors le sonore de référence n'a pas d'audit complet demandé

	Scénario: Une banque peut avoir plusieurs répertoires
		Étant donné les éléments de référence en base
		Quand j'enregistre dans "bank_directories" : bank_id = {banque}, directory = '/habillages/hors-saison'
		Et j'enregistre dans "bank_directories" : bank_id = {banque}, directory = '/habillages/hiver'
		Et j'enregistre dans "bank_directories" : bank_id = {banque}, directory = '/habillages/noel'
		Alors la base accepte l'enregistrement

	Scénario: Un même répertoire peut servir à plusieurs banques
		Étant donné les éléments de référence en base
		Et une deuxième banque en base
		Quand j'enregistre dans "bank_directories" : bank_id = {banque}, directory = '/habillages/hors-saison'
		Et j'enregistre dans "bank_directories" : bank_id = {banque2}, directory = '/habillages/hors-saison'
		Alors la base accepte l'enregistrement

	Scénario: Un répertoire ne figure qu'une fois dans une banque
		Étant donné les éléments de référence en base
		Quand j'enregistre dans "bank_directories" : bank_id = {banque}, directory = '/habillages/noel'
		Et j'enregistre dans "bank_directories" : bank_id = {banque}, directory = '/habillages/noel'
		Alors la base refuse l'enregistrement

	Scénario: Un sonore ne figure qu'une fois dans une banque
		Étant donné les éléments de référence en base
		Quand j'enregistre dans "bank_sounds" : bank_id = {banque}, sound_id = {sonore}, position = 1
		Et j'enregistre dans "bank_sounds" : bank_id = {banque}, sound_id = {sonore}, position = 2
		Alors la base refuse l'enregistrement

	Scénario: Deux sonores ne partagent pas la même position dans une banque
		Étant donné les éléments de référence en base
		Et un deuxième sonore en base
		Quand j'enregistre dans "bank_sounds" : bank_id = {banque}, sound_id = {sonore}, position = 1
		Et j'enregistre dans "bank_sounds" : bank_id = {banque}, sound_id = {sonore2}, position = 1
		Alors la base refuse l'enregistrement

	# ─── Événements ────────────────────────────────────────

	Plan du scénario: Un événement cohérent est accepté
		Quand j'enregistre dans "events" : <valeurs>
		Alors la base accepte l'enregistrement

		Exemples:
			| valeurs                                                                                                                                                                                                   |
			| internal_name = 'Fil permanent', priority = 'background_programming'                                                                                                                                      |
			| internal_name = 'Nuit', priority = 'background_programming', starts_at = '2026-10-14 22:00', ends_at = '2026-10-15 06:00', recurrence_days = '{monday,tuesday,wednesday,thursday,friday,saturday,sunday}' |
			| internal_name = 'Magazine', priority = 'show', starts_at = '2026-10-19 18:00', ends_at = '2026-10-19 19:00', recurrence_days = '{monday,tuesday,wednesday,thursday,friday}'                               |
			| internal_name = 'Rediffusion', priority = 'special', starts_at = '2026-10-20 14:00'                                                                                                                       |
			| internal_name = 'Alerte', priority = 'breaking', starts_at = '2026-11-10 09:00'                                                                                                                           |
			| internal_name = 'Alerte', priority = 'breaking', starts_at = '2026-11-10 09:00', ends_at = '2026-11-10 09:05'                                                                                             |
			| internal_name = 'Secours direct', priority = 'fallback'                                                                                                                                                   |

	Plan du scénario: Un événement incohérent est refusé
		Quand j'enregistre dans "events" : <valeurs>
		Alors la base refuse l'enregistrement

		Exemples:
			| valeurs                                                                                                  |
			| internal_name = 'X', priority = 'urgence', starts_at = '2026-10-19 18:00'                                |
			| internal_name = 'X', priority = 'show'                                                                   |
			| internal_name = 'X', priority = 'special', ends_at = '2026-10-19 19:00'                                  |
			| internal_name = 'X', priority = 'background_programming', ends_at = '2026-10-19 19:00'                   |
			| internal_name = 'X', priority = 'show', starts_at = '2026-10-19 19:00', ends_at = '2026-10-19 18:00'     |
			| internal_name = 'X', priority = 'show', starts_at = '2026-10-19 18:00', recurrence_days = '{lundy}'      |
			| internal_name = 'X', priority = 'show', starts_at = '2026-10-19 18:00', recurrence_days = '{1}'          |
			| internal_name = 'X', priority = 'fallback', starts_at = '2026-10-19 18:00'                               |
			| internal_name = 'X', priority = 'fallback', starts_at = '2026-10-19 18:00', ends_at = '2026-10-19 19:00' |
			| internal_name = 'X', priority = 'fallback', recurrence_days = '{monday}'                                  |
			| internal_name = 'X', priority = 'breaking'                                                               |
			| internal_name = 'X', priority = 'breaking', starts_at = '2026-11-10 09:00', recurrence_days = '{monday}'  |

	Scénario: Deux événements n'ont pas le même nom interne
		# https://github.com/dascritch/machincast/issues/32
		Quand j'enregistre dans "events" : internal_name = 'Continue', priority = 'background_programming'
		Et j'enregistre dans "events" : internal_name = 'Continue', priority = 'fallback'
		Alors la base refuse l'enregistrement

	Scénario: Les priorités sont ordonnées
		Alors la priorité "fallback" est inférieure à "background_programming"
		Et la priorité "background_programming" est inférieure à "show"
		Et la priorité "show" est inférieure à "special"
		Et la priorité "special" est inférieure à "breaking"

	# ─── Secours d'un stream (https://github.com/dascritch/machincast/issues/16) ───

	Plan du scénario: Seul un stream désigne un événement de secours, et seulement de priorité secours
		Étant donné les éléments de référence en base
		Et un événement de secours en base
		Quand j'enregistre dans "sounds" : <valeurs>
		Alors la base <verdict> l'enregistrement

		Exemples:
			| valeurs                                                                                 | verdict |
			| type = 'stream', stream_url = 'https://flux.exemple/a', fallback_event_id = {secours}   | accepte |
			| type = 'stream', stream_url = 'https://flux.exemple/b'                                  | accepte |
			| type = 'file', location = '/a.flac', fallback_event_id = {secours}                      | refuse  |
			| type = 'stream', stream_url = 'https://flux.exemple/c', fallback_event_id = {evenement} | refuse  |

	Scénario: Un événement de secours désigné par un stream garde sa priorité
		Étant donné les éléments de référence en base
		Et un événement de secours en base
		Et un stream secouru par cet événement
		Quand je passe l'événement de secours en émission
		Alors la base refuse l'enregistrement

	Scénario: Supprimer l'événement de secours laisse le stream sans secours
		Étant donné les éléments de référence en base
		Et un événement de secours en base
		Et un stream secouru par cet événement
		Quand je supprime l'événement de secours
		Alors le stream n'a plus d'événement de secours

	# ─── Fin de liste et secours d'un événement (https://github.com/dascritch/machincast/issues/350) ───

	Plan du scénario: Seul un imprévu, un spécial ou une émission qui a une fin choisit sa fin de liste, et ses secours sont de priorité secours
		Étant donné les éléments de référence en base
		Et un événement de secours en base
		Quand j'enregistre dans "events" : <valeurs>
		Alors la base <verdict> l'enregistrement

		Exemples:
			| valeurs                                                                                                                                                   | verdict |
			| internal_name = 'X', priority = 'show', starts_at = '2026-10-19 18:00', ends_at = '2026-10-19 19:00', end_of_list = 'fallback', properties = '{"end_fallback_event": {secours}}' | accepte |
			| internal_name = 'X', priority = 'special', starts_at = '2026-10-19 18:00', ends_at = '2026-10-19 19:00', end_of_list = 'background_programming'            | accepte |
			| internal_name = 'X', priority = 'breaking', starts_at = '2026-10-19 18:00', ends_at = '2026-10-19 19:00', end_of_list = 'background_programming'           | accepte |
			| internal_name = 'X', priority = 'show', starts_at = '2026-10-19 18:00', properties = '{"stream_fallback_event": {secours}}'                                               | accepte |
			| internal_name = 'X', priority = 'show', starts_at = '2026-10-19 18:00', end_of_list = 'background_programming'                                             | refuse  |
			| internal_name = 'X', priority = 'background_programming', end_of_list = 'fallback', properties = '{"end_fallback_event": {secours}}'                                       | refuse  |
			| internal_name = 'X', priority = 'show', starts_at = '2026-10-19 18:00', ends_at = '2026-10-19 19:00', end_of_list = 'repeat'                               | refuse  |
			| internal_name = 'X', priority = 'show', starts_at = '2026-10-19 18:00', ends_at = '2026-10-19 19:00', properties = '{"end_fallback_event": {evenement}}'                  | refuse  |
			| internal_name = 'X', priority = 'show', starts_at = '2026-10-19 18:00', properties = '{"stream_fallback_event": {evenement}}'                                             | refuse  |

	Plan du scénario: Un événement de secours désigné par un événement garde sa priorité, et sa suppression laisse l'événement sans secours
		Étant donné les éléments de référence en base
		Et un événement de secours en base
		Et une émission dont le <secours> est cet événement
		Quand je passe l'événement de secours en émission
		Alors la base refuse l'enregistrement
		Quand je supprime l'événement de secours
		Alors l'émission n'a plus de <secours>

		Exemples:
			| secours                    |
			| secours de fin de liste    |
			| secours d'un stream tombé  |

	# ─── La colonne properties (https://github.com/dascritch/machincast/issues/607) ───

	Plan du scénario: Les propriétés d'un élément sont toujours un objet JSON, vide par défaut
		Étant donné les éléments de référence en base
		Quand j'enregistre dans "<table>" : <valeurs>, properties = <propriétés>
		Alors la base <verdict> l'enregistrement

		Exemples:
			| table     | valeurs                                                  | propriétés                   | verdict |
			| banks     | internal_name = 'Rappels', mode = 'random'               | '{"alternation": {"a": 1}}'  | accepte |
			| banks     | internal_name = 'Rappels', mode = 'random'               | '[1]'                        | refuse  |
			| sequences | internal_name = 'Matin'                                  | '"texte"'                    | refuse  |
			| feeds     | name = 'Studio B', url = 'https://flux.exemple/b'        | 'null'                       | refuse  |
			| sounds    | type = 'file', location = '/b.flac'                      | '{}'                         | accepte |
			| events    | internal_name = 'X', priority = 'fallback'               | '{"end_fallback_event": "1"}' | refuse |

	Scénario: Chaque table des éléments, des comptes et des sessions a sa colonne properties, vide par défaut
		Étant donné les éléments de référence en base
		Alors les tables « events », « banks », « sounds », « sequences », « feeds », « api_users », « api_sessions », « tag_types », « tags » ont une colonne properties, vide par défaut

	Scénario: Annuler la colonne properties rend leurs colonnes aux secours d'un événement
		Étant donné les éléments de référence en base
		Et un événement de secours en base
		Et une émission dont le secours de fin de liste est cet événement
		Quand j'annule les 17 dernières migrations
		Alors l'émission a, en colonne end_fallback_event_id, l'événement de secours

	Plan du scénario: La mémoire tampon d'un feed va de 2 à 10 secondes, 2 par défaut
		https://github.com/dascritch/machincast/issues/351
		Étant donné les éléments de référence en base
		Quand j'enregistre dans "feeds" : <valeurs>
		Alors la base <verdict> l'enregistrement

		Exemples:
			| valeurs                                                                | verdict |
			| name = 'F1', url = 'https://f.exemple'                                 | accepte |
			| name = 'F2', url = 'https://f.exemple', buffer_duration = '10 seconds' | accepte |
			| name = 'F3', url = 'https://f.exemple', buffer_duration = '1 second'   | refuse  |
			| name = 'F4', url = 'https://f.exemple', buffer_duration = '11 seconds' | refuse  |

	# ─── Sessions sautées (https://github.com/dascritch/machincast/issues/273) ───

	Scénario: Une session ne se saute qu'une fois
		Étant donné les éléments de référence en base
		Quand j'enregistre dans "event_skips" : event_id = {evenement}, day = '2026-10-21'
		Et j'enregistre dans "event_skips" : event_id = {evenement}, day = '2026-10-21'
		Alors la base refuse l'enregistrement

	Scénario: Les sessions sautées partent avec leur événement
		Étant donné les éléments de référence en base
		Quand j'enregistre dans "event_skips" : event_id = {evenement}, day = '2026-10-21'
		Et je supprime l'événement de référence
		Alors aucune session n'est sautée en base

	Scénario: Les jours de la semaine sont ordonnés du lundi au dimanche
		Alors le jour "monday" vient avant "sunday"

	Plan du scénario: Un élément de liste de lecture est une banque ou un sonore
		Étant donné les éléments de référence en base
		Quand j'enregistre dans "event_items" : event_id = {evenement}, position = 1<complement>
		Alors la base <verdict> l'enregistrement

		Exemples:
			| complement                                      | verdict |
			| , bank_id = {banque}                            | accepte |
			| , sound_id = {sonore}                           | accepte |
			|                                                 | refuse  |
			| , bank_id = {banque}, sound_id = {sonore}       | refuse  |
			| , sequence_id = {sequence}                      | accepte |
			| , sequence_id = {sequence}, sound_id = {sonore} | refuse  |
			| , sequence_id = {sequence}, bank_id = {banque}  | refuse  |

	# ─── Séquences (https://github.com/dascritch/machincast/issues/99) ───

	Plan du scénario: Une séquence incohérente est refusée
		Quand j'enregistre dans "sequences" : <valeurs>
		Alors la base refuse l'enregistrement

		Exemples:
			| valeurs                                            |
			| public_name = 'Vous écoutez Radio Thune'           |
			| internal_name = 'Pub', hide_metadata = 'peut-être' |

	Scénario: Deux séquences n'ont pas le même nom interne
		Quand j'enregistre dans "sequences" : internal_name = 'Pub'
		Et j'enregistre dans "sequences" : internal_name = 'Pub'
		Alors la base refuse l'enregistrement

	Plan du scénario: Un élément de séquence est une banque ou un sonore, jamais une autre séquence
		Étant donné les éléments de référence en base
		Quand j'enregistre dans "sequence_items" : sequence_id = {sequence}, position = 1<complement>
		Alors la base <verdict> l'enregistrement

		Exemples:
			| complement                                | verdict |
			| , bank_id = {banque}                      | accepte |
			| , sound_id = {sonore}                     | accepte |
			|                                           | refuse  |
			| , bank_id = {banque}, sound_id = {sonore} | refuse  |
			| , position = 0, sound_id = {sonore}       | refuse  |

	Scénario: Une séquence fait revenir un même élément, chacun à sa position
		Étant donné les éléments de référence en base
		Quand j'enregistre dans "sequence_items" : sequence_id = {sequence}, position = 1, sound_id = {sonore}
		Et j'enregistre dans "sequence_items" : sequence_id = {sequence}, position = 2, bank_id = {banque}
		Et j'enregistre dans "sequence_items" : sequence_id = {sequence}, position = 3, bank_id = {banque}
		Alors la base accepte l'enregistrement

	Scénario: Deux éléments d'une séquence ne partagent pas la même position
		Étant donné les éléments de référence en base
		Quand j'enregistre dans "sequence_items" : sequence_id = {sequence}, position = 1, sound_id = {sonore}
		Et j'enregistre dans "sequence_items" : sequence_id = {sequence}, position = 1, bank_id = {banque}
		Alors la base refuse l'enregistrement

	Scénario: La date de modification d'une séquence est tenue à jour
		Étant donné les éléments de référence en base
		Quand je modifie le nom public de la séquence de référence
		Alors sa date de modification a avancé

	Scénario: L'airplay note la séquence et son élément joué, et les garde vides quand ils sont supprimés
		Étant donné les éléments de référence en base
		Et un élément de la séquence de référence, joué dans l'airplay
		Quand je supprime la séquence de référence
		Alors la ligne d'airplay existe toujours, sans référence à la séquence ni à son élément

	Scénario: Supprimer une séquence la retire des événements qui l'utilisaient
		Étant donné les éléments de référence en base
		Quand j'enregistre dans "event_items" : event_id = {evenement}, position = 1, sequence_id = {sequence}
		Et je supprime la séquence de référence
		Alors l'événement de référence n'a plus d'élément

	Scénario: Un même jingle peut revenir plusieurs fois dans une liste
		Étant donné les éléments de référence en base
		Quand j'enregistre dans "event_items" : event_id = {evenement}, position = 1, sound_id = {sonore}
		Et j'enregistre dans "event_items" : event_id = {evenement}, position = 2, bank_id = {banque}
		Et j'enregistre dans "event_items" : event_id = {evenement}, position = 3, sound_id = {sonore}
		Alors la base accepte l'enregistrement

	# ─── Airplay et log ────────────────────────────────────

	Plan du scénario: Un passage d'airplay a sa fin entière, ou n'en a pas encore
		https://github.com/dascritch/machincast/issues/674 : une ligne par passage ; sa fin, sa durée jouée et son
		indicateur sans incident se remplissent ensemble, jamais avant son début.

		Étant donné les éléments de référence en base
		Quand j'enregistre dans "airplay" : play_id = '7f0c1c2e-5d39-4a87-9a52-0c3c8c1f9a01', <valeurs>
		Alors la base <verdict> l'enregistrement

		Exemples:
			| valeurs                                                                                                                             | verdict |
			| sound_id = {sonore}, bank_id = {banque}                                                                                             | accepte |
			| started_at = '2026-10-15 20:00', ended_at = '2026-10-15 20:03', played_duration = '3 min', without_incident = true                  | accepte |
			| played_duration = '3 min'                                                                                                           | refuse  |
			| ended_at = '2026-10-15 20:03', without_incident = true                                                                              | refuse  |
			| started_at = '2026-10-15 20:03', ended_at = '2026-10-15 20:00', played_duration = '3 min', without_incident = true                  | refuse  |

	Scénario: Un passage n'a qu'une ligne
		Étant donné les éléments de référence en base
		Quand j'enregistre dans "airplay" : play_id = '7f0c1c2e-5d39-4a87-9a52-0c3c8c1f9a01', sound_id = {sonore}
		Et j'enregistre dans "airplay" : play_id = '7f0c1c2e-5d39-4a87-9a52-0c3c8c1f9a01', sound_id = {sonore}
		Alors la base refuse l'enregistrement

	Scénario: L'airplay survit à la suppression du sonore
		Étant donné les éléments de référence en base
		Et un passage du sonore de référence dans l'airplay
		Quand je supprime le sonore de référence
		Alors la ligne d'airplay existe toujours, avec son titre recopié et sans référence au sonore

	Scénario: L'airplay note l'élément d'événement joué, et le garde vide quand l'élément est supprimé
		Étant donné les éléments de référence en base
		Et un élément de l'événement de référence, joué dans l'airplay
		Quand je supprime cet élément de l'événement
		Alors la ligne d'airplay existe toujours, sans référence à l'élément

	Plan du scénario: Le log n'accepte que les niveaux connus
		Quand j'enregistre dans "log" : level = '<niveau>', kind = 'demarrage'
		Alors la base <verdict> l'enregistrement

		Exemples:
			| niveau   | verdict |
			| info     | accepte |
			| warning   | accepte |
			| incident | accepte |
			| debug    | refuse  |

	# ─── Longueur des textes courts ────────────────────────

	# ─── Les vues (https://github.com/dascritch/machincast/issues/780) ───
	# Une jointure qui revient dans trois requêtes ou plus est une vue, créée par une migration.

	Scénario: Une vue lit ses tables avec les droits de qui l'interroge
		Alors chaque vue de la base lit ses tables avec les droits de qui l'interroge

	Scénario: La vue « targets » réunit ce qu'une action peut viser, supprimé compris
		Étant donné les éléments de référence en base
		Quand j'enregistre dans "banks" : internal_name = 'Ancienne', mode = 'random', deleted_at = '2026-12-01 12:00+00'
		Alors la vue « targets » contient :
			| kind     | id         | name                 | deleted_at             |
			| sequence | {sequence} | Passage publicitaire |                        |
			| bank     | {banque}   | Jingles              |                        |
			| bank     | 2          | Ancienne             | 2026-12-01 12:00:00+00 |
			| event    | {evenement} | Fil                 |                        |
			| feed     | {feed}     | Studio mobile        |                        |

	Scénario: La vue « located_sounds » donne l'adresse d'un sonore : son fichier, son stream, ou le feed qu'il suit
		Étant donné les éléments de référence en base
		Quand j'enregistre dans "sounds" : type = 'stream', title = 'Direct', stream_url = 'https://direct.exemple'
		Et j'enregistre dans "sounds" : type = 'stream', title = 'Mobile', feed_id = {feed}
		Alors la vue « located_sounds » contient :
			| title              | location                | stream                 | address                 |
			| Titre de référence | /jingles/reference.flac |                        | /jingles/reference.flac |
			| Direct             |                         | https://direct.exemple | https://direct.exemple  |
			| Mobile             |                         | https://flux.exemple   | https://flux.exemple    |

	Scénario: La vue « indexed_directories » laisse les répertoires d'une banque supprimée
		Étant donné les éléments de référence en base
		Quand j'enregistre dans "banks" : internal_name = 'Ancienne', mode = 'random', deleted_at = '2026-12-01 12:00+00'
		Et j'enregistre dans "bank_directories" : bank_id = {banque}, directory = '/jingles'
		Et j'enregistre dans "bank_directories" : bank_id = 2, directory = '/ancienne'
		Alors la vue « indexed_directories » contient :
			| directory | bank_id  | bank    |
			| /jingles  | {banque} | Jingles |

	Scénario: La vue « unfolded_items » déplie les séquences de la liste d'un événement
		Une séquence vide y garde sa ligne, sans banque ni sonore.
		Étant donné les éléments de référence en base
		Quand j'enregistre dans "sequences" : internal_name = 'Vide'
		Et j'enregistre dans "sequence_items" : sequence_id = {sequence}, position = 1, sound_id = {sonore}
		Et j'enregistre dans "sequence_items" : sequence_id = {sequence}, position = 2, bank_id = {banque}
		Et j'enregistre dans "event_items" : event_id = {evenement}, position = 1, bank_id = {banque}
		Et j'enregistre dans "event_items" : event_id = {evenement}, position = 2, sequence_id = {sequence}
		Et j'enregistre dans "event_items" : event_id = {evenement}, position = 3, sound_id = {sonore}
		Et j'enregistre dans "event_items" : event_id = {evenement}, position = 4, sequence_id = 2
		Alors la vue « unfolded_items » contient :
			| event_id    | position | sequence_id | sequence_position | bank_id  | sound_id |
			| {evenement} | 1        |             |                   | {banque} |          |
			| {evenement} | 2        | {sequence}  | 1                 |          | {sonore} |
			| {evenement} | 2        | {sequence}  | 2                 | {banque} |          |
			| {evenement} | 3        |             |                   |          | {sonore} |
			| {evenement} | 4        | 2           |                   |          |          |

	Scénario: La vue « named_plays » nomme ce qui a fait jouer un passage, et l'événement qui lui prête son nom
		https://github.com/dascritch/machincast/issues/399
		Étant donné les éléments de référence en base
		Et un événement de secours en base
		Quand j'enregistre dans "airplay" : play_id = gen_random_uuid(), title = 'Seul'
		Et j'enregistre dans "airplay" : play_id = gen_random_uuid(), title = 'Nommé', event_id = {evenement}, sequence_id = {sequence}, bank_id = {banque}
		Et j'enregistre dans "airplay" : play_id = gen_random_uuid(), title = 'Prêté', event_id = {evenement}, lender_event_id = {secours}
		Alors la vue « named_plays » contient :
			| title | event_id    | named_event_id | event             | event_priority         | sequence             | bank    |
			| Seul  |             |                |                   |                        |                      |         |
			| Nommé | {evenement} | {evenement}    | Fil               | background_programming | Passage publicitaire | Jingles |
			| Prêté | {evenement} | {secours}      | Secours du direct | fallback               |                      |         |

	Plan du scénario: Le nom public d'un passage est celui de l'événement, sinon de la séquence, sinon de la banque
		https://github.com/dascritch/machincast/issues/99
		Quand j'enregistre dans "events" : internal_name = 'E', priority = 'fallback', public_name = <événement>
		Et j'enregistre dans "sequences" : internal_name = 'S', public_name = <séquence>
		Et j'enregistre dans "banks" : internal_name = 'B', mode = 'random', public_name = <banque>
		Et j'enregistre dans "airplay" : play_id = gen_random_uuid(), event_id = 1, sequence_id = 1, bank_id = 1
		Alors la vue « named_plays » contient :
			| public_name |
			| <public>    |

		Exemples:
			| événement | séquence | banque | public |
			| 'Un'      | 'Deux'   | 'Trois' | Un    |
			| ''        | 'Deux'   | 'Trois' | Deux  |
			| NULL      | ''       | 'Trois' | Trois |
			| NULL      | NULL     | NULL    |       |

	# ─── Étiquettes (https://github.com/dascritch/machincast/issues/1095) ───

	Scénario: Un sonore porte plusieurs étiquettes
		Étant donné les éléments de référence en base
		Et les étiquettes « calme », de type « Ambiance », et « Été », de type « Saison »
		Quand j'enregistre dans "sound_tags" : sound_id = {sonore}, tag_id = {calme}
		Et j'enregistre dans "sound_tags" : sound_id = {sonore}, tag_id = {ete}
		Alors la base accepte l'enregistrement
		Et la table « sound_tags » a 2 lignes

	Scénario: Un sonore ne porte qu'une fois une étiquette
		Étant donné les éléments de référence en base
		Et les étiquettes « calme », de type « Ambiance », et « Été », de type « Saison »
		Quand j'enregistre dans "sound_tags" : sound_id = {sonore}, tag_id = {calme}
		Et j'enregistre dans "sound_tags" : sound_id = {sonore}, tag_id = {calme}
		Alors la base refuse l'enregistrement

	Plan du scénario: Un nom est unique parmi les étiquettes d'un type, et parmi les types, majuscules ignorées
		Étant donné les éléments de référence en base
		Et les étiquettes « calme », de type « Ambiance », et « Été », de type « Saison »
		Quand j'enregistre dans "<table>" : <valeurs>
		Alors la base <verdict> l'enregistrement

		Exemples:
			| table     | valeurs                                  | verdict |
			| tags      | name = 'calme', tag_type_id = {ambiance} | refuse  |
			| tags      | name = 'Calme', tag_type_id = {ambiance} | refuse  |
			| tags      | name = 'calme', tag_type_id = {saison}   | accepte |
			| tags      | name = 'été', tag_type_id = {saison}     | refuse  |
			| tags      | name = 'Été', tag_type_id = {ambiance}   | accepte |
			| tag_types | name = 'ambiance'                        | refuse  |
			| tag_types | name = 'Tempo'                           | accepte |

	Plan du scénario: Un type d'étiquettes dit quel plugin s'en sert, ou qu'il n'est à aucun
		Étant donné les éléments de référence en base
		Quand j'enregistre dans "tag_types" : name = 'Quota'<plugin>
		Alors la base <verdict> l'enregistrement

		Exemples:
			| plugin                 | verdict |
			|                        | accepte |
			| , plugin = 'tags'      | accepte |
			| , plugin = 'quota_fr'  | accepte |
			| , plugin = ''          | refuse  |
			| , plugin = 'mon quota' | refuse  |

	Plan du scénario: Un type que seul un plugin change dit lequel
		https://github.com/dascritch/machincast/issues/1098
		Étant donné les éléments de référence en base
		Quand j'enregistre dans "tag_types" : name = 'Quota', <valeurs>
		Alors la base <verdict> l'enregistrement

		Exemples:
			| valeurs                           | verdict |
			| exclusive = true                  | refuse  |
			| exclusive = true, plugin = 'tags' | accepte |
			| exclusive = NULL                  | refuse  |
			| single = true                     | accepte |
			| single = NULL                     | refuse  |

	Scénario: Une étiquette a toujours un type
		Étant donné les éléments de référence en base
		Quand j'enregistre dans "tags" : name = 'calme'
		Alors la base refuse l'enregistrement

	Plan du scénario: Supprimer une étiquette ou un sonore retire leur liaison, sans toucher à l'autre
		Étant donné les éléments de référence en base
		Et les étiquettes « calme », de type « Ambiance », et « Été », de type « Saison »
		Quand j'enregistre dans "sound_tags" : sound_id = {sonore}, tag_id = {calme}
		Et je supprime de "<table>" la ligne {<ligne>}
		Alors la table « sound_tags » a 0 lignes
		Et la table « sounds » a <sonores> lignes
		Et la table « tags » a <étiquettes> lignes

		Exemples:
			| table  | ligne  | sonores | étiquettes |
			| tags   | calme  | 1       | 1          |
			| sounds | sonore | 0       | 2          |

	Scénario: Un type qui a encore des étiquettes ne se supprime pas
		Étant donné les éléments de référence en base
		Et les étiquettes « calme », de type « Ambiance », et « Été », de type « Saison »
		Quand je supprime de "tag_types" la ligne {ambiance}
		Alors la base refuse l'enregistrement
		Et la table « tags » a 2 lignes

	Plan du scénario: Une recherche qui lisait toute une table passe par son index
		https://github.com/dascritch/machincast/issues/780 : chaque index vient d'une mesure, sur 100 000 sonores et un an
		d'airplay.
		Alors chercher « <recherche> » dans "<table>" passe par l'index « <index> »

		Exemples:
			| table   | recherche                                          | index                 |
			| airplay | event_item_id = 1                                  | airplay_event_item    |
			| airplay | sequence_item_id = 1                               | airplay_sequence_item |
			| log     | sound_id = 1                                       | log_sound             |
			| sounds  | feed_id = 1                                        | sounds_feed           |
			| sounds  | broadcast_start <= now()                           | sounds_limited        |
			| sounds  | broadcast_end <= now() OR max_plays IS NOT NULL    | sounds_limited        |
			| sound_tags | tag_id = 1                                      | sound_tags_tag        |
			| tags    | tag_type_id = 1                                    | tags_name_key         |

	Plan du scénario: Les textes saisis à la main sont limités à 255 caractères
		Étant donné les éléments de référence en base
		Et les étiquettes « calme », de type « Ambiance », et « Été », de type « Saison »
		Quand j'enregistre dans "<table>" : <autres>, <colonne> = repeat('é', <longueur>)
		Alors la base <verdict> l'enregistrement

		Exemples:
			| table      | autres                                                   | colonne     | longueur | verdict |
			| feeds      | url = 'https://flux.exemple'                             | name         | 255      | accepte |
			| feeds      | url = 'https://flux.exemple'                             | name         | 256      | refuse  |
			| sounds    | type = 'file', location = '/long/artiste.flac'           | artist     | 255      | accepte |
			| sounds    | type = 'file', location = '/long/artiste.flac'           | artist     | 256      | refuse  |
			| sounds    | type = 'file', location = '/long/titre.flac'             | title       | 256      | refuse  |
			| banks    | mode = 'random'                                          | internal_name | 255      | accepte |
			| banks    | mode = 'random'                                          | internal_name | 256      | refuse  |
			| banks    | mode = 'random', internal_name = 'X'                     | public_name  | 255      | accepte |
			| banks    | mode = 'random', internal_name = 'X'                     | public_name  | 256      | refuse  |
			| sequences  | public_name = 'Pub'                                      | internal_name | 255      | accepte |
			| sequences  | public_name = 'Pub'                                      | internal_name | 256      | refuse  |
			| sequences  | internal_name = 'X'                                      | public_name  | 256      | refuse  |
			| events | priority = 'background_programming'                      | internal_name | 255      | accepte |
			| events | priority = 'background_programming'                      | internal_name | 256      | refuse  |
			| events | priority = 'background_programming', internal_name = 'X' | public_name  | 256      | refuse  |
			| airplay    | play_id = gen_random_uuid()                              | artist     | 256      | refuse  |
			| airplay    | play_id = gen_random_uuid()                              | title       | 256      | refuse  |
			| log        | level = 'info'                                           | kind      | 255      | accepte |
			| log        | level = 'info'                                           | kind      | 256      | refuse  |
			| tag_types  | properties = '{}'                                        | name      | 255      | accepte |
			| tag_types  | properties = '{}'                                        | name      | 256      | refuse  |
			| tags       | tag_type_id = {ambiance}                                 | name      | 255      | accepte |
			| tags       | tag_type_id = {ambiance}                                 | name      | 256      | refuse  |

	Plan du scénario: Les chemins, URL et messages ne sont pas limités à 255 caractères
		Étant donné les éléments de référence en base
		Quand j'enregistre dans "<table>" : <autres>, <colonne> = '<prefixe>' || repeat('x', 1000)
		Alors la base accepte l'enregistrement

		Exemples:
			| table               | autres                            | colonne     | prefixe                          |
			| sounds             | type = 'file'                     | location | /musique/                        |
			| sounds             | type = 'stream'                   | stream_url  | https://flux.exemple/?SESSIONID= |
			| feeds               | name = 'Long'                     | url         | https://flux.exemple/            |
			| bank_directories | bank_id = {banque}                | directory  | /habillages/                     |
			| log                 | level = 'incident', kind = 'flux' | message     | Détail :                         |
