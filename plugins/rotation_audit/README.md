# Audit des rotations (rotation_audit)

Le temps estimé entre deux passages d'un même titre de chaque banque de la liste d'un événement, le fil musical par défaut, et le nombre de passages d'un titre par semaine, comparés à la rotation visée : « rotation lourde », un titre toutes les 4 heures, à une heure près ; « rotation moyenne », toutes les 8 heures, à deux heures près ([#433](https://github.com/dascritch/machincast/issues/433)).
Le plugin n'est qu'un indicateur : il ne force rien.

- Guide d'utilisation : [doc/rotations.md](doc/rotations.md).
- Écrire un plugin : [doc/fr/developpement/plugins.md](../../doc/fr/developpement/plugins.md).

## Installer

Le cocher dans l'onglet « Plugins » des « Paramètres du service… », puis valider, et régler les rotations visées dans sa fenêtre, menu « Plugins », « Audit des rotations ».
Il n'a ni table ni colonne à lui : les rotations visées et l'événement estimé sont des paramètres de la table `parameters` du cœur, portées `rotation_audit` et `rotation_audit_settings`.
Relancer ensuite l'interface, qui le charge au démarrage.

## Déployer par Ansible

Les rotations visées peuvent venir de `machincast.toml`, importées en base par `./install.sh`, ou au démarrage de Machin interface, sous le numéro de la banque en base :

```toml
[plugins]
enabled = ["rotation_audit"]

[parameters.rotation_audit.bank-12]
interval = 4.0   # un titre toutes les 4 heures
margin = 1.0     # à une heure près

[parameters.rotation_audit_settings.event]
event = 3        # l'événement estimé ; sans lui, le premier fil musical
```

## Ce qu'il contient

| Chemin | Rôle |
| --- | --- |
| `manifest.json` | S'accroche à `Machin_interface`. |
| `src/machincast_rotation_audit/estimate.py` | L'estimation : l'événement estimé, le cycle de la liste, l'intervalle d'un titre, ses passages par semaine, l'état face à la rotation visée. |
| `src/machincast_rotation_audit/settings.py` | La fenêtre du plugin, menu « Plugins » : l'événement estimé, ses rotations, les rotations visées. |
| `src/machincast_rotation_audit/section.py` | L'avertissement de la fiche d'une banque, par le point « interface.bank_card ». |
| `src/machincast_rotation_audit/rotations_repository.py` | Le port par lequel le plugin lit les événements et leurs listes, et règle les rotations visées. |
| `src/machincast_rotation_audit/rotations_postgres.py` | Ses requêtes, et ses paramètres dans la table `parameters`. |
| `src/machincast_rotation_audit/texts.py` | Ses textes, et leur traduction. |
| `tests/` | Ses scénarios, lancés par `bin/Machin dev-test`, après ceux du cœur : ses règles en mémoire (`rotation_rules.feature`), le plugin dans MachinCast (`rotation_audit.feature`), et la suite de contrat de son port (`contrat/`). |

## Ses données

```json
{"scope": "rotation_audit", "name": "bank-12", "public": {"interval": 4.0, "margin": 1.0}}
```
