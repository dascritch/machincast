# Cartwall (cartwall)

Touch buttons in Machin webserver, which act on the air, set per account of the API in Machin interface ([#512](https://github.com/dascritch/machincast/issues/512), plugin of [#348](https://github.com/dascritch/machincast/issues/348)).

- User guide: [doc/cartouchier.md](doc/cartouchier.en.md).
- Writing a plugin: [doc/fr/developpement/plugins.md](../../doc/en/developpement/plugins.md).

## Installing

Tick it in the « Plugins » tab of the « Broadcast service settings… », then validate: MachinCast creates its `cartwall__buttons` table, after a backup of the database, by running its `install.sh`.
Then restart the intranet server and the interface.
Its buttons are on the home page of the intranet, which the « API » and « Web space » plugins open: tick them too.

By hand, or in `machincast.toml`:

```bash
plugins/cartwall/install.sh --simulation   # what would be done
plugins/cartwall/install.sh                # its cartwall__buttons table, after a backup of the database
```

```toml
[plugins]
enabled = ["cartwall"]
```

`plugins/cartwall/install.sh --remove` removes its table, and the buttons of every account, after a backup; no table of MachinCast is touched.

## What it contains

| Path | Role |
| --- | --- |
| `manifest.json` | Hooks into `Machin_webserver` and `Machin_interface`. |
| `migrations/` | The `cartwall__buttons` table: the buttons of each account, read by the intranet, set by the interface. |
| `src/machincast_cartwall/intranet.py` | Its section under the home page, the buttons of the account, and the `GET /api/v1/plugins/cartwall/buttons`, `POST /api/v1/plugins/cartwall/press` routes. |
| `src/machincast_cartwall/settings.py` | The buttons of each account, in the window of the plugin, « Plugins » menu of the interface. |
| `src/machincast_cartwall/buttons.py` | The actions, and the request that each sends to Machin player. |
| `static/` | The stylesheet and the script of the page. |
| `tests/` | Its scenarios, run by `bin/Machin dev-test`, after those of the core. |

## The API

- `GET /api/v1/plugins/cartwall/buttons`, for any account: `{"buttons": [{"id", "label", "colour", "action", "target", "blank", "usable", "reason"}]}`, the buttons of the account, and why each one cannot be used now.
- `POST /api/v1/plugins/cartwall/press`, `{"button": <identifier>, "request_id": "<identifier>"}`, for an « API actions » account: the request identifier is passed as is to Machin player. 200 `{"outcome": "done"}` if Machin player did it; 409 `{"outcome": "refused", "reason": …}` if it refused it; 504 `{"outcome": "unknown", "reason": …}` if it did not answer, inviting to check the antenna before pressing again; 404 for the button of another account; 400 without a readable button or identifier; 403 for a « consult » account.
