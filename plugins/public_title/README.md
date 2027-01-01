# Titrage public (public_title)

Modifier les indications d'artiste et de titre d'émission en fonction de la situation : le choix du masquage et le nom public ([#374](https://github.com/dascritch/machincast/issues/374)).

- Guide d'utilisation : [doc/titrage-public.md](doc/titrage-public.md).

## Activer

Le cocher dans l'onglet « Plugins » des « Paramètres du service… », puis relancer l'interface.
Il est désactivé par défaut : aucune donnée ne prouve que le titrage public sert, il faut le cocher.
Sa fenêtre règle le format de tous les sonores ([#170](https://github.com/dascritch/machincast/issues/170)), gardé dans la table `parameters`, portée `public_title`, nom `sounds` ; il n'a ni table, ni colonne.

À la main, dans `machincast.toml` :

```toml
[plugins]
enabled = ["public_title"]
```

## Ce qu'il masque

Désactivé, les fiches de sonore, de banque, de séquence et d'événement n'ont plus le choix « Artiste et titre » (le masquage), et celles de banque, de séquence et d'événement, plus le « Nom public ».
Les valeurs déjà saisies sont conservées, et la diffusion continue de les appliquer ([§ 4.8](../../doc/fr/spec/4-ordonnancement.md#48-métadonnées-publiques-et-masquage)) ; le texte public par défaut de la configuration ne change pas.

## Ses tests

Les scénarios sont dans `tests/` ; ils reprennent les fixtures de MachinCast, sur la même base de test.
