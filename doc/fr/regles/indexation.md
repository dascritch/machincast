# Règles — Binaire indexation

À lire avant de toucher à `Machin_indexer`.
Comportement complet : [spec § 6](../spec/6-binaire-indexation.md).

- Deux modes ([#69](https://github.com/dascritch/machincast/issues/69)) : indexation rapide par défaut, qui ne décode que les sonores `preview` et ceux dont le fichier a changé (date de modification ou taille différente de celles enregistrées, [#10](https://github.com/dascritch/machincast/issues/10)), et contrôle seulement la présence des autres fichiers ; audit complet (`--full-audit`), qui décode tout sauf les sonores déjà audités au même seuil de silence et inchangés depuis (`already_audited`, `audited_at`, `audit_threshold`, [#206](https://github.com/dascritch/machincast/issues/206)) ; `--force`, avec `--full-audit` seulement, décode tout.
	La règle vaut pour tout audit complet : général, demandé (`audit_requested`, dont la marque tombe quand même) ou d'un seul sonore ; un fichier disparu est toujours repéré.
	`audited_at` et `audit_threshold` ne sont posés que par un audit complet d'un fichier trouvé, jamais par l'indexation rapide.
	Un nouveau fichier est toujours enregistré à l'état `preview`, sans être décodé.
- `Machin indexer` lancé en commande passe en tâche de fond (`machincast.priority.to_background`, [#514](https://github.com/dascritch/machincast/issues/514)) : gentillesse 10 au moins, entrées-sorties en classe `idle`, avant tout fil.
	Appelé depuis Python avec ses arguments, comme dans les scénarios, il ne touche pas à la priorité de son processus.
- Vérifier chaque fichier par **décodage complet** (GStreamer), pas seulement par son extension ou son en-tête : `machincast.indexer.decoding.check_file`.
	Ne pas se fier à l'absence d'erreur de GStreamer : examiner aussi les ruptures de continuité et la durée annoncée ([spec § 6.1](../spec/6-binaire-indexation.md#61-vérification-des-sonores-existants-hors-streams)).
- Le type d'un fichier se lit par libmagic (`machincast.indexer.file_type`), jamais par son extension seule ([#121](https://github.com/dascritch/machincast/issues/121)) : un type non sonore donne `unsupported` sans décodage ; un type indéterminé laisse décider le décodage, pour qu'un vrai son mal reconnu ne soit jamais écarté.
- Un décodeur GStreamer absent n'est jamais la faute du fichier : lever `UnavailableDecoder` et arrêter, sans changer l'état d'aucun sonore.
- Chaque décodage libère son pipeline (`_Decoding.release`) : état NULL, puis déconnexion de ses gestionnaires de signaux.
	Un gestionnaire qui retient l'objet Python propriétaire du pipeline forme un cycle que le ramasse-miettes ne voit pas, et chaque pipeline perdu garde les descripteurs de son bus.
	Passé la limite du système, GStreamer ne peut plus attendre ses messages (`GStreamer-CRITICAL … bus->priv->poll != NULL`) et des fichiers sains sont déclarés illisibles ([#149](https://github.com/dascritch/machincast/issues/149)).
	Un scénario vérifie qu'aucun descripteur ne reste ouvert après une série de décodages.
- L'indexation n'enregistre que les extensions de `protection.INDEXED_EXTENSIONS`.
	L'AIFF n'est pas pris en charge ([#284](https://github.com/dascritch/machincast/issues/284)) : il est ignoré, comme une extension inconnue, mais reste dans `protection.SOUND_EXTENSIONS`, celles des fichiers que MachinCast n'écrit jamais ([#96](https://github.com/dascritch/machincast/issues/96)).
	La suite de tests ne décode pas d'AIFF.
- Un décodage bloqué avant le moindre son est repris (jusqu'à six tentatives de 2,5 secondes), pour un disque réseau en veille et pour un AIFF déjà en base : `decodebin` se bloque au démarrage d'un AIFF, une fois sur cinq à dix avec GStreamer 1.24 ([#280](https://github.com/dascritch/machincast/issues/280)), encore 44 fois sur 1 000 avec GStreamer 1.28.2 ([#284](https://github.com/dascritch/machincast/issues/284)), et un fichier sain ne doit jamais être déclaré erroné pour cette raison.
	Ni `queue` devant `decodebin` (des fichiers se bloquent en cours de décodage), ni `decodebin3` (un fichier qui ne se lit plus ne rend plus la main) ne le remplacent, en 1.28 comme en 1.24.
	Ces fréquences se mesurent avec `python -m tests.gstreamer_measures`, à refaire à chaque mise à jour de GStreamer.
- Un fichier défectueux est signalé par son chemin, jamais par l'identifiant du sonore, en anomalie (`logging`, niveau `warning`).
- Chaque sonore indexé a sa ligne, désignée par son chemin, en information (`logging`, niveau `info`, donc sur STDOUT) : nouveau sonore ou rattachement au parcours, statut et état après le décodage d'un fichier sain ([#120](https://github.com/dascritch/machincast/issues/120)).
	Le journal de l'indexation de l'interface reprend ces lignes telles quelles.
- L'indexeur ne fait que lire les fichiers sonores ([#96](https://github.com/dascritch/machincast/issues/96)) : un fichier introuvable, endommagé ou déplacé change l'état de son sonore, jamais le fichier.
	Voir [fichiers.md](fichiers.md#fichiers-sonores).
- États ([#66](https://github.com/dascritch/machincast/issues/66), [#121](https://github.com/dascritch/machincast/issues/121)) : fichier illisible ou endommagé → `corrupt` ; type non sonore → `unsupported` ; fichier introuvable → `missing` ; fichier sain → `active`, ou `scheduled` avant la date de début de diffusion ([#962](https://github.com/dascritch/machincast/issues/962)), à l'heure de l'horloge que reçoit `check_sounds`.
	`disabled` et `expired` sont conservés, le fichier défectueux est quand même signalé sur STDERR.
- Audit demandé ([#114](https://github.com/dascritch/machincast/issues/114)) : un sonore marqué `audit_requested` est audité en entier, silences compris, même en indexation rapide (`check_sounds`) ; la marque tombe dans la même écriture que `checked_at`, seulement si le fichier a été trouvé.
- Chaque fichier vérifié en entier (type, puis décodage) reçoit la date de sa vérification, `sounds.checked_at` ([#125](https://github.com/dascritch/machincast/issues/125)) ; un fichier introuvable garde la sienne.
- Fichier dont la date de modification ou la taille a changé : revérifier, mettre à jour durée et tags, en indexation rapide comme en audit complet ([#10](https://github.com/dascritch/machincast/issues/10)).
	Un sonore sans date enregistrée n'est jamais dit modifié.
- **Ne jamais modifier un champ listé dans `sounds.edited_fields`** : l'édition manuelle prime.
	Seule exception, demandée par l'administrateur : `--reset-fades` efface les fondus réglés à la main ([#1225](https://github.com/dascritch/machincast/issues/1225)).
	Une clé des métadonnées musicales y figure sous la forme `music_metadata.<clé>`.
- Silences ([#146](https://github.com/dascritch/machincast/issues/146)) : mesurés pendant le décodage de l'**audit complet** seulement, jamais en indexation rapide, au seuil reçu par `check_sounds(…, silence_threshold=…)` (`silences.threshold` de la configuration, `machincast.configuration.SILENCE_THRESHOLD` sans elle).
	`check_file(…, silence_threshold=…)` ajoute alors un élément `level` au pipeline, et ses messages se lisent dans la même attente que les autres : aucune seconde lecture du fichier.
	Un fichier sain enregistre `detected_start` et `detected_end` (`NULL` sans son au-dessus du seuil), sauf ceux listés dans `edited_fields` ; un fichier défectueux garde les siens.
	Tout chemin qui lance un audit complet (terminal, `--sound`, fenêtre du journal) passe le seuil de sa configuration.
- Tags ([#8](https://github.com/dascritch/machincast/issues/8)) : lus pendant le décodage de la vérification (`machincast.indexer.tags`), jamais par une seconde lecture du fichier.
	L'indexeur ne tient que les clés `machincast.indexer.tags.KEYS` de `music_metadata` ; les autres clés ne sont jamais touchées.
- Un texte de tag est lu en UTF-8 s'il est valide, sinon en ISO-8859-15 ([#826](https://github.com/dascritch/machincast/issues/826)) : `machincast.indexer.tags.prefer_fallback_charset` fixe `GST_TAG_ENCODING` avant le décodage, sans écraser celui de l'exploitant.
	Les commentaires Vorbis ne sont jamais devinés ; les scénarios de `tests/features/tags.feature` écrivent ces tags octet par octet (`tests/tag_files.py`).
- Chaque tag texte est conformé (`machincast.conformation.conform`, [#108](https://github.com/dascritch/machincast/issues/108)) avant d'être gardé : un tag vide une fois conformé laisse la place au suivant.
- L'année ne vient jamais d'un horodatage avec heure : c'est une date de création, pas de sortie.
- L'indexeur ne rétablit que les sonores qu'il a lui-même déclarés `corrupt`, `unsupported` ou `missing`, et lui seul les rétablit : l'interface ne les remet pas à `active` ([#1018](https://github.com/dascritch/machincast/issues/1018)).
- Connexion par `machincast.database.open_connection(…, Role.INDEXING)` ; une transaction par sonore, pour qu'une interruption garde le travail fait.
- Parcours récursif de tous les répertoires de chaque banque (table `bank_directories`), dans `machincast.indexer.directories`, avant la vérification : `machincast.indexer.indexer.index` enchaîne les deux.
	Formats : `directories.EXTENSIONS`, casse ignorée ; fichiers et répertoires cachés ignorés ; liens vers des sous-répertoires non suivis ([#9](https://github.com/dascritch/machincast/issues/9)).
- Un nouveau sonore est enregistré à l'état `preview`, puis rattaché à sa banque en fin de liste.
	Un emplacement n'est jamais enregistré deux fois ; un sonore connu trouvé dans le répertoire d'une banque y est rattaché s'il n'y est pas.
- Volume ([#390](https://github.com/dascritch/machincast/issues/390), [base-de-donnees.md](base-de-donnees.md#principes)) : le parcours lit une fois, par banque, les emplacements de ses sonores (`_attached_files`) ; un fichier déjà rattaché ne demande rien à la base, seuls les nouveaux fichiers et les rattachements manquants passent par `_save`.
	La vérification lit les sonores par lots de `check.BATCH` (500), par identifiant croissant ; les retraits hors des durées se font en une requête.
	Le lot ne dit que ce qui décide de l'examen : le verdict s'écrit sur la ligne relue `FOR UPDATE` dans sa transaction (`check._write_check`), après l'examen, qui peut durer ; un titre saisi ou un état changé par l'interface pendant ce temps reste, et un sonore supprimé ou déplacé n'est pas réécrit ([#561](https://github.com/dascritch/machincast/issues/561)).
	Une indexation rapide de 50 000 sonores inchangés parcourt leurs répertoires en une seconde environ sur un poste de développement (27 secondes avant), et la mémoire ne dépend plus de leur nombre.
- Un parcours ordonné (tri des noms) : positions et bilan sont reproductibles.
- Les streams ne sont jamais vérifiés par l'indexeur.
- Durées d'une banque ([#195](https://github.com/dascritch/machincast/issues/195)) : le parcours ne rattache pas un sonore de durée connue hors des durées de la banque (`directories.OUTSIDE_DURATIONS`, bornes comprises dans les durées).
	Un sonore de durée inconnue, trouvé dans le répertoire d'une banque qui a des durées, attend dans le `Scan` rendu par `index_directories` : `index` appelle `attach_in_waiting` après la vérification, même après un arrêt, qui le rattache s'il est dans les durées ou que sa durée reste inconnue, sans ligne ni compte sinon, et annonce seul (« nouveau sonore ») un nouveau sonore qu'aucune banque n'a gardé ([#210](https://github.com/dascritch/machincast/issues/210)) ; après la vérification, `index` appelle `remove_outside_durations`, sauf si l'arrêt est demandé, et `index_sound` (`--sound N`) pour ce seul sonore.
	Le retrait ne supprime que la ligne de `bank_sounds` (droit `DELETE` du schéma, `0001.initial-schema`), jamais le sonore, et a sa ligne en information, désignée par le chemin.
	La vérification des fichiers ajoutés depuis l'interface n'appelle pas `remove_outside_durations`.
- `check_sounds` se limite aux sonores donnés par `identifiers` : l'interface s'en sert pour vérifier aussitôt les fichiers qu'elle ajoute, avec le rôle de l'indexation, dans un fil à part ([#30](https://github.com/dascritch/machincast/issues/30)).
	Sans eux, il vérifie tous les sonores.
- `Machin_indexer --sound N` ([#181](https://github.com/dascritch/machincast/issues/181)) ne vérifie que ce sonore (`check_sounds(…, identifiers=[N])`), sans parcours, sans aucun verrou, même pendant une indexation rapide ou un audit complet ([#401](https://github.com/dascritch/machincast/issues/401)), et sans document d'audit, comme la vérification de l'interface : Machin player s'en sert pour le prochain sonore.
	Il ne dit que le verdict du sonore, sans bilan : ses lignes vont dans le journal de Machin player ([#1000](https://github.com/dascritch/machincast/issues/1000)).
	Un sonore inconnu ou un stream est refusé.
- Une seule indexation rapide et un seul audit complet à la fois sur une base ([#401](https://github.com/dascritch/machincast/issues/401)) : `indexer.index` prend le verrou consultatif de son mode, `indexer.LOCKS[full_audit]` (`QUICK_LOCK` ou `FULL_LOCK`, `pg_try_advisory_lock`), et lève `OngoingIndexing` s'il est pris ; il le rend à la fin, même en cas d'erreur ([#120](https://github.com/dascritch/machincast/issues/120)).
	Les deux modes tournent donc ensemble : chaque enregistrement et chaque rattachement du parcours prend, dans sa transaction, `directories.DIRECTORIES_LOCK` (`pg_advisory_xact_lock`), pour que deux parcours n'enregistrent pas deux fois le même fichier ni ne rattachent deux sonores à la même position.
	Toute nouvelle écriture du parcours dans `sounds` ou `bank_sounds` le prend aussi.
- Chaque sonore est vérifié à part (`check._check_sound`, [#401](https://github.com/dascritch/machincast/issues/401)) : une exception imprévue est un incident (`logging`, niveau `error`, désigné par le chemin, verdict `incident` au document d'audit, `Report.incidents`), qui laisse le sonore intact ; seules `UnavailableDecoder` et `psycopg.OperationalError` remontent.
	L'examen du fichier (`check._examine` : type, puis décodage) passe par `check.watched`, dans un fil à part attendu au plus `check.AUDIT_LIMIT` (10 minutes) ; au-delà, `Expired`, et l'incident.
	Jamais le module `signal`, qui n'interrompt pas un appel bloqué hors de l'interpréteur Python (GStreamer, libmagic, système de fichiers).
	L'examen n'écrit rien en base : seules les écritures, dans le fil appelant, touchent les sonores, et un fil abandonné ne peut rien y changer.
	Un arrêt demandé (`stop`, un `threading.Event`) se lit entre deux fichiers, jamais au milieu d'un fichier.
- `Machin_indexer --window` montre son journal dans une fenêtre (machincast.interface.indexing_log), et n'importe PySide6 qu'avec cette option : sans elle, l'indexation ne demande aucun affichage graphique.
	L'interface le lance depuis son menu « Maintenance » ([#38](https://github.com/dascritch/machincast/issues/38)), dans un processus à part ; la fenêtre fait tourner `indexer.index` dans un fil, et montre ses lignes en les recueillant dans le journal `machincast.indexer` : une ligne s'y journalise toujours (`info` ou `warning`), jamais par `print`, et commence par le chemin du fichier.
- Sorties : STDOUT, STDERR, et le document d'audit CSV et HTML de chaque passage, écrit par `machincast.indexer.audit.produce` dans `audit.DIRECTORY` (`/tmp`) à l'heure de `audit.CLOCK`, que les scénarios remplacent tous deux (fixture `audit_directory`, [#11](https://github.com/dascritch/machincast/issues/11)).
	Le document ne liste que les anomalies des fichiers (`Report.anomalies`), désignés par leur chemin.
	**Dans `log`, l'indexeur n'écrit que ses démarrages, ses fins et ses plantages probables** ([#341](https://github.com/dascritch/machincast/issues/341)) : jamais une anomalie d'un fichier.
