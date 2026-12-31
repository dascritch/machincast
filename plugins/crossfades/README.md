# Ajustements du mixage (crossfades)

Voir, entendre et régler comment un sonore en suit un autre à l'antenne : l'onglet « Enchaînements » ([#1006](https://github.com/dascritch/machincast/issues/1006)).

C'est un plugin virtuel : il n'a pas de code, la fonction reste dans le cœur et le plugin ne fait que l'offrir ou la masquer ([Écrire un plugin](../../doc/fr/developpement/plugins.md#un-plugin-virtuel--une-fonction-du-cœur)).

- Guide d'utilisation : [doc/enchainements.md](doc/enchainements.md).

## Activer

Le cocher dans l'onglet « Plugins » des « Paramètres du service… », puis relancer l'interface.
Il est désactivé par défaut.
Sa fenêtre, au menu « Plugins », n'a pas de réglage : un bouton y ouvre l'onglet, et la ferme.
Il n'a ni table, ni colonne : la base ne change pas.

À la main, dans `machincast.toml` :

```toml
[plugins]
enabled = ["crossfades"]
```

## Ce qu'il masque

Désactivé, l'interface n'a pas l'entrée « Ouvrir l'onglet Enchaînements » du menu « Affichage », et ne rouvre pas un onglet « Enchaînements » retenu d'un lancement à l'autre.
La diffusion ne change pas : les fondus des sonores, de leurs banques et des paramètres du service s'appliquent avec ou sans lui.

## Ses tests

Les scénarios du plugin sont dans `tests/` ; ils reprennent les fixtures de MachinCast, sur la même base de test.
Ceux de l'onglet, `tests/features/transitions.feature`, se passent de base et de son.
