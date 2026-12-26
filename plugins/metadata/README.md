# Métadonnées (metadata)

Les métadonnées des émissions et de la radio : le lien du podcast, la page Facebook, le partenaire, le logo…, liens, textes, adresses e-mail et images, que le plugin « push » pousse et que le plugin « calendrier » exporte ([#649](https://github.com/dascritch/machincast/issues/649)).

- Guide d'utilisation : [doc/metadonnees.md](doc/metadonnees.md).
- Écrire un plugin : [doc/fr/developpement/plugins.md](../../doc/fr/developpement/plugins.md).

## Installer

Le cocher dans l'onglet « Plugins » des « Paramètres du service… », puis valider, et régler ses champs dans sa fenêtre, menu « Plugins », « Métadonnées ».
Il n'a ni table ni colonne à lui : ses champs et le répertoire des documents sont des paramètres de la table `parameters` du cœur, portées `metadata_field` et `metadata_settings` ; les valeurs d'une émission sont dans sa colonne `properties`.
Relancer ensuite la diffusion et l'interface, qui le chargent au démarrage.

## Déployer par Ansible

Les champs peuvent venir de `machincast.toml`, importés en base par `./install.sh`, ou au démarrage de Machin player et de Machin interface :

```toml
[plugins]
enabled = ["metadata", "push"]

[parameters.metadata_field.podcast]
kind = "url"          # url, text, image ou email
inherit = true        # une émission sans lien prend celui de la radio
value = "https://radio.example/podcasts"
position = 0          # l'ordre des champs dans la fiche

[parameters.metadata_settings.directory]
path = "/srv/machincast/documents"   # où les images sont copiées
```

## Ce qu'il contient

| Chemin | Rôle |
| --- | --- |
| `manifest.json` | S'accroche à `Machin_interface` et à `Machin_player`. |
| `src/machincast_metadata/fields.py` | Les champs, leurs types, la valeur de la radio, et ce qu'ils refusent. |
| `src/machincast_metadata/catalogue.py` | Sa réponse au point « grid.event_metadata », de mémoire, relue au plus toutes les 30 secondes. |
| `src/machincast_metadata/section.py` | L'encadré « Métadonnées » de la fiche d'un événement, par le point « interface.event_card ». |
| `src/machincast_metadata/settings.py` | La fenêtre du plugin, menu « Plugins » : les champs et le répertoire des documents. |
| `src/machincast_metadata/documents.py` | La copie des images dans le répertoire des documents. |
| `src/machincast_metadata/metadata_repository.py` | Le port par lequel le plugin lit et règle les champs, le répertoire et les valeurs. |
| `src/machincast_metadata/metadata_postgres.py` | Ses requêtes, et l'écriture de `properties`, sous la seule clé du plugin. |
| `src/machincast_metadata/texts.py` | Ses textes, et leur traduction. |
| `tests/` | Ses scénarios, lancés par `bin/Machin dev-test`, après ceux du cœur : ses règles en mémoire (`metadata_rules.feature`), le plugin dans MachinCast (`metadata.feature`), et la suite de contrat de son port (`contrat/`). |

## Ses données

```json
{"metadata": {"podcast": "https://radio.example/matinale", "logo": "/srv/machincast/documents/logo-12.png"}}
```
