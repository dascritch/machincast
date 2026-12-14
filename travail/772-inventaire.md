# Inventaire instrumenté du chemin de diffusion (voie bloquée)

Inventaire des fonctions et requêtes exécutées sur le parcours de `tests/features/blocked_playback.feature`.
Ce chemin couvre le cycle complet : démarrage, sélection, diffusion normale, voie bloquée, substitution après `GUARD_DELAY` et enregistrement de l'incident.

## Chemin parcouru par le scénario

1. **Démarrage** (`Broadcast.start`) : fermeture des passages non terminés, purge des expirations, publication initiale.
2. **Premier pas sans voie** (`Broadcast._without_track`) : décision de l'ordonnanceur, sélection du premier sonore `f1`, démarrage de la lecture et réservation du suivant `f2`.
3. **Diffusion de `f1`** : surveillance des fins de voie, avancement du temps, préparation de l'enchaînement.
4. **Fin de `f1` et démarrage de `f2`** : clôture du passage de `f1`, démarrage de `f2` dont la voie est simulée bloquée (`BlockedTrack`), réservation de `f3`.
5. **Détection du blocage** (`Broadcast._discard_blocked_playback`) : l'horloge virtuelle dépasse `GUARD_DELAY` (10 s), la voie bloquée est coupée, son passage se termine avec l'incident `lecture bloquée`.
6. **Substitution** : le pas suivant constate l'absence de voie en cours, l'ordonnanceur sélectionne `f3`, `f3` démarre.

## Inventaire par port

| Port | Fonction ou point d'appel | Requête ou table sous-jacente | Rôle dans le scénario |
| --- | --- | --- | --- |
| `ScheduleRepository` | `read_grid` | `events` | Lecture de la grille active |
| `ScheduleRepository` | `read_event` | `events` | Lecture d'un événement par identifiant |
| `ScheduleRepository` | `read_items` / `read_item` | `event_items` | Lecture des éléments d'un événement |
| `ScheduleRepository` | `in_sequence` / `read_sequence` | `sequence_items`, `sequences` | Parcours d'une séquence |
| `ScheduleRepository` | `sequence_of_item` | `sequence_items` | Retrouve la séquence d'un élément |
| `ScheduleRepository` | `has_no_repeat` | `banks.no_repeat` | Règle d'anti-répétition de banque (posé par 773) |
| `ScheduleRepository` | `grid_fingerprint` | Hash sur la table `events` | Détection d'un changement de grille |
| `ScheduleRepository` | `sequence_name` | `sequences.internal_name` | Nom de la séquence |
| `ScheduleRepository` | `sequence_and_bank_names` | `sequences`, `banks` | Contexte pour la publication et l'état |
| `ScheduleRepository` | `event_data` (`plugin_points`) | `events.public_name` | Données de l'événement transmises aux plugins |
| `SoundRepository` | `choose_sound` | `sounds`, `banks` | Tirage d'un sonore jouable dans une banque |
| `SoundRepository` | `playable_sound` | `sounds` | Vérification de la validité d'un sonore |
| `SoundRepository` | `playing_parameters` | `sounds`, `banks`, `fades` | Durée, adresses, volumes et paramètres de crossfade |
| `SoundRepository` | `file_on_record` (`check_before_playback`) | `sounds.location`, `modified_at`, `size` | Existence et conformité du fichier sur disque |
| `SoundRepository` | `health` (`is_healthy`) | `sounds` | État sain d'un sonore pour la réservation |
| `SoundRepository` | `sound_properties` (`plugin_points`) | `sounds.properties` | Propriétés du sonore pour le calcul du gain et des effets |
| `AirplayRepository` | `close_unfinished` | `airplay` | Clôture des passages interrompus au lancement |
| `AirplayRepository` | `expire` | `history_exclusions` | Expiration des exclusions temporaires |
| `AirplayRepository` | `begin_play` | `airplay` | Enregistrement du démarrage d'un passage |
| `AirplayRepository` | `finish_play` | `airplay` | Enregistrement de la fin ou de l'incident d'un passage |
| `AirplayRepository` | `record` | `log` | Écriture dans le journal des incidents et événements |
| `AirplayRepository` | `last_play` | `airplay` | Dernier passage diffusé |
| `AirplayRepository` | `last_item` | `airplay` | Dernier élément joué dans une occurrence |
| `AirplayRepository` | `last_play_of_banks` | `airplay` | Dernier passage issu d'une liste de banques |
| `AirplayRepository` | `played_files` | `airplay` | Fichiers déjà joués (rejeu de session) |
| `AirplayRepository` | `read_plays` | `airplay` | Lecture des derniers passages pour l'affichage public |
| `AirplayPublisherPort` | `outputs.lend` | — | Publication de l'occurrence qui prête son nom |
| `AirplayPublisherPort` | `outputs.started_play` | — | Notification du démarrage d'un passage vers l'extérieur |
| `AirplayPublisherPort` | `outputs.finished_play` | — | Notification de fin de passage et mise à jour playlist/page |

## Décision sur les points d'extension

Les points d'extension de `plugin_points` qui utilisent la connexion s'alignent sur les dépôts selon la nature de leurs données :

- `sound_gain` et `sound_effects` lisent `sound_properties` : rattachés à `SoundRepository`.
- `event_data` lit `event_public_name` : rattaché à `ScheduleRepository`.
- `sequence_data` lit `sequence_names` : rattaché à `ScheduleRepository`.

## Prochaine étape

L'étape 2 pose le test rouge du filet de sécurité dans `tests/integration_ci/`.
Le test utilise le moteur simulé et l'horloge virtuelle sans accès PostgreSQL ni GStreamer.
