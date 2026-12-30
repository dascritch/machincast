# Simulations (simulation)

Simuler l'antenne et la programmation sur une période temporelle : l'onglet « Simulation » ([#374](https://github.com/dascritch/machincast/issues/374)).

C'est un plugin virtuel : il n'a pas de code, la fonction reste dans le cœur et le plugin ne fait que l'offrir ou la masquer ([Écrire un plugin](../../doc/fr/developpement/plugins.md#un-plugin-virtuel--une-fonction-du-cœur)).

- Guide d'utilisation : [doc/simulation.md](doc/simulation.md).

## Activer

Le cocher dans l'onglet « Plugins » des « Paramètres du service… », puis relancer l'interface.
Il est désactivé par défaut : aucune donnée ne prouve que la simulation sert, il faut le cocher.
Il n'a ni fenêtre de réglages, ni table, ni colonne : la base ne change pas.

À la main, dans `machincast.toml` :

```toml
[plugins]
enabled = ["simulation"]
```

## Ce qu'il masque

Désactivé, l'interface n'a plus l'entrée « Ouvrir l'onglet Simulation » du menu « Affichage », et ne rouvre pas un onglet « Simulation » retenu d'un lancement à l'autre.
La simulation en ligne de commande (`Machin player --simulation`) ne change pas.

## Ses tests

Les scénarios sont dans `tests/` ; ils reprennent les fixtures de MachinCast, sur la même base de test.
