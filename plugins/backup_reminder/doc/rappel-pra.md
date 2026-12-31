# Rappel P.R.A.

Un plan de reprise d'activité (P.R.A.) dit comment remettre l'antenne en marche après une panne, un vol ou un incendie.
Pour réinstaller MachinCast sur un autre ordinateur, il faut trois choses, gardées ailleurs que sur le premier :

- un export de la **base de données** : les sonores, les banques, les événements ;
- un export des **paramètres**, le fichier `machincast.toml` ;
- vos **fichiers sonores**.

Le plugin « Rappel P.R.A. » vous rappelle de les refaire.
Il ne copie rien lui-même.

## Le bandeau

Un bandeau orange paraît au-dessus des onglets quand le dernier export de la base ou des paramètres a 30 jours ou plus, ou n'a jamais été fait.
Il dit lequel est à refaire, et par quelle entrée du menu **Maintenance** :

- **Exporter la base…** ;
- **Exporter le fichier de paramètres…**

Le bandeau disparaît dès que les exports sont refaits.
Un export lancé en ligne de commande, par `Machin backup-db`, compte aussi.

Copier ensuite ces fichiers, et vos sonores, sur un support que vous rangez hors du studio.
Le plugin ne peut pas savoir si cette copie est faite : il ne connaît que les exports.

**Me le rappeler plus tard** cache le bandeau pendant 30 jours, même si vous relancez l'interface.

## Régler les délais

Menu **Plugins → Rappel P.R.A.…** : la fenêtre dit la date du dernier export de la base et des paramètres.

- **Rappeler après** : l'âge d'un export au bout duquel il est à refaire.
- **« Me le rappeler plus tard » attend** : la durée du silence demandé par ce bouton.

Les deux vont de 30 à 90 jours.
