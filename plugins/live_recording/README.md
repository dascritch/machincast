# Enregistrement du direct (live_recording)

Les feeds et les entrées audio choisis s'enregistrent pendant leur diffusion, à leur source, sans les traitements de l'antenne ([#733](https://github.com/dascritch/machincast/issues/733)).

- Guide d'utilisation : [doc/enregistrement-du-direct.md](doc/enregistrement-du-direct.md).
- Écrire un plugin : [doc/fr/developpement/plugins.md](../../doc/fr/developpement/plugins.md).

## Installer

Le cocher dans l'onglet « Plugins » des « Paramètres du service… », puis valider et relancer la diffusion.
Il n'a ni table ni colonne à lui : ses réglages sont dans la table `parameters` du cœur.

## Ce qu'il contient

| Chemin | Rôle |
| --- | --- |
| `manifest.json` | S'accroche à `Machin_cast` et à `Machin_interface`. |
| `src/machincast_live_recording/recorder.py` | Dans Machin cast, l'enregistrement de chaque passage, dans son fil. |
| `src/machincast_live_recording/live_source.py` | La source, ouverte par GStreamer : un feed, ou une entrée audio. |
| `src/machincast_live_recording/recordings.py` | Les réglages, les formats et le nom des fichiers. |
| `src/machincast_live_recording/window.py` | La fenêtre du plugin, menu « Plugins ». |
| `src/machincast_live_recording/recordings_repository.py` | Le port par lequel le plugin lit la base et y écrit. |
| `src/machincast_live_recording/recordings_postgres.py` | Ses requêtes. |
| `src/machincast_live_recording/texts.py` | Ses textes, et leur traduction. |
| `tests/` | Ses scénarios, et la suite de contrat de son port. |

## Ses données

Ses réglages s'écrivent aussi dans `machincast.toml` :

```toml
[parameters.live_recording.recorder]
# Les numéros des feeds à enregistrer.
feeds = [3]
directory = "/srv/enregistrements"
# ".flac", ".ogg" ou ".mp3" ; rate, en kb/s, ne sert pas en FLAC.
extension = ".flac"
rate = 192
```
