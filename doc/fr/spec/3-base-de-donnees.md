# 3. Base de données

Deux bases à la structure strictement identique : la base de production et la base de test, utilisée notamment pour le TDD.
Le schéma est géré par migrations **yoyo-migrations**, appliquées aux deux bases.

## 3.1 Tables

### `sounds`

| Champ | Description |
| --- | --- |
| `id` | Identifiant. |
| `type` | `file` ou `stream`. |
| `location` | Chemin du fichier. Clé unique pour les fichiers qui ne sont pas supprimés. Vide pour un stream. |
| `deleted_at` | Demande de suppression depuis l'interface ; vide pour un sonore en service ([#267](https://github.com/dascritch/machincast/issues/267), [§ 8.9](8-interface-graphique/8.9-suppression.md)). Même colonne pour `banks`, `sequences` et `events`, dont le nom interne n'est unique que parmi ceux qui ne sont pas supprimés. |
| `missing_at` | Disparition du fichier, constatée par l'indexation (état `missing`) ; vide quand il n'a pas disparu ([#267](https://github.com/dascritch/machincast/issues/267)). |
| `stream_url` | URL directe d'un stream à usage unique (par exemple avec un SESSIONID dans l'URL). |
| `feed_id` | Référence à un feed de stream. |
| `fallback_event_id` | Stream seulement : événement de priorité `fallback` qui joue à la place du stream quand son flux tombe. Vide = l'événement de priorité inférieure (fil musical). Voir [§ 4.7](4-ordonnancement.md#47-streams). |
| `artist`, `title` | Métadonnées publiques, pré-remplies depuis les tags à l'indexation. Ce sont des colonnes, car elles servent au masquage, à la recherche et à l'airplay. |
| `music_metadata` | Objet JSON des métadonnées non critiques, pré-remplies depuis les tags ([#8](https://github.com/dascritch/machincast/issues/8)) : `year`, `album`, `album_artist`, `genre`, `composer`, `label`, `track`. Extensible sans migration : les autres clés ne sont jamais touchées par l'indexeur. |
| `crossfade_start`, `crossfade_end` | Temps de crossfade en début et en fin de sonore. Facultatifs ([#145](https://github.com/dascritch/machincast/issues/145)) : `NULL` n'est pas paramétré, et 0 seconde est un crossfade paramétré. |
| `max_plays` | Nombre maximum de lectures, comparé à `plays`. Vide = illimité. |
| `plays` | Nombre de diffusions depuis toujours, passages effacés de l'airplay par la purge compris ([#1301](https://github.com/dascritch/machincast/issues/1301), migration `0026.sound-plays`) ; voir [Choix de modélisation](#choix-de-modélisation). 0 par défaut. |
| `detected_start`, `detected_end` | Silences au début et à la fin du fichier, mesurés par l'audit complet au seuil `silences.threshold` ([#146](https://github.com/dascritch/machincast/issues/146), [§ 6.1](6-binaire-indexation.md#61-vérification-des-sonores-existants-hors-streams)) ; la fin détectée se compte depuis la fin du fichier. Positifs ou nuls ; `NULL` = aucun silence détecté de ce côté. Le fichier n'est jamais modifié. |
| `silence_detection` | Le sonore est joué sans ses silences détectés, même placé directement dans un événement ou une séquence, ou fourni par une banque qui ne les retire pas ([§ 5.1](5-binaire-lecture.md#51-lecture-audio)). Faux par défaut. |
| `state` | État du sonore ([#66](https://github.com/dascritch/machincast/issues/66), [#69](https://github.com/dascritch/machincast/issues/69)) : `preview`, `scheduled` ([#962](https://github.com/dascritch/machincast/issues/962)), `active`, `disabled`, `expired`, `corrupt`, `unsupported` ([#121](https://github.com/dascritch/machincast/issues/121)) ou `missing` (voir ci-dessous). Seul un sonore `active`, ou `scheduled` dont la date de début est venue, peut être joué. |
| `mime_type` | Type MIME du fichier, lu par libmagic au dernier examen de l'indexeur ([#121](https://github.com/dascritch/machincast/issues/121)) ; NULL avant, et pour un stream. |
| `hide_metadata` | Masquage de l'artiste et du titre au niveau du sonore. Vide = hérite du niveau inférieur. |
| `properties` → `loudness` | La mesure du niveau du fichier par l'audit complet ([#642](https://github.com/dascritch/machincast/issues/642), [§ 6.1](6-binaire-indexation.md#61-vérification-des-sonores-existants-hors-streams)) : `integrated`, la sonie intégrée EBU R128 en LUFS, et `peak`, la crête absolue en dBFS, au dixième près ; `null` sans mesure possible. S'y ajoutent, pour le seuil de crête des crossfades ([#823](https://github.com/dascritch/machincast/issues/823)), `start_peaks`, la crête de chacune des dix secondes qui suivent le silence du début, dans l'ordre, avec `start_from`, les secondes de ce silence, et `end_peaks`, celle des dix secondes qui précèdent le silence de la fin, de la dernière à la première, avec `end_from` ; moins de dix pour un sonore plus court. On ne cherche pas de pic plus loin : aucun fade n'est aussi long en radio. |
| `properties` → `applied_gain` | Le gain appliqué au sonore, en dB, que range le plugin de normalisation du niveau ([#823](https://github.com/dascritch/machincast/issues/823), `machincast.shared.crossfade_peak`) : la crête jouée est la crête mesurée plus ce gain, comparée au seuil de crête des crossfades. Absent sans plugin, ou sans gain. |
| `properties` → `before_enabling` | Ce que le sonore était avant « Activer maintenant » ([#962](https://github.com/dascritch/machincast/issues/962), [§ 8.2](8-interface-graphique/8.2-recherche-et-navigation.md)) : `state`, `broadcast_start` (`null` sans date) et `at`, l'instant de l'action, le même pour tous les sonores activés ensemble, ceux laissés en attente compris. Absent d'un sonore que cette action n'a pas changé ; effacé quand l'activation s'annule, ou quand la fiche du sonore change son état ou sa période de diffusion. |
| `properties` → `tags` | Le genre déjà repris du fichier en étiquette, par le plugin des étiquettes ([#1100](https://github.com/dascritch/machincast/issues/1100), [§ 14.30](14-plugins/14.30-etiquettes.md)) : `genre`, un texte. |
| `duration` | Calculée par l'indexeur. Vide pour un stream. |
| `broadcast_start`, `broadcast_end` | Période de diffusion facultative (annonces limitées dans le temps). |
| `file_modified_at`, `file_size` | Date de modification et taille du fichier au dernier passage de l'indexeur, pour détecter un changement de contenu. |
| `checked_at` | Date de la dernière vérification complète du fichier par l'indexeur, type lu puis décodage, en indexation rapide comme en audit complet ([#125](https://github.com/dascritch/machincast/issues/125)) ; NULL avant. Un fichier introuvable la garde. |
| `audited_at`, `audit_threshold` | Date du dernier audit complet du fichier, et seuil de silence, en dB, auquel il a eu lieu ([#206](https://github.com/dascritch/machincast/issues/206)) : tous deux `NULL` tant qu'il n'a jamais été audité, jamais l'un sans l'autre ; le seuil de -100 compris à 0 exclu. Posés par tout audit complet d'un fichier trouvé, quel que soit son verdict ; jamais par l'indexation rapide. |
| `audit_requested` | La prochaine indexation, même rapide, fait l'audit complet du sonore, silences compris, puis efface la marque ; posée depuis l'interface ([#114](https://github.com/dascritch/machincast/issues/114)). Faux par défaut. Un fichier introuvable garde la sienne. |
| `edited_fields` | Liste des champs saisis à la main dans l'interface : nom de colonne (`artist`, `title`, `duration`…), ou `music_metadata.<clé>` pour une clé des métadonnées musicales (`music_metadata.year`). L'indexeur ne les modifie plus jamais. |
| `indexed_at` | Date de la première indexation. |
| `created_at` | Arrivée du sonore dans MachinCast, posée par la base, qu'il vienne de l'indexation, de l'interface ou d'un feed ([#1031](https://github.com/dascritch/machincast/issues/1031), migration `0027.sound-creation`). Un sonore d'avant cette colonne garde sa date d'indexation ; vide s'il n'en avait pas. |
| `modified_at` | Horodatage de la dernière modification en base. |

États d'un sonore ([#66](https://github.com/dascritch/machincast/issues/66)) :

| État | Affiché | Posé par | Sens | Retour à `active` |
| --- | --- | --- | --- | --- |
| `preview` | aperçu | indexeur, interface | nouveau fichier, enregistré sans être décodé ([#69](https://github.com/dascritch/machincast/issues/69)) ; pas jouable | par l'indexeur, au premier décodage d'un fichier sain |
| `scheduled` | programmé | interface, indexeur | sa date de début de diffusion est ultérieure ([#962](https://github.com/dascritch/machincast/issues/962)) ; pas jouable avant sa date | automatique, par le binaire lecture, à sa date de début, ou par l'interface |
| `active` | actif | interface, indexeur | jouable, sous réserve de sa période de diffusion et de son maximum de lectures | — |
| `disabled` | désactivé | interface | choix humain | par l'interface seulement, qui fait aussitôt vérifier son fichier ([#1018](https://github.com/dascritch/machincast/issues/1018)) |
| `expired` | expiré | binaire lecture | maximum de lectures atteint ou fin de la période de diffusion ([§ 4.5](4-ordonnancement.md#45-sonore-jouable)) | par l'interface seulement, qui fait aussitôt vérifier son fichier ([#1018](https://github.com/dascritch/machincast/issues/1018)) |
| `corrupt` | erroné | indexeur | fichier illisible ou endommagé | automatique, par l'indexeur seul, quand le fichier redevient sain |
| `unsupported` | non supporté | indexeur | fichier qui n'est pas du son ([#121](https://github.com/dascritch/machincast/issues/121)) | automatique, par l'indexeur seul, quand le fichier est remplacé par un son |
| `missing` | introuvable | indexeur | fichier introuvable (supprimé ou déplacé) | automatique, par l'indexeur seul, quand le fichier revient sain ([#563](https://github.com/dascritch/machincast/issues/563)) ; un fichier déplacé est réindexé comme nouveau sonore |

**Le fichier d'un sonore n'est jamais supprimé, renommé, déplacé, remplacé ni écrit par MachinCast** ([#96](https://github.com/dascritch/machincast/issues/96)), quels que soient les changements de son entrée : état, emplacement, tags, ou suppression de la ligne.
L'état `missing` constate qu'un fichier a disparu, il ne le fait pas disparaître.
Aucune sortie (CSV, .pls, HTML, socket d'état, fichiers de simulation) ne peut être placée sur un chemin à l'extension d'un fichier sonore.
Seuls l'export d'une simulation en son ([#107](https://github.com/dascritch/machincast/issues/107), [§ 5.5](5-binaire-lecture.md#55-mode-simulation)) et l'enregistrement du direct ([#733](https://github.com/dascritch/machincast/issues/733), [§ 14.33](14-plugins/14.33-enregistrement-du-direct.md)) créent un fichier sonore, toujours nouveau et hors des répertoires de banque.

L'indexeur ne change l'état que d'un sonore `preview`, `scheduled`, `active`, `corrupt`, `unsupported` ou `missing`.
Un fichier sain rend son sonore `scheduled` avant sa date de début de diffusion, `active` ensuite : un sonore programmé dont le fichier est défectueux prend l'état de son défaut, garde sa date, et redevient `scheduled` si son fichier est réparé avant elle ([#962](https://github.com/dascritch/machincast/issues/962)).
Un fichier ajouté à la main depuis l'interface commence aussi à l'état `preview` ; un stream, jamais vérifié, commence à l'état `active`.
Un sonore `disabled` ou `expired` garde son état, même si son fichier est défectueux ; l'anomalie est quand même signalée.
C'est pourquoi l'interface, quand elle le réactive, demande son audit et oublie le dernier (`audit_requested`, `audited_at`, `audit_threshold`, `queries.groups.ask_recheck`) : son fichier est relu aussitôt, même inchangé, et prend l'état de son défaut s'il en a un ; si l'interface se ferme avant, l'indexation suivante le fait ([#1018](https://github.com/dascritch/machincast/issues/1018)).
L'interface ne rend jamais `active` ni `scheduled` un sonore `corrupt`, `unsupported` ou `missing` ; elle peut le désactiver ([#1018](https://github.com/dascritch/machincast/issues/1018)).
Les sonores d'un répertoire de banque absent, comme un disque ou un partage pas encore monté, ne sont pas vérifiés : ils gardent leur état, et le journal le dit une fois par répertoire ([#563](https://github.com/dascritch/machincast/issues/563)).

Contraintes :

- `type = fichier` ⇒ `location` renseigné, `stream_url` et `feed_id` vides.
- `type = stream` ⇒ exactement un de `stream_url` ou `feed_id` renseigné.
- `fallback_event_id` ⇒ `type = stream`, et l'événement désigné est de priorité `fallback` (déclencheur en base, qui empêche aussi de changer la priorité d'un événement de secours désigné).
	Supprimer l'événement vide le champ.

Pas de champ format ni fréquence d'échantillonnage : l'échantillonnage peut varier dans un fichier lossy et n'a pas d'utilité en lossless.

### `feeds`

| Champ | Description |
| --- | --- |
| `id`, `name`, `url` | Une URL de stream réutilisable, souvent fonctionnelle par intermittence. Un feed d'entrée audio ([#623](https://github.com/dascritch/machincast/issues/623)) a pour adresse `input:` suivi du périphérique d'une entrée de `audio.inputs` (`machincast.devices.INPUT_ADDRESS`), sans colonne ni migration de plus ; seuls les Paramètres du service donnent une telle adresse, que la fiche d'un feed refuse, et sa mémoire tampon ne sert pas. |
| `buffer_duration` | Mémoire tampon de ses streams, de 2 à 10 secondes, 2 par défaut ([#351](https://github.com/dascritch/machincast/issues/351), `feeds_buffer_duration`) : le stream attend qu'elle soit pleine pour jouer ([§ 4.7](4-ordonnancement.md#47-streams)). |
| `properties` → `authentication` | L'authentification de son flux ([#804](https://github.com/dascritch/machincast/issues/804), `machincast.shared.feed_access`) : `kind` (`basic`, un compte et son mot de passe, HTTP Basic ou Digest ; `header`, un en-tête HTTP à jeton), `user` ou `header`, et `secret`, le mot de passe ou la valeur de l'en-tête, chiffré par pgcrypto (`pgp_sym_encrypt`, AES-256) avec la clé `parameters.key` de `machincast.toml`, puis mis en texte ASCII (`armor`) ; la clé n'est jamais en base. Sans elle, aucune authentification. |
| `properties` → `fallback_urls` | Les adresses de secours de son flux, dans l'ordre ([#805](https://github.com/dascritch/machincast/issues/805), `machincast.shared.feed_access`) : une liste de textes, sans les vides. |

### `banks`

| Champ | Description |
| --- | --- |
| `id`, `internal_name` | Identification. |
| `public_name` | Affiché à la place de l'artiste et du titre masqués, après ceux de l'événement et de la séquence ([§ 4.8](4-ordonnancement.md#48-métadonnées-publiques-et-masquage), [#99](https://github.com/dascritch/machincast/issues/99)). Un format, qui cite `{artiste}` ou `{titre}`, met en forme ceux qui sont affichés ([#170](https://github.com/dascritch/machincast/issues/170)). Vide = aucun. |
| `mode` | `sequential`, `sequential_ascending`, `random`, `filename_ascending` ou `filename_descending` ([#454](https://github.com/dascritch/machincast/issues/454), migration `0003.bank-filename-modes` ; [#535](https://github.com/dascritch/machincast/issues/535), migration `0004.bank-table-ascending`). |
| `hide_metadata` | Masquage au niveau de la banque. Vide = hérite. |
| `no_repeat` | La banque ne peut pas passer deux fois de suite, même d'un événement à l'autre (voir [§ 4.4](4-ordonnancement.md#44-choix-dun-sonore-dans-une-banque), [#63](https://github.com/dascritch/machincast/issues/63)). Faux par défaut. |
| `crossfade_start_rule`, `crossfade_start`, `crossfade_end_rule`, `crossfade_end` | Crossfades des sonores joués via la banque, chaque côté avec sa règle (type `crossfade_rule`) : `sonore` garde celui du sonore (par défaut), `default` donne celui de la banque au sonore qui n'en a pas (0 seconde), `forced` le donne à tout sonore ([#143](https://github.com/dascritch/machincast/issues/143)). |
| `properties` → `automatically_created_for` | Le nom canonique, en anglais, de la banque que Machin prepare a créée (`Station identifier`, `Music heavy rotation`…), pour qu'il ne la propose plus, même renommée ou créée dans une autre langue ([#825](https://github.com/dascritch/machincast/issues/825), `machincast.prepare`). Absent d'une banque faite à la main. |
| `min_duration`, `max_duration` | Durées minimale et maximale, facultatives (`NULL`), des sonores de la banque : strictement positives, la minimale au plus égale à la maximale. Un sonore qui en sort est signalé par l'interface, dans la fiche de cette banque et parmi les relations du sonore, jamais ailleurs ([#210](https://github.com/dascritch/machincast/issues/210)), et retiré de la banque par l'indexation ([#195](https://github.com/dascritch/machincast/issues/195), [§ 6.2](6-binaire-indexation.md#62-indexation-des-répertoires-de-banques)) ; la diffusion n'en tient pas compte ([#147](https://github.com/dascritch/machincast/issues/147)). Elles se comparent à la durée complète du fichier, jamais à celle sans ses silences. |
| `silence_detection` | Les sonores joués via la banque le sont sans leurs silences détectés ([#146](https://github.com/dascritch/machincast/issues/146), [§ 5.1](5-binaire-lecture.md#51-lecture-audio)). Faux par défaut. |
| `modified_at` | Horodatage de la dernière modification. |

### `bank_directories`

| Champ | Description |
| --- | --- |
| `bank_id`, `directory` | Répertoires indexés d'une banque. Une banque peut en avoir plusieurs (par exemple « Habillages Noël » = répertoires hors saison, hiver et Noël), et un même répertoire peut alimenter plusieurs banques. |
| `scanned_at` | Fin du dernier parcours complet du répertoire par l'indexeur ([#392](https://github.com/dascritch/machincast/issues/392), migration `0002.bank-directories-scanned-at`) ; vide s'il n'a jamais été parcouru. Le statut des indexations compte les répertoires parcourus depuis le dernier démarrage de `Machin_indexer`. |

### `bank_sounds` (many-to-many)

| Champ | Description |
| --- | --- |
| `bank_id`, `sound_id` | Liaison. Un sonore peut appartenir à plusieurs banques. |
| `position` | Ordre dans la banque, réordonnable par glisser-déposer. Un sonore ajouté par l'indexeur se place en fin de liste. |

Un sonore présent dans plusieurs banques est autorisé.
Il sera signalé ultérieurement comme anomalie non bloquante.

Un sonore situé hors des répertoires d'une banque peut y être ajouté à la main.

### `events`

| Champ | Description |
| --- | --- |
| `id`, `internal_name`, `public_name` | Identification. Le nom interne est unique ([#32](https://github.com/dascritch/machincast/issues/32)). |
| `priority` | `fallback` < `background_programming` < `show` < `special` < `breaking` ; `breaking`, l'imprévu ([#402](https://github.com/dascritch/machincast/issues/402)), signale une situation qu'on ne programme pas, comme une alerte de la sécurité civile : il passe avant tout autre événement, a un début, et une seule occurrence (`events_breaking_once` : jamais de jours de récurrence) ; il choisit sa fin de liste comme un spécial. Il ne se choisit pas dans la fiche d'un événement. `fallback` est hors grille ([#16](https://github.com/dascritch/machincast/issues/16)) : un événement de secours ne passe jamais à l'antenne par la grille, seulement à la place d'un stream tombé ([§ 4.7](4-ordonnancement.md#47-streams)). |
| `starts_at`, `ends_at` | Date et heure de début et de fin de la première occurrence. Voir les règles ci-dessous. |
| `recurrence_days` | Jours de la semaine où l'événement se répète, nommés de `monday` à `sunday` (plusieurs jours possibles). Vide = pas de récurrence. Tous les jours cochés = quotidien. |
| `hide_metadata` | Masquage au niveau de l'événement. Vide = hérite. |
| `end_of_list` | Ce qui suit la fin de sa liste, avant la fin de son occurrence ([#350](https://github.com/dascritch/machincast/issues/350)) : `replay` (par défaut), la rejouer ; `background_programming`, laisser l'antenne à l'événement en dessous, le fil musical ; `fallback`, passer à son secours de fin de liste. `lend_name` ([#399](https://github.com/dascritch/machincast/issues/399)), prêter son nom à l'événement en dessous, le plus souvent le fil musical : il joue sa liste sous le nom, le nom public et le masquage de l'émission jusqu'à sa fin, dès son début si sa liste est vide. Autre que `replay` seulement pour une émission, un spécial ou un imprévu ([#402](https://github.com/dascritch/machincast/issues/402)) qui a une fin (`events_end_of_list`). |
| `properties` → `end_fallback_event` | Le secours de fin de liste, pour `fallback` ; un événement de priorité `fallback`. Effacé, la fin de liste laisse l'antenne au fil musical. Une colonne `end_fallback_event_id` jusqu'à la migration `0012.properties` ([#607](https://github.com/dascritch/machincast/issues/607)). |
| `properties` → `stream_fallback_event` | Le secours d'un stream de sa liste qui tombe ; un événement de priorité `fallback`, qui l'emporte sur celui du stream ([§ 4.7](4-ordonnancement.md#47-streams)). Vide : celui de chaque stream. Une colonne `stream_fallback_event_id` jusqu'à la migration `0012.properties`. |
| `properties` → `automatically_created_for` | Le nom canonique, en anglais, du fil musical que l'interface a créé (`Background programming`), garanti ou suggéré ([#825](https://github.com/dascritch/machincast/issues/825), `machincast.interface.background_programming`). Absent d'un événement fait à la main. |
| `modified_at` | Horodatage de la dernière modification, utilisé pour départager deux événements en conflit. |

Règles sur les dates :

- Seuls les événements de priorité `background_programming` peuvent avoir un `starts_at` vide.
	Un fil musical sans `starts_at` ni `ends_at` est permanent.
- Un événement de priorité `fallback` n'a ni `starts_at`, ni `ends_at`, ni `recurrence_days`.
	Sa liste boucle, comme celle d'un fil musical.
- Les priorités `show` et `special` peuvent avoir une `ends_at` vide.
	Leur liste de lecture ne boucle alors pas : l'événement se termine quand sa liste est épuisée.
- Un événement peut passer minuit.
- Pas de date de fin de récurrence.
	Une session se saute une à une, ou jusqu'à un jour choisi, depuis le calendrier : vacances, jour férié ([#273](https://github.com/dascritch/machincast/issues/273), table `event_skips`).

### `event_items`

| Champ | Description |
| --- | --- |
| `event_id`, `position` | Liste ordonnée, réordonnable par glisser-déposer. |
| `bank_id`, `sound_id`, `sequence_id` | Exactement un des trois est renseigné. |

Un même élément peut apparaître plusieurs fois dans la liste (par exemple un jingle entre chaque titre).

### `event_skips`

Sessions sautées d'un événement récurrent ([#273](https://github.com/dascritch/machincast/issues/273)).

| Champ | Description |
| --- | --- |
| `event_id` | L'événement ; ses sauts partent avec lui. |
| `day` | Le jour où commence la session sautée : un événement récurrent n'en commence qu'une par jour, et le saut tient même si l'heure de l'événement change. Une session ne se saute qu'une fois (clé primaire). |

### `sequences`

Suites de sonores et de banques réutilisables dans les événements ([#99](https://github.com/dascritch/machincast/issues/99)).

| Champ | Description |
| --- | --- |
| `id`, `internal_name`, `public_name` | Identification. Le nom public s'affiche à la place de l'artiste et du titre masqués, après celui de l'événement ([§ 4.8](4-ordonnancement.md#48-métadonnées-publiques-et-masquage)). |
| `hide_metadata` | Masquage au niveau de la séquence. Vide = hérite. |
| `modified_at` | Horodatage de la dernière modification. |

### `sequence_items`

| Champ | Description |
| --- | --- |
| `sequence_id`, `position` | Liste ordonnée, réordonnable par glisser-déposer, éventuellement vide : une séquence vide s'enregistre, pour être complétée plus tard, et la diffusion la saute ([#138](https://github.com/dascritch/machincast/issues/138)). |
| `bank_id`, `sound_id` | Exactement un des deux est renseigné. Une séquence ne contient jamais une autre séquence, pour écarter tout appel cyclique ; l'imbrication est un [développement ultérieur](11-developpements-ulterieurs.md). |

Comme dans un événement, un même élément peut apparaître plusieurs fois (par exemple deux appels à la banque de publicités).

### `airplay`

L'historique de diffusion.
Ses lignes restent, même quand le sonore, la banque ou l'événement est supprimé ; seule la purge ([#268](https://github.com/dascritch/machincast/issues/268), [§ 7](7-wrapper.md)) efface les passages finis depuis plus longtemps que la durée de péremption (`database.retention`).

| Champ | Description |
| --- | --- |
| `id`, `play_id` | Une ligne par passage ([#674](https://github.com/dascritch/machincast/issues/674)), `play_id` unique. |
| `started_at` | Heure de début. |
| `ended_at` | Heure de fin ; vide tant que le passage joue. Au plus tôt son début. |
| `sound_id`, `bank_id`, `event_id` | Références facultatives. `bank_id` est indispensable au cycle aléatoire propre à chaque banque. |
| `event_item_id` | Élément de la liste de l'événement qui a fait jouer le passage ([#14](https://github.com/dascritch/machincast/issues/14)) : un même élément peut figurer plusieurs fois dans une liste, seul lui dit où la reprendre. Vide si l'élément est supprimé. |
| `lender_event_id` | L'événement qui prête son nom au passage ([#399](https://github.com/dascritch/machincast/issues/399)) : `event_id` reste l'événement dont la liste l'a fait jouer, qui la reprend où il l'a laissée. Vide sans prêt. Les sorties et l'interface montrent l'événement qui prête son nom à la place du sien. |
| `sequence_id`, `sequence_item_id` | Pour un sonore joué par une séquence : la séquence et son élément, qui dit où la reprendre ([#99](https://github.com/dascritch/machincast/issues/99)). Vides si la séquence ou l'élément est supprimé. |
| `location`, `artist`, `title` | Recopiés au moment du passage, pour garder l'historique après suppression. |
| `played_duration` | À la fin du passage : durée effectivement diffusée ; vide tant qu'il joue. |
| `without_incident` | À la fin du passage : la lecture s'est-elle déroulée sans incident ; vide tant qu'il joue. |

Une ligne et une fin entière, ou pas encore de fin : `ended_at`, `played_duration` et `without_incident` se remplissent ensemble (contrainte `airplay_end_fields`).
Avant la migration `0013.airplay-started-ended`, deux lignes par passage, de début et de fin, distinguées par `line_type` : la migration joint chaque fin à son début, et fait d'une fin sans début, son début purgé, un passage commencé à sa fin moins sa durée jouée ; son annulation rend à chaque passage fini sa ligne de fin.

### `log`

Journal de toutes les opérations du binaire lecture, normales comme incidents, avec les démarrages et les fins des autres programmes ([#341](https://github.com/dascritch/machincast/issues/341)) et les bilans de la purge.

| Champ | Description |
| --- | --- |
| `id`, `logged_at` | |
| `level` | `info`, `warning` ou `incident`. |
| `kind` | Nature de l'opération ou de l'incident, en anglais : `dropped stream`, `dead air`… |
| `message` | Détail, en anglais ; ses dates en ISO 8601, ses nombres décimaux avec un point, montrés à la façon de la langue de l'interface. |
| `sound_id`, `bank_id`, `event_id` | Références facultatives, renseignées quand elles sont disponibles. |
| `origin`, `api_user` | Pour une action d'antenne demandée par un client : la socket d'où vient la demande, `interface` ou `intranet` (type `request_origin`), et, de l'intranet, le compte de l'API qui l'a faite, dont le nom reste quand le compte est supprimé ([#549](https://github.com/dascritch/machincast/issues/549), migration `0009.log-request-origin`). |

`kind` et `message` s'écrivent en anglais, quelle que soit la langue du binaire lecture, et se traduisent à l'affichage, dans la langue de l'interface ([#360](https://github.com/dascritch/machincast/issues/360)) : un log écrit par un service anglais se lit en français.
L'indexeur n'y écrit que son démarrage et sa fin ([#341](https://github.com/dascritch/machincast/issues/341)), sauf pour la vérification d'un seul sonore : ses incidents sont sur STDERR et dans le document d'audit ([§ 6.3](6-binaire-indexation.md#63-sorties)), pas dans l'écran des incidents.
La purge efface les lignes plus vieilles que la durée de péremption, et y écrit son bilan (`kind` `purge`, niveau `info`).

### `api_users`

Les comptes de l'intranet et de l'API ([#537](https://github.com/dascritch/machincast/issues/537)), que gère l'onglet « API » de l'interface ([§ 8.15](8-interface-graphique/8.15-onglet-api.md)).

| Champ | Description |
| --- | --- |
| `id`, `created_at`, `modified_at` | |
| `name` | Unique ; lettres sans accent, chiffres, point, tiret et souligné, pour se taper dans une adresse, `https://nom@adresse` (`CHECK`). |
| `password_hash` | Empreinte scrypt salée du mot de passe, `scrypt$n$r$p$sel$empreinte` (`machincast.shared.passwords`) ; jamais le mot de passe lui-même. |
| `role` | `consult` (l'intranet et l'API en lecture) ou `actions` (de même, et les actions des plugins, [§ 13](13-intranet-et-api.md)), type `api_role`. |
| `disabled_at` | Renseigné, le compte est désactivé : il ne se connecte plus. |
| `totp_secret` | La clé de son application d'authentification ([#601](https://github.com/dascritch/machincast/issues/601)), en base32, 32 caractères, chiffrée par pgcrypto avec `parameters.key`, en texte ASCII (`armor`) ; une clé en clair est refusée (`CHECK`, [#1156](https://github.com/dascritch/machincast/issues/1156), migration `0023.encrypted-totp-key`). Réglée par l'onglet « API », lue par l'intranet ; vide sans application. |

### `api_browsers`

Les navigateurs connus de chaque compte ([#601](https://github.com/dascritch/machincast/issues/601), migration `0011.api-second-factor`) : un navigateur dont une session est devenue valide ne repasse plus la première connexion du compte.

| Champ | Description |
| --- | --- |
| `id`, `user_id` | Le compte ; ses navigateurs disparaissent avec lui. |
| `token_hash` | Empreinte SHA-256 du cookie `machincast_browser`, unique ; jamais le cookie lui-même. |
| `user_agent` | Le navigateur de la session qui l'a fait connaître. |
| `created_at`, `used_at` | Sa première connexion validée, sa dernière connexion. |

L'intranet en ajoute et note leur dernière connexion ; seule l'interface en oublie, depuis l'onglet « API », et quand le mot de passe d'un compte change ou qu'il est désactivé.

### `api_sessions`

Les sessions de l'intranet et de l'API ([#539](https://github.com/dascritch/machincast/issues/539), [§ 13.2](13-intranet-et-api.md#132-connexion-validée-au-pupitre)).

| Champ | Description |
| --- | --- |
| `id`, `user_id` | Le compte ; ses sessions disparaissent avec lui. |
| `token_hash` | Empreinte SHA-256 du jeton du cookie, unique ; jamais le jeton lui-même. |
| `origin` | `intranet` (la mire de connexion) ou `interface` (générée au pupitre, pour l'API), type `api_session_origin`. |
| `state` | `pending` (à valider), `valid` ou `invalid`, type `api_session_state`. |
| `code`, `attempts` | Le code à 6 chiffres à donner au poste distant, tant que la session est à valider, aucun quand l'acceptation au pupitre suffit ([#600](https://github.com/dascritch/machincast/issues/600), migration `0010.api-sessions-without-code`) ; les codes faux saisis. |
| `accepted_at` | L'acceptation de la connexion au pupitre, avant laquelle son code n'est ni montré ni essayé ([#547](https://github.com/dascritch/machincast/issues/547), migration `0008.api-sessions-acceptance`). |
| `desk`, `totp` | Ce que la session à valider attend : l'acceptation au pupitre, avec ou sans code, puis le code de l'application d'authentification ([#601](https://github.com/dascritch/machincast/issues/601), migration `0011.api-second-factor`). |
| `user_agent`, `source_ip` | Le navigateur et l'adresse du poste distant. |
| `created_at`, `validate_before`, `validated_at`, `expires_at`, `ended_at` | L'ouverture, la limite de validation, la validation, la limite de la session valide, sa fin. |

Une session à valider a sa limite de validation, une session valide sa limite et plus de code (`CHECK`).

### `tag_types`, `tags` et `sound_tags`

Les étiquettes que le programmateur musical pose aux sonores ([#385](https://github.com/dascritch/machincast/issues/385), migration `0021.tags`) : « rockabilly », « calme », « 120bpm »…
Elles sont dans le schéma général, et non dans celui d'un plugin, parce que plusieurs fonctions s'en serviront.
Le plugin « Étiquettes » les pose et les gère ([§ 14.30](14-plugins/14.30-etiquettes.md)).

| Table | Champ | Description |
| --- | --- | --- |
| `tag_types` | `id`, `name` | Un type d'étiquettes : « Genre », « Ambiance », « Tempo »… |
| `tag_types` | `plugin` | Le plugin qui se sert de ces étiquettes, par le nom de son répertoire, « tags » par exemple ; vide si aucun ne s'en sert en particulier. |
| `tag_types` | `exclusive` | Vrai si seul ce plugin change le type et ses étiquettes ([#1098](https://github.com/dascritch/machincast/issues/1098), migration `0025.tag-type-rules`) ; un `CHECK` demande alors un plugin. Faux par défaut. |
| `tag_types` | `single` | Vrai si un sonore ne porte qu'une étiquette de ce type (même migration). Faux par défaut. |
| `tag_types` | `properties` → `tags` | `file_genres`, vrai sur le type qui reçoit le genre écrit dans les fichiers ([#1100](https://github.com/dascritch/machincast/issues/1100), [§ 14.30](14-plugins/14.30-etiquettes.md)). |
| `tags` | `id`, `name` | Une étiquette. |
| `tags` | `tag_type_id` | Son type, obligatoire. |
| `sound_tags` | `sound_id`, `tag_id` | Liaison. Un sonore porte plusieurs étiquettes, chacune une seule fois. |

`tag_types` et `tags` ont une colonne `properties`, comme les autres éléments.
Un nom est unique parmi les étiquettes d'un même type, et parmi les types, sans tenir compte des majuscules : « Calme » et « calme » sont la même étiquette.
Supprimer une étiquette ou un sonore de la base retire leur liaison.
Un type qui a encore des étiquettes ne se supprime pas.
Ce sont les ports qui font suivre `exclusive` et `single`, et leur suite de contrat qui le vérifie : la base, elle, accepterait une seconde étiquette.

### `parameters`

Les paramètres des plugins ([#123](https://github.com/dascritch/machincast/issues/123), migration `0014.parameters`, `machincast.shared.parameters`) : une ligne par portée, le plugin, et par nom, ce qu'il règle, comme la destination « rds » du plugin « push », portée `push_destination`, ou le format de tous les sonores du plugin « public_title » ([#170](https://github.com/dascritch/machincast/issues/170)), portée `public_title`, nom `sounds`.
L'interface y garde aussi les vues enregistrées de ses tableaux ([#827](https://github.com/dascritch/machincast/issues/827), [§ 8.2](8-interface-graphique/8.2-recherche-et-navigation.md#filtres-dun-tableau)), portée `views`, une ligne par vue, sous une clé tirée au hasard : son tableau, son nom, ses filtres, son texte et son tri.

| Champ | Description |
| --- | --- |
| `scope`, `name` | La portée et le nom, la clé de la table, de lettres, de chiffres, de `_` et de `-` (`CHECK`). |
| `public` | Les réglages en clair, un objet JSON (`CHECK`). |
| `secret` | Les secrets, un objet JSON chiffré par pgcrypto (`pgp_sym_encrypt`, AES-256), dont la clé est `parameters.key` de `machincast.toml`, jamais en base ; vide sans secret. |
| `updated_at` | Le dernier enregistrement. |

La migration crée l'extension `pgcrypto`, de confiance : le propriétaire de la base la crée sans droit particulier sur le serveur ; son annulation la laisse.
Un enregistrement remplace les réglages en clair, et ne change que les secrets qu'il donne, un secret vide étant retiré.
À leur démarrage, Machin player et Machin interface relisent les paramètres de `machincast.toml` plus récents que leur ligne en base, comme l'installation ([§ 9](9-configuration.md), `machincast.parameters_file.reread`).
Sans clé, les réglages en clair se lisent et s'écrivent, et un secret à écrire est refusé (`MissingSecretKey`) ; une clé qui ne déchiffre pas les secrets en base est refusée (`WrongSecretKey`), sans rien lire ni écrire.

### Vues

Les jointures qui reviennent dans trois requêtes ou plus ([#780](https://github.com/dascritch/machincast/issues/780), migration `0019.views`) : chacune ne fait que lire, et ne garde aucune donnée.

| Vue | Ce qu'elle donne | Champs |
| --- | --- | --- |
| `targets` | Ce qu'une action peut viser : séquences, banques, événements et feeds, supprimés compris. | `kind` (`sequence`, `bank`, `event` ou `feed`), `id`, `name`, `deleted_at` (vide pour un feed) |
| `located_sounds` | Un sonore avec son adresse. | `id`, `type`, `state`, `artist`, `title`, `duration`, `audit_requested`, `deleted_at`, `location` ; `stream`, l'URL directe d'un stream, ou celle du feed qu'il suit ; `address`, son fichier, sinon `stream` ; `created_at`, `plays` |
| `indexed_directories` | Les répertoires des banques qui ne sont pas supprimées. | `directory`, `scanned_at`, `bank_id`, `bank` |
| `unfolded_items` | La liste d'un événement, ses séquences dépliées ; une séquence vide garde sa ligne, sans banque ni sonore. | `event_id`, `position`, `sequence_id`, `sequence_position`, `bank_id`, `sound_id` |
| `named_plays` | Un passage de `airplay` avec le nom de ce qui l'a fait jouer. | ceux du passage ; `named_event_id`, l'événement qui lui prête son nom, sinon le sien ; `event`, `event_priority`, `sequence`, `bank` ; `public_name`, le premier nom public parmi l'événement, la séquence et la banque ; `event_hides`, `sequence_hides`, `bank_hides`, leur masquage |

### Choix de modélisation

Le schéma, les rôles et les droits sont créés par une première migration, `src/machincast/migrations/0001.initial-schema.sql`, fusion de toutes les migrations écrites avant que le projet serve réellement ([PR #70](https://github.com/dascritch/machincast/pull/70), [PR #90](https://github.com/dascritch/machincast/pull/90), [PR #100](https://github.com/dascritch/machincast/pull/100), puis [#314](https://github.com/dascritch/machincast/issues/314) pour les quatorze suivantes), réécrite avec des noms anglais ([#358](https://github.com/dascritch/machincast/issues/358)).
Une base de l'ancien schéma, aux noms français, n'est plus reconnue ([#384](https://github.com/dascritch/machincast/issues/384)) : elle se recrée.
Six migrations qui la suivaient l'ont rejointe, MachinCast étant encore en alpha ([#381](https://github.com/dascritch/machincast/issues/381)) : les démarrages et fins des programmes au log ([#341](https://github.com/dascritch/machincast/issues/341)), la fin de liste et ses secours ([#350](https://github.com/dascritch/machincast/issues/350)), la mémoire tampon des feeds ([#351](https://github.com/dascritch/machincast/issues/351)), le prêt de nom ([#399](https://github.com/dascritch/machincast/issues/399)), le démarrage précédent de la lecture ([#342](https://github.com/dascritch/machincast/issues/342)) et l'imprévu ([#402](https://github.com/dascritch/machincast/issues/402)).
Les migrations suivantes, de `0002.bank-directories-scanned-at` à la dernière du répertoire `src/machincast/migrations/`, s'y ajoutent dans l'ordre de leurs numéros ([#392](https://github.com/dascritch/machincast/issues/392)) : une base déjà créée n'applique que celles qui lui manquent.

- Durées (`duration`, crossfades, `played_duration`) : type `interval`.
	Dates : `timestamptz`.
- Textes saisis à la main (noms internes et publics, artiste, titre, nature d'une entrée du log) : `varchar(255)`, la même limite que l'interface.
	Chemins, URL et messages détaillés : `text`, sans limite fixée à l'avance.
- Valeurs énumérées : types `ENUM` PostgreSQL (`sound_type`, `bank_mode`, `event_priority`, `weekday`, `log_level`, `sound_state`, `crossfade_rule`).
	Ajouter une valeur se fait par `ALTER TYPE … ADD VALUE` dans une nouvelle migration ; en retirer une demande de recréer le type.
	Leur ordre de déclaration permet les comparaisons : `fallback < background_programming < show < special < breaking`, `monday < … < sunday`.
- `recurrence_days` : tableau de `weekday`.
	La récurrence est calculée en heure locale par le binaire lecture.
- `properties` ([#607](https://github.com/dascritch/machincast/issues/607), migration `0012.properties`) : une colonne `jsonb` de `events`, `banks`, `sounds`, `sequences`, `feeds`, `api_users`, `api_sessions`, `tag_types` et `tags`, toujours un objet, vide par défaut, pour les propriétés propres à un élément, sans étendre le schéma.
	Un plugin range les siennes sous la clé de son nom, jamais ailleurs.
	Les secours d'un événement y sont, `end_fallback_event` et `stream_fallback_event`, des identifiants d'événement : un déclencheur vérifie qu'ils désignent un événement de priorité `fallback`, un autre les efface quand cet événement est supprimé, comme le faisait leur clé étrangère, et un index sur chacun permet de retrouver les événements qui le désignent.
	La fiche d'un événement de l'API garde `end_fallback_event_id` et `stream_fallback_event_id`, et ajoute `properties`.
- `music_metadata` : objet JSON (`jsonb`), jamais un tableau ni une valeur nulle.
- Un événement ne peut pas avoir de fin sans début.
- Index nés d'une mesure, sur une base de 100 000 sonores et d'un an d'airplay ([#780](https://github.com/dascritch/machincast/issues/780), migration `0020.indexes`) :
	les passages par élément d'événement et par élément de séquence, que cherche le retrait d'un élément d'une liste ;
	les lignes du log par sonore, que cherche la purge ;
	les sonores par feed ;
	et les sonores qui ont une date de début, de fin, ou un maximum de lectures, que Machin player active ou fait expirer.
- Positions dans `bank_sounds`, `event_items` et `sequence_items` : uniques par banque, par événement ou par séquence, vérifiées en fin de transaction pour permettre de réordonner.
- Suppressions : un lien de banque, un élément d'événement ou un élément de séquence disparaît avec la banque, le sonore, la séquence ou l'événement qu'il référence, et quand l'interface le marque supprimé ([§ 8.9](8-interface-graphique/8.9-suppression.md)) ; `airplay` et `log` gardent leurs lignes, avec la référence passée à vide.
	Un feed utilisé par un sonore ne peut pas être supprimé.
	La validation préalable des suppressions est faite par l'interface ([§ 8.9](8-interface-graphique/8.9-suppression.md)).
- Pour un stream, la colonne `location` de `airplay` recopie l'URL diffusée.
- `modified_at` est mis à jour par un déclencheur à chaque modification de `sounds`, `banks`, `events` et `sequences` ; une diffusion, qui ne change que `sounds.plays`, ne le change pas.
- `sounds.plays` augmente de 1 à chaque ligne ajoutée à `airplay`, par le déclencheur `airplay_count_play` ([#1301](https://github.com/dascritch/machincast/issues/1301)).
	Sa fonction, `machincast_count_play`, est `SECURITY DEFINER` : aucun binaire n'écrit cette colonne, et `Machin_player` n'a pas de droit de plus.
	Elle n'attend pas plus de 2 secondes une ligne de `sounds` qu'une action de l'interface garde : au-delà, le passage est dans l'airplay, mais n'est pas compté, et PostgreSQL l'écrit à son journal.

## 3.2 Rôles et droits

Un rôle PostgreSQL par binaire : `machincast_player`, `machincast_cast` ([#1120](https://github.com/dascritch/machincast/issues/1120)), `machincast_indexer`, `machincast_interface`, et `machincast_webserver` pour le serveur intranet ([#537](https://github.com/dascritch/machincast/issues/537)), qui lit la programmation, l'airplay et le log pour son API ([#540](https://github.com/dascritch/machincast/issues/540), migration `0007.intranet-reading`).
Des sessions, il ne modifie que les colonnes de la validation, jamais `accepted_at` : seule l'interface accepte une connexion, au pupitre ([#547](https://github.com/dascritch/machincast/issues/547), migration `0008.api-sessions-acceptance`).
Ils sont créés par la migration `0001.initial-schema` ([#4](https://github.com/dascritch/machincast/issues/4)), `machincast_webserver` par `0005.api-users`, `machincast_cast` par `0022.cast-role`, et partagés par la base de production et la base de test.

- Ce sont des **rôles de groupe**, sans connexion.
	Un utilisateur système se connecte avec son propre rôle, par authentification **peer** sur la socket Unix.
- L'utilisateur est membre des rôles qu'il peut endosser, **sans en hériter les droits** : connecté, il n'a accès à rien.
	Chaque binaire endosse son rôle par `SET ROLE` dès la connexion (`machincast.database.open_connection`).
	L'indexation lancée depuis l'interface, sous l'utilisateur de bureau, agit donc avec les seuls droits de l'indexation.
- Un administrateur autorise un compte en tant qu'utilisateur `postgres` : `GRANT machincast_player, machincast_cast, machincast_indexer, machincast_interface, machincast_webserver TO <compte> WITH INHERIT FALSE, SET TRUE` ; `install.sh` le fait pour le compte qui installe ([#40](https://github.com/dascritch/machincast/issues/40)).
- Le respect des droits est en plus vérifié dans le code source.
- PostgreSQL 16 ou plus récent est requis (options `INHERIT` et `SET` des appartenances).

| Table | Lecture (`Machin_player`) | Indexation (`Machin_indexer`) | Interface (`Machin_interface`) | Intranet |
| --- | --- | --- | --- | --- |
| `sounds` | lire ; modifier la seule colonne `state` | lire, insérer, modifier | lire, insérer, modifier, supprimer | lire |
| `feeds` | lire | — | lire, insérer, modifier, supprimer | lire |
| `banks` | lire | lire | lire, insérer, modifier, supprimer | lire |
| `bank_directories` | — | lire ; modifier `scanned_at` | lire, insérer, modifier, supprimer | lire |
| `bank_sounds` | lire | lire, insérer, supprimer ([#195](https://github.com/dascritch/machincast/issues/195)) | lire, insérer, modifier, supprimer | lire |
| `events` | lire | — | lire, insérer, modifier, supprimer | lire |
| `event_items` | lire | — | lire, insérer, modifier, supprimer | lire |
| `event_skips` | lire | — | lire, insérer, supprimer | lire |
| `sequences` | lire | — | lire, insérer, modifier, supprimer | lire |
| `sequence_items` | lire | — | lire, insérer, modifier, supprimer | lire |
| `airplay` | lire, insérer ; modifier les seules colonnes de la fin, `ended_at`, `played_duration` et `without_incident` ([#674](https://github.com/dascritch/machincast/issues/674)) | — | lire | lire |
| `log` | insérer (sans `RETURNING`) ; retrouver son démarrage précédent par `machincast_previous_start`, sans lire ([#342](https://github.com/dascritch/machincast/issues/342)) | insérer (sans `RETURNING`, [#341](https://github.com/dascritch/machincast/issues/341)) | lire | lire |
| `api_users` | — | — | lire, insérer, modifier, supprimer | lire |
| `api_sessions` | — | — | lire, insérer, modifier | lire, insérer, modifier |
| `api_browsers` | — | — | lire, supprimer | lire, insérer, modifier `used_at` |
| `parameters` | lire ; insérer, modifier, à son démarrage ([#123](https://github.com/dascritch/machincast/issues/123), migration `0015.parameters-player-import`) | — | lire, insérer, modifier, supprimer | — |
| `tag_types` | lire | lire | lire, insérer, modifier, supprimer | lire |
| `tags` | lire | lire, insérer | lire, insérer, modifier, supprimer | lire |
| `sound_tags` | lire | lire, insérer, supprimer | lire, insérer, supprimer | lire |
| `_yoyo_migration`, les migrations appliquées | lire, pour vérifier qu'un plugin est installé ([#759](https://github.com/dascritch/machincast/issues/759), migration `0016.migrations-read`) | lire | lire | lire |

Une vue lit ses tables avec les droits de qui l'interroge (`security_invoker`), et n'est ouverte, en lecture seule, qu'aux rôles qui lisent toutes ses tables ([#780](https://github.com/dascritch/machincast/issues/780)) : la lecture, l'interface et l'intranet pour `targets`, `located_sounds`, `unfolded_items` et `named_plays` ; l'indexation, l'interface et l'intranet pour `indexed_directories`.

L'indexation ne supprime aucun sonore : un fichier disparu fait passer son sonore à l'état `missing`.
Elle ne supprime que des lignes de `bank_sounds`, pour retirer d'une banque les sonores hors de ses durées ([#195](https://github.com/dascritch/machincast/issues/195), [§ 6.2](6-binaire-indexation.md#62-indexation-des-répertoires-de-banques)).
L'indexation note au log ses démarrages et ses fins sans le lire : la fonction `machincast_previous_start(program)`, `SECURITY DEFINER`, exécutable par elle seule parmi les rôles, ne lui rend que l'heure, le pid et la fin du dernier démarrage noté d'un programme ([#341](https://github.com/dascritch/machincast/issues/341), [§ 5.2](5-binaire-lecture.md#52-écritures)).
Quand l'interface supprime un élément, les références dans `airplay` et `log` passent à vide avec les droits du propriétaire des tables ; l'interface n'a pas besoin de droit d'écriture sur ces deux tables.
