# Formes d'onde arc-en-ciel (rainbow_waveforms)

Chaque colonne de la forme d'onde d'un sonore prend la couleur de ses fréquences : les graves en rouge, les médiums en vert, les aigus en bleu ([#807](https://github.com/dascritch/machincast/issues/807)).

- Guide d'utilisation : [doc/arc-en-ciel.md](doc/arc-en-ciel.md).
- Écrire un plugin : [doc/fr/developpement/plugins.md](../../doc/fr/developpement/plugins.md).

## Installer

Le cocher dans l'onglet « Plugins » des « Paramètres du service… », puis valider.
Il n'a ni table, ni colonne, ni réglage.
Relancer ensuite l'interface, qui le charge au démarrage.

À la main, dans `machincast.toml` :

```toml
[plugins]
enabled = ["rainbow_waveforms"]
```

`plugins/rainbow_waveforms/install.sh --remove` ne retire rien : désactivé, le plugin laisse la forme d'onde redevenir grise.

Il demande à GStreamer l'élément `spectrum`, du paquet `gstreamer1.0-plugins-good`, déjà demandé par MachinCast.

## Ce qu'il contient

| Chemin | Rôle |
| --- | --- |
| `manifest.json` | S'accroche à `Machin_interface`. |
| `src/machincast_rainbow_waveforms/__init__.py` | Par le point « interface.wave_tint » ([#807](https://github.com/dascritch/machincast/issues/807)), les bandes de fréquences à mesurer et la couleur de chaque colonne. |
| `src/machincast_rainbow_waveforms/colours.py` | Les trois bandes, de 0 à 100 Hz, de 100 Hz à 1 kHz et de 1 à 20 kHz, et la couleur d'une colonne d'après leurs niveaux. |
| `tests/` | Ses scénarios, lancés par `bin/Machin dev-test`, après ceux du cœur. |
