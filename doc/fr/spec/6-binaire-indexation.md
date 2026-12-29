# 6. Binaire indexation

`Machin_indexer` est lancé toutes les heures, en indexation rapide, par le minuteur `machincast-indexing.timer` du service de diffusion installé ([§ 10](10-installation.md)) ; il est aussi déclenché depuis l'interface, par son menu ([§ 8.11](8-interface-graphique/8.11-menu.md), [#38](https://github.com/dascritch/machincast/issues/38)), dans un processus à part avec la fenêtre de son journal (`--window`, [#120](https://github.com/dascritch/machincast/issues/120)), ou depuis un terminal.
Une seule indexation rapide et un seul audit complet à la fois sur une base ([#401](https://github.com/dascritch/machincast/issues/401)) : chacun tient le verrou consultatif de PostgreSQL de son mode (`pg_try_advisory_lock`, `indexer.LOCKS`) pendant tout son passage, et un deuxième du même mode s'arrête aussitôt, sans rien toucher (code de sortie 3, `indexer.ONGOING_CODE`, [#455](https://github.com/dascritch/machincast/issues/455), `indexation refusée : une autre indexation rapide est en cours sur cette base`, ou `un autre audit complet`).
Une indexation rapide et un audit complet tournent donc ensemble, et l'audit d'un sonore nommé (`--sound`, la vérification de l'interface) ne prend aucun verrou.
Deux parcours qui trouvent le même nouveau fichier ne l'enregistrent qu'une fois : chaque enregistrement et chaque rattachement du parcours tient, le temps de sa transaction, un troisième verrou (`pg_advisory_xact_lock`, `directories.DIRECTORIES_LOCK`), que l'autre parcours attend.
Une indexation peut être arrêtée entre deux fichiers ; le travail fait est gardé.

## 6.0 Modes d'indexation

Deux modes ([#69](https://github.com/dascritch/machincast/issues/69)).

- **Indexation rapide**, par défaut : un nouveau fichier est enregistré à l'état `preview`, sans être décodé ([§ 6.2](#62-indexation-des-répertoires-de-banques)).
	Seuls les sonores en aperçu, et ceux dont le fichier a changé depuis sa dernière vérification (date de modification ou taille, [#10](https://github.com/dascritch/machincast/issues/10)), sont ensuite décodés et leurs tags lus.
	Pour les autres, seule la présence du fichier est contrôlée : un fichier disparu passe quand même son sonore à `missing`.
	Un sonore `missing` dont le fichier est revenu est décodé, même si sa date et sa taille n'ont pas changé.
	Un fichier jamais vérifié, sans date ni taille enregistrées, n'est pas comparé.
- **Audit complet**, option `--full-audit` : les sonores de type fichier sont décodés, comme décrit ci-dessous ; lui seul mesure les silences ([#146](https://github.com/dascritch/machincast/issues/146), [§ 6.1](#61-vérification-des-sonores-existants-hors-streams)).
	Il saute un sonore déjà audité au même seuil de silence (`audited_at`, `audit_threshold`) dont le fichier n'a pas changé depuis : date de modification au plus égale à celle de l'audit, date et taille égales à celles enregistrées ([#206](https://github.com/dascritch/machincast/issues/206), `check.already_audited`).
	Il ne décode donc que les sonores jamais audités, ceux dont le fichier a changé, et tous après un changement de `silences.threshold`.
	Une ligne d'information compte les sonores sautés (« 120 sonores déjà audités au seuil de -40 dB, aux fichiers inchangés : non décodés ; --force décode tous les sonores ») ; le bilan ne les compte pas parmi les vérifiés.
	Un fichier disparu est toujours repéré.
	La règle vaut pour tout audit complet : général, demandé ou d'un seul sonore.
	**`--force`**, avec `--full-audit` seulement (sinon code 2), décode tous les sonores, comme avant : c'est lui qui repère un fichier abîmé sans que sa date ni sa taille aient changé.
- **Audit demandé** ([#114](https://github.com/dascritch/machincast/issues/114)) : un sonore marqué depuis l'interface (`audit_requested`) est audité en entier par la prochaine indexation, même rapide : décodé, ses silences mesurés au seuil de la configuration.
	Sa marque s'efface quand son fichier est trouvé et vérifié ; l'audit complet et `--sound` l'effacent aussi.
	Un sonore déjà audité au même seuil, au fichier inchangé, n'est pas redécodé : sa marque s'efface quand même ([#206](https://github.com/dascritch/machincast/issues/206)).
- **Un seul sonore**, option `--sound N` ([#181](https://github.com/dascritch/machincast/issues/181)) : seul le sonore N est vérifié, rapidement ou en audit complet, sans parcours des répertoires, sans aucun verrou, même pendant une indexation rapide ou un audit complet ([#401](https://github.com/dascritch/machincast/issues/401)), et sans document d'audit ; ses anomalies vont sur la sortie d'erreur.
	Son verdict a sa ligne, sans bilan ensuite ([#1000](https://github.com/dascritch/machincast/issues/1000)) : il compterait un seul sonore, à chaque analyse, dans le journal de Machin player.
	Un sonore inconnu ou un stream est refusé (code 1), `--window` aussi (code 2).
	C'est ainsi que `Machin_player` fait analyser le prochain sonore ([§ 5.1](5-binaire-lecture.md#51-lecture-audio)).
- **Effacer les fondus**, option `--reset-fades` ([#1225](https://github.com/dascritch/machincast/issues/1225)) : rien n'est indexé, et le lancement n'est pas noté au log.
	Les sonores qui ont un crossfade, un point ou une position de fondu les perdent (`queries.reset_fades`), et `crossfade_start` et `crossfade_end` sortent d'`edited_fields`.
	Avec `--sound N`, seul le sonore N ; avec une autre option de l'indexation, refus (code 2).
	STDOUT dit combien de sonores ont changé, même zéro.

## 6.1 Vérification des sonores existants (hors streams)

- Type du fichier, avant tout décodage ([#121](https://github.com/dascritch/machincast/issues/121), `machincast.indexer.file_type`) : libmagic lit ses premiers octets, et le type est enregistré dans `mime_type`.
	Un type `audio/…`, ou un conteneur sonore (`video/mp4`, `application/ogg`), est décodé.
	Un type indéterminé (`application/octet-stream`, `inode/x-empty`) aussi : le décodage tranche.
	Tout autre type donne le verdict **non supporté**, sans décodage : sonore `preview`, `scheduled`, `active`, `corrupt` ou `unsupported` passé `unsupported`, les autres états conservés.
	Un fichier non supporté qui devient sain repasse `active`, compté parmi les rétablis.
- Décodage complet du fichier (GStreamer), pour s'assurer qu'il n'est pas endommagé ([#7](https://github.com/dascritch/machincast/issues/7)).
	Le fichier est décodé sans être joué, bien plus vite que le temps réel (une dizaine de minutes de son en moins d'une seconde).
- GStreamer est tolérant : la plupart des fichiers tronqués ou corrompus se décodent sans erreur, en un son plus court ou parasité.
	Le verdict repose donc sur trois signes :
	- **introuvable** : aucun fichier à son emplacement ;
	- **illisible** : erreur de GStreamer (fichier qui n'est pas du son, vide, conteneur cassé), aucun son décodé, ou décodage qui ne progresse plus pendant 30 secondes (disque ou partage réseau bloqué).
		Un décodage qui ne produit aucun son en 2,5 secondes est repris depuis le début, jusqu'à six tentatives : `decodebin` se bloque au démarrage d'un AIFF, une fois sur cinq à dix avec GStreamer 1.24 ([#280](https://github.com/dascritch/machincast/issues/280)), environ une fois sur vingt-cinq avec GStreamer 1.28 ([#284](https://github.com/dascritch/machincast/issues/284)), et un disque réseau en veille a ainsi 15 secondes pour répondre ;
	- **endommagé** : rupture de continuité dans le son décodé, signe que le décodeur a sauté des données (constaté en MP3, Ogg, M4A et AAC brut) ;
	- **endommagé** : durée décodée plus courte que la durée annoncée par l'en-tête, au-delà de 75 ms ou de 0,1 % (fichier tronqué ou trames perdues, constaté en FLAC et M4A).
- Limites propres aux formats : des octets altérés dans un WAV passent inaperçus (ni somme de contrôle ni trames) ; un WAV, un Ogg, un MP3 sans en-tête de durée ou un AAC brut (`.aac`, sans durée annoncée) tronqué se décode comme un fichier plus court et sain.
- Fichier sain : la durée décodée, la date de modification et la taille du fichier sont enregistrées ; un sonore `preview` ou `corrupt` devient `active`, ou `scheduled` avant sa date de début de diffusion ([#962](https://github.com/dascritch/machincast/issues/962)).
- Le verdict s'écrit sur la ligne du sonore telle qu'elle est à la fin de l'examen, pas telle qu'elle était lue avant ([#561](https://github.com/dascritch/machincast/issues/561)) : un titre saisi ou un sonore désactivé dans l'interface pendant l'examen le restent, et un sonore supprimé ou déplacé entre-temps n'est pas réécrit.
- Silences, en audit complet seulement ([#146](https://github.com/dascritch/machincast/issues/146), `machincast.indexer.decoding`) : un élément `level` de GStreamer, entre `audioconvert` et `fakesink`, relève le niveau crête de chaque tranche de 10 ms, par canal.
	Le début détecté va du début du son décodé à la première tranche dont le canal le plus fort atteint le seuil (`silences.threshold`, -40 dB par défaut) ; la fin détectée, de la fin de la dernière tranche qui l'atteint à la fin du son décodé.
	Un fichier sain enregistre ses silences dans `detected_start` et `detected_end`, `NULL` tous deux s'il n'atteint jamais le seuil, sauf ceux listés dans `edited_fields`.
	Les silences d'un fichier défectueux, ou d'un fichier décodé par l'indexation rapide, ne changent pas.
	Un nouveau seuil vaut donc pour les audits complets suivants, y compris l'analyse au dernier moment ([§ 5.1](5-binaire-lecture.md#51-lecture-audio)).
- Niveau, en audit complet seulement ([#642](https://github.com/dascritch/machincast/issues/642), `machincast.indexer.loudness`) : le son décodé passe, à 48 kHz en flottants (`audioresample`, `capsfilter`), par `level`, puis par la pondération K de l'ITU-R BS.1770 (deux `audioiirfilter`, aux coefficients de la recommandation).
	La crête absolue est le plus grand échantillon avant la pondération, en dBFS, la référence de la saturation ; la sonie intégrée EBU R128, en LUFS, se calcule avec numpy, sur des blocs de 400 ms qui se recouvrent de 75 %, sous la porte absolue de −70 LUFS puis sous la porte relative, 10 LU sous la sonie des blocs retenus ; les canaux comptent 1, au-delà du troisième 1,41, le LFE d'un 5.1 rien.
	Une sinusoïde de 1 kHz à −23 dBFS sur les deux canaux d'un stéréo, ou à −20 dBFS en mono, fait −23 LUFS (EBU Tech 3341).
	Un fichier sain audité les range dans `properties` → `loudness`, au dixième près, sans toucher aux autres clés ; `integrated` est `null` pour un son plus court qu'un bloc ou qui n'atteint jamais la porte absolue, `peak` pour un silence numérique.
	La crête de chacune des dix secondes qui suivent le silence du début, et qui précèdent celui de la fin, l'accompagne, `start_peaks` et `end_peaks`, avec `start_from` et `end_from` ([#823](https://github.com/dascritch/machincast/issues/823)) : un sonore dont la mesure date d'avant elles compte comme jamais audité, et l'audit complet suivant les mesure.
	Un fichier défectueux, ou décodé par l'indexation rapide, garde sa mesure.
	Un fichier sain audité sans mesure, par une version d'avant elle, compte comme jamais audité : l'audit complet suivant le décode et le mesure, son fichier inchangé ([#646](https://github.com/dascritch/machincast/issues/646)).
- Fichier illisible ou endommagé : signalé sur STDERR, sonore `preview`, `scheduled` ou `active` passé `corrupt`.
- Fichier introuvable (supprimé ou déplacé) : signalé sur STDERR, sonore `preview`, `scheduled`, `active` ou `corrupt` passé `missing`.
	Un fichier déplacé sera réindexé comme nouveau sonore ; un fichier revenu sain rend son sonore `missing` actif, ou `scheduled` avant sa date de début de diffusion ; endommagé, `corrupt`.
- Un sonore `disabled` ou `expired` garde son état ; son fichier défectueux est quand même signalé ([§ 3.1](3-base-de-donnees.md#sounds), [#66](https://github.com/dascritch/machincast/issues/66)).
- Chaque décodage libère tout ce qu'il a ouvert : une indexation de milliers de fichiers ne garde aucun descripteur de fichier ouvert ([#149](https://github.com/dascritch/machincast/issues/149)).
- Décodeur GStreamer absent pour un format : la vérification s'arrête et indique les paquets à installer, sans changer l'état du sonore, car le fichier n'y est pour rien.
- Date de modification ou taille changée : nouvelle vérification complète, mise à jour de la durée et des tags, **sans toucher aux champs édités à la main**.

## 6.2 Indexation des répertoires de banques

- Parcours récursif de chacun des répertoires de chaque banque ([#9](https://github.com/dascritch/machincast/issues/9)), avant la vérification des sonores, dans le même passage : un nouveau fichier, enregistré à l'état `preview`, est décodé aussitôt après, en indexation rapide comme en audit complet.
- Formats : mp3, AAC en conteneur MP4 (`.m4a`) ou brut en trames ADTS (`.aac`), ogg, flac, wav, reconnus à l'extension `.mp3`, `.m4a`, `.aac`, `.ogg`, `.flac` ou `.wav`, quelle que soit sa casse.
	L'AIFF (`.aiff`, `.aif`) n'est pas pris en charge ([#284](https://github.com/dascritch/machincast/issues/284)) : GStreamer en bloque parfois le démarrage, sans erreur ni son, avec 1.24 comme avec 1.28 (`decodebin`, 44 sur 1 000 ; `playbin`, 36 sur 300 en temps réel ; [mesures](../developpement/poste.md#mesurer-les-blocages-de-gstreamer)).
	L'indexation l'ignore, comme une extension inconnue (`protection.INDEXED_EXTENSIONS`) ; un AIFF déjà en base y reste, se joue et se vérifie, sans garantie.
	Il reste un fichier sonore protégé (`protection.SOUND_EXTENSIONS`, [#96](https://github.com/dascritch/machincast/issues/96)).
	L'extension `.mp4`, souvent une vidéo, n'est pas prise.
	Les autres fichiers sont ignorés, ainsi que les fichiers et répertoires cachés (nom commençant par un point, comme les `._*` de macOS).
- Sous-répertoires parcourus dans l'ordre de leur nom ; les liens symboliques vers des répertoires ne sont pas suivis (boucles), sauf le répertoire de la banque lui-même.
	Un répertoire relatif, introuvable ou illisible est signalé sur STDERR avec le nom de la banque ; les autres sont indexés.
- Chaque fichier non encore indexé est ajouté à `sounds` (`preview`, `indexed_at` renseigné), puis rattaché à la banque en fin de liste ; les fichiers d'un même passage dans l'ordre de leur chemin.
	Sa durée et ses tags sont enregistrés par la vérification qui suit.
- L'emplacement est unique : un fichier trouvé par plusieurs banques donne un seul sonore, rattaché à chacune.
	Un sonore trouvé dans le répertoire d'une banque dont il n'est pas membre, par exemple retiré à la main, y est rattaché en fin de liste ; l'interface l'annonce au moment du retrait.
- Durées d'une banque ([#195](https://github.com/dascritch/machincast/issues/195), `machincast.indexer.directories`) : un sonore déjà connu, de durée connue, qui sort des durées minimale ou maximale d'une banque (bornes comprises dans les durées), n'y est pas rattaché.
	Un sonore de durée encore inconnue, un nouveau fichier par exemple, trouvé dans le répertoire d'une banque qui a des durées, n'y est rattaché qu'après la vérification, même arrêtée, s'il est dans ses durées ou que sa durée reste inconnue (`attach_in_waiting`, [#210](https://github.com/dascritch/machincast/issues/210)) : sinon, il n'y passe jamais, sans ligne au journal ni rattachement ou retrait au bilan.
	Après la vérification, chaque indexation, rapide ou audit complet, retire de chaque banque les sonores dont la durée en base est connue et sort de ses durées, qu'ils viennent de ses répertoires ou qu'ils aient été ajoutés à la main (`remove_outside_durations`).
	`--sound N` le fait pour ce seul sonore ; une indexation arrêtée et la vérification des fichiers ajoutés depuis l'interface ne retirent rien.
	La durée comparée est la durée complète en base, même saisie à la main ; un sonore de durée inconnue, un stream par exemple, n'est jamais retiré.
	Seule la ligne de `bank_sounds` disparaît : le sonore reste en base, dans ses autres banques, séquences et événements, et son fichier n'est jamais touché.
	Un retrait libère sa position, sans renuméroter les autres.
- Une transaction par fichier : une interruption garde le travail fait.

### Tags ([#8](https://github.com/dascritch/machincast/issues/8))

- Les tags sont lus par GStreamer pendant le décodage complet de la vérification, sans autre lecture du fichier : ID3 (MP3), Vorbis comments (Ogg, FLAC), atomes MP4 (M4A), chunk INFO (WAV : artiste, titre, album, genre, année seulement).
- Correspondance : artiste ← artiste ; titre ← titre ; `year` ← date de sortie ; `album`, `album_artist`, `genre`, `composer` ← tags du même nom ; `label` ← organisation (Vorbis `ORGANIZATION`) ou éditeur (ID3 `TPUB`) ; `track` ← numéro de piste.
- L'année vient d'une date, ou d'un horodatage **sans heure** : un horodatage avec heure est une date de création, comme celle qu'un M4A sans date de sortie annonce pour son conteneur, et ne devient jamais l'année du morceau.
- Jeu de caractères ([#826](https://github.com/dascritch/machincast/issues/826)) : un texte valide en UTF-8 est lu en UTF-8, même dans un tag ID3v2 qui se déclare en Latin-1 ; sinon, GStreamer le lit dans le jeu de `GST_TAG_ENCODING`, que l'indexeur fixe à ISO-8859-15 (`machincast.indexer.tags.prefer_fallback_charset`) sans écraser celui de l'exploitant.
	Cela vaut pour ID3v1, ID3v2 et le chunk INFO d'un WAV ; les commentaires Vorbis, UTF-8 par norme, ne sont pas devinés, et un texte invalide y est ignoré avec son tag.
- Textes conformés comme ceux de l'interface ([#108](https://github.com/dascritch/machincast/issues/108), [§ 8](8-interface-graphique/README.md)), puis ignorés s'ils sont vides, au profit du tag suivant ; artiste et titre tronqués à 255 caractères, la limite des colonnes.
- Pour un fichier sain, l'indexeur tient l'artiste, le titre et les clés ci-dessus à l'image des tags : un tag absent vide le champ, sauf s'il a été édité à la main.
	Les tags d'un fichier défectueux ne sont pas lus : les valeurs en base restent telles quelles.

## 6.3 Sorties

STDOUT et STDERR uniquement, plus une sortie texte au format CSV et HTML.
Dans le log, l'indexeur n'écrit que son démarrage et sa fin ([#341](https://github.com/dascritch/machincast/issues/341)), sauf pour la vérification d'un seul sonore.

- STDERR : une ligne par fichier défectueux, en retrait, avec le problème et la conséquence ; son chemin est dans la ligne qui ouvre son analyse, sur STDOUT, juste avant ([#413](https://github.com/dascritch/machincast/issues/413)) (« sonore passé erroné », « état désactivé conservé »).
	Les messages passent par `logging` : anomalies (`warning`) et erreurs (`error`) sur STDERR, informations sur STDOUT.
- Incidents ([#401](https://github.com/dascritch/machincast/issues/401), `machincast.indexer.check`) : chaque sonore est vérifié à part.
	Une erreur imprévue pendant sa vérification est un incident, sur STDERR (niveau `ERROR`) et dans le document d'audit, de verdict `incident` : `  incident, erreur imprévue pendant la vérification : <erreur> ; sonore laissé tel quel`, après la ligne qui ouvre l'analyse du fichier.
	Le sonore n'est pas modifié (ni état, ni date de vérification, ni demande d'audit), et la vérification passe au suivant ; seuls un décodeur absent et une base injoignable arrêtent tout.
	L'examen de chaque fichier (type, puis décodage) tourne dans un fil à part, que la vérification attend au plus 10 minutes (`check.AUDIT_LIMIT`) : au-delà, il est abandonné en incident, `vérification abandonnée au bout de 10 minutes`.
	Le module `signal` ne convient pas : il n'interrompt pas un appel bloqué dans GStreamer, libmagic ou le système de fichiers.
	Le fil abandonné n'écrit rien en base, et se termine seul s'il le peut.
	Un arrêt demandé, par la fermeture du journal ou de l'interface, l'abandonne de même, aussitôt ([#1013](https://github.com/dascritch/machincast/issues/1013)) : `  vérification interrompue ; sonore laissé tel quel`, sans incident.
	Le bilan se termine alors par `; N incident(s)`.
- Document d'audit ([#11](https://github.com/dascritch/machincast/issues/11), `machincast.indexer.audit`) : à chaque passage qui va au bout, un `.csv` (séparé par des points-virgules, UTF-8 avec BOM) et un `.html`, dans `/tmp`, nommés avec l'horodatage ISO 8601 du lancement en heure locale, sans fuseau : `/tmp/machincast-audit-2026-10-15T08:15:00.csv`.
	L'heure vient de `machincast.clock`.
	Une ligne par anomalie de fichier : date du passage, chemin (jamais l'identifiant du sonore), verdict, problème, conséquence ; la dernière ligne du CSV, de verdict `bilan`, porte le bilan.
	Aucune opération normale.
	Sans anomalie, le document ne porte que le bilan.
	Ses chemins sont annoncés sur STDOUT, après le bilan ; un document impossible à écrire est signalé sur STDERR, sans changer le code de sortie.
- STDOUT, au fil de l'indexation ([#120](https://github.com/dascritch/machincast/issues/120)) : une ligne par fichier trouvé dans les répertoires des banques (« nouveau sonore, ajouté à la banque … », « rattaché à la banque … » ; pour un sonore de durée encore inconnue, après la vérification, dans les seules banques dont il respecte les durées, ou « nouveau sonore » seul, [#210](https://github.com/dascritch/machincast/issues/210)), par fichier analysé, au début de son analyse (« <chemin> : analyse… », [#413](https://github.com/dascritch/machincast/issues/413) : la dernière de ces lignes nomme le fichier d'un plantage dans le décodeur), suivie de son résultat en retrait, sans le chemin : sain (« sain, Artiste – Titre ; sonore passé actif », « … ; état actif conservé ») sur STDOUT, défectueux ou incident sur STDERR ; et par retrait d'une banque ([#195](https://github.com/dascritch/machincast/issues/195) : « retiré de la banque Jingles, durée 2:01 plus longue que son maximum, 2:00 »), désigné par son chemin.
- STDOUT, à la fin, sauf avec `--sound N` : le mode et le bilan, par exemple « indexation rapide : 3 nouveaux sonores, 1 rattachement, 0 retrait ; 3 sonores vérifiés ; 1 erroné, 0 non supporté, 1 supprimé, 0 rétabli, 3 sortis d'aperçu ».
	Les nouveaux sonores et les rattachements (sonore déjà connu ajouté à une banque) viennent du parcours des répertoires ; les retraits, des durées des banques ([#195](https://github.com/dascritch/machincast/issues/195)) ; les sonores vérifiés sont ceux qui ont été décodés ; les autres nombres comptent les changements d'état.
- Code de sortie : 0 quand la vérification est allée au bout, même si des sonores ont changé d'état : ce sont des anomalies non bloquantes ; 1 si la base est injoignable ou si un décodeur manque ; 2 pour une configuration invalide.
