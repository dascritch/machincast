# Cartouchier (cartwall)

Des boutons tactiles dans Machin webserver, qui agissent sur l'antenne, réglés par compte de l'API dans Machin interface ([#512](https://github.com/dascritch/machincast/issues/512), plugin de [#348](https://github.com/dascritch/machincast/issues/348)).

- Guide d'utilisation : [doc/cartouchier.md](doc/cartouchier.md).
- Écrire un plugin : [doc/fr/developpement/plugins.md](../../doc/fr/developpement/plugins.md).

## Installer

Le cocher dans l'onglet « Plugins » des « Paramètres du service… », puis valider : MachinCast crée sa table `cartwall__buttons`, après une sauvegarde de la base, en lançant son `install.sh`.
Relancer ensuite le serveur intranet et l'interface.
Ses boutons sont sur l'accueil de l'intranet, qu'ouvrent les plugins « API » et « Espace web » : les cocher aussi.

À la main, ou dans `machincast.toml` :

```bash
plugins/cartwall/install.sh --simulation   # ce qui serait fait
plugins/cartwall/install.sh                # sa table cartwall__buttons, après une sauvegarde de la base
```

```toml
[plugins]
enabled = ["cartwall"]
```

`plugins/cartwall/install.sh --remove` retire sa table, et les boutons de tous les comptes, après une sauvegarde ; aucune table de MachinCast n'est touchée.

## Ce qu'il contient

| Chemin | Rôle |
| --- | --- |
| `manifest.json` | S'accroche à `Machin_webserver` et `Machin_interface`. |
| `migrations/` | La table `cartwall__buttons` : les boutons de chaque compte, lus par l'intranet, réglés par l'interface. |
| `src/machincast_cartwall/intranet.py` | Sa section sous l'accueil, les boutons du compte, et les routes `GET /api/v1/plugins/cartwall/buttons`, `POST /api/v1/plugins/cartwall/press`. |
| `src/machincast_cartwall/settings.py` | Les boutons de chaque compte, dans la fenêtre du plugin, menu « Plugins » de l'interface. |
| `src/machincast_cartwall/buttons.py` | Les règles, sans base ni Qt : les actions, la demande que chacune envoie à Machin player, et pourquoi un bouton ne peut pas servir. |
| `src/machincast_cartwall/buttons_repository.py` | Son port ([#912](https://github.com/dascritch/machincast/issues/912)) : les comptes, les cibles, les boutons lus et réglés. |
| `src/machincast_cartwall/buttons_postgres.py` | Son adaptateur PostgreSQL, seul à écrire du SQL. |
| `static/` | La feuille de style et le script de la page. |
| `tests/` | Ses scénarios, lancés par `bin/Machin dev-test`, après ceux du cœur : ses règles et la fenêtre des réglages en mémoire (`cartwall_rules.feature`, `settings.feature`), le plugin dans l'intranet (`cartwall.feature`), et la suite de contrat de son port (`contrat/`). |

## L'API

- `GET /api/v1/plugins/cartwall/buttons`, pour tout compte : `{"buttons": [{"id", "label", "colour", "action", "target", "blank", "usable", "reason"}]}`, les boutons du compte, et pourquoi chacun ne peut pas servir maintenant.
- `POST /api/v1/plugins/cartwall/press`, `{"button": <identifiant>, "request_id": "<identifiant>"}`, pour un compte « actions API » : l'identifiant de la demande est transmis tel quel à Machin player. 200 `{"outcome": "done"}` si Machin player l'a fait ; 409 `{"outcome": "refused", "reason": …}` s'il l'a refusée ; 504 `{"outcome": "unknown", "reason": …}` s'il n'a pas répondu, invitation à vérifier l'antenne avant d'appuyer de nouveau ; 404 pour le bouton d'un autre compte ; 400 sans bouton ou sans identifiant lisible ; 403 pour un compte « consulter ».
