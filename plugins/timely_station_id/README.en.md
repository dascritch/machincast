# Regular station ID (timely_station_id)

A station ID about every quarter of an hour, whatever the duration of the tracks, in the chosen events, to meet the legal obligations of the station ([#460](https://github.com/dascritch/machincast/issues/460)), through the « player.before_choice » point of the core ([#640](https://github.com/dascritch/machincast/issues/640)).

- User guide: [doc/station-id.md](doc/station-id.en.md).
- Writing a plugin: [doc/fr/developpement/plugins.md](../../doc/en/developpement/plugins.md).

## Installing

Tick it in the « Plugins » tab of the « Broadcast service settings… », then validate, and set it in its window, « Plugins » menu, « Regular station ID »: the bank of the station IDs, the other identifiers of the station, the minimum and maximum gap and the placement, saved in `machincast.toml`.
It has neither table nor column: the choice of each event is in its `properties` column, under the `timely_station_id` key.
Then restart the broadcast and the interface, which load it at startup; settings changed in the window apply at once to the next simulation, and to Machin player at its next startup.

Its section, as the window writes it, or by hand:

```toml
[plugins]
enabled = ["timely_station_id"]

[plugins.timely_station_id]
# Le nom interne de la banque des station ID à jouer ; obligatoire.
bank = "Station ID"
# Les autres identifiants de la station, des banques (un jingle saisonnier qui dit le nom de la radio) : un de leurs
# passages compte comme un station ID ; facultatif.
watched = ["Jingles saisonniers"]
# L'écart voulu entre deux station ID, en minutes ; 12 et 18 par défaut.
minimum = 12
maximum = 18
# « before » : le station ID passe avant le morceau qui ferait dépasser le maximum, au plus tôt après le minimum ;
# « after » : il passe au premier choix après le maximum, sans avancer aucun morceau. « before » par défaut.
placement = "before"
```

The comments are those that the window writes, in French: `bank`, the internal name of the bank of the station IDs to play, required; `watched`, the other identifiers of the station, banks whose plays count as a station ID, optional; `minimum` and `maximum`, the wanted gap between two station IDs, in minutes, 12 and 18 by default; `placement`, `before` or `after`, `before` by default.
Refused settings are recorded in the journal of the broadcast (`Machin logs`), and no station ID is inserted; a bank not found is too, once.
`plugins/timely_station_id/install.sh --remove` removes nothing: once disabled, the plugin lets the events play their list as it is.

## What it contains

| Path | Role |
| --- | --- |
| `manifest.json` | Hooks into `Machin_player`, for the air, the coming sounds and the simulation, and into `Machin_interface`, for the card of an event and its window. |
| `src/machincast_timely_station_id/rule.py` | Its settings, and the rule that plays a station ID before a track. |
| `src/machincast_timely_station_id/station.py` | Its answer to the « player.before_choice » point. |
| `src/machincast_timely_station_id/settings.py` | The window of the plugin, « Plugins » menu: its settings, written into `machincast.toml`. |
| `src/machincast_timely_station_id/section.py` | The « Regular station ID » box of the card of an event, through the « interface.event_card » point. |
| `src/machincast_timely_station_id/queries.py` | The reading and writing of `properties`, under the key of the plugin only, and the banks by their name. |
| `src/machincast_timely_station_id/texts.py` | Its texts, and their translation. |
| `tests/` | Its scenarios, run by `bin/Machin dev-test`, after those of the core. |
