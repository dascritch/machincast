# Titrage public (public_title)

Modifier les indications d'artiste et de titre d'émission en fonction de la situation : le choix du masquage et le nom public ([#374](https://github.com/dascritch/machincast/issues/374)).

C'est un plugin virtuel : il n'a pas de code, la fonction reste dans le cœur et le plugin ne fait que l'offrir ou la masquer ([Écrire un plugin](../../doc/fr/developpement/plugins.md#un-plugin-virtuel--une-fonction-du-cœur)).

- Guide d'utilisation : [doc/titrage-public.md](doc/titrage-public.md).

## Activer

Le cocher dans l'onglet « Plugins » des « Paramètres du service… », puis relancer l'interface.
Il est désactivé par défaut : aucune donnée ne prouve que le titrage public sert, il faut le cocher.
Il n'a ni fenêtre de réglages, ni table, ni colonne : la base ne change pas.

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
