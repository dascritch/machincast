# Rappel P.R.A. (backup_reminder)

Un bandeau qui rappelle de refaire les exports de la base et des paramètres, et de copier les sonores hors de l'ordinateur, pour un plan de reprise d'activité ([#828](https://github.com/dascritch/machincast/issues/828)).
Le plugin ne copie rien lui-même.

- Guide d'utilisation : [doc/rappel-pra.md](doc/rappel-pra.md).
- Écrire un plugin : [doc/fr/developpement/plugins.md](../../doc/fr/developpement/plugins.md).

## Installer

Le cocher dans l'onglet « Plugins » des « Paramètres du service… », puis valider.
Il n'a ni table ni colonne à lui : ses délais sont un paramètre de la table `parameters` du cœur, portée `backup_reminder`.
Relancer ensuite l'interface, qui le charge au démarrage.

## Déployer par Ansible

Les délais peuvent venir de `machincast.toml`, importés en base par `./install.sh`, ou au démarrage de Machin interface :

```toml
[plugins]
enabled = ["backup_reminder"]

[parameters.backup_reminder.reminder]
first = 60   # rappeler 60 jours après un export, de 30 à 90
later = 30   # « Me le rappeler plus tard » attend 30 jours, de 30 à 90
```

## Ce qu'il contient

| Chemin | Rôle |
| --- | --- |
| `manifest.json` | S'accroche à `Machin_interface`. |
| `src/machincast_backup_reminder/reminder.py` | Le dernier export de chaque sorte, d'après les noms de `fichiers-machincast.txt`, et ceux à refaire ; ni Qt, ni base. |
| `src/machincast_backup_reminder/watch.py` | Le bandeau et son bouton, par le point « interface.banners ». |
| `src/machincast_backup_reminder/settings.py` | La fenêtre du plugin, menu « Plugins » : les derniers exports, et les deux délais. |
| `src/machincast_backup_reminder/reminder_repository.py` | Le port par lequel le plugin lit et garde ses délais. |
| `src/machincast_backup_reminder/reminder_postgres.py` | Son paramètre dans la table `parameters`. |
| `src/machincast_backup_reminder/texts.py` | Ses textes, et leur traduction. |
| `tests/` | Ses scénarios, lancés par `bin/Machin dev-test`, après ceux du cœur : ses règles en mémoire (`reminder_rules.feature`), le plugin dans Machin interface (`backup_reminder.feature`), et la suite de contrat de son port (`contrat/`). |

## Ses données

```json
{"scope": "backup_reminder", "name": "reminder", "public": {"first": 60, "later": 30, "silent_until": "2027-01-30T12:00:00+01:00"}}
```

`silent_until` est l'instant jusqu'auquel « Me le rappeler plus tard » fait taire le bandeau.
