# Le station ID régulier

La station doit dire son nom régulièrement, environ tous les quarts d'heure ; mais les morceaux durent de 2 à 13 minutes, et un station ID placé dans la liste du fil musical passe tantôt après 12 minutes, tantôt après 22.
Le plugin « Station ID régulier » fait passer un station ID au bon moment, entre deux morceaux, à l'antenne comme dans les sonores à venir de l'onglet Antenne et dans l'onglet « Simulation ».

## Le régler

Menu **Plugins**, **Station ID régulier** :

- **Banque des station ID** : celle dont un sonore passe ;
- **Autres identifiants de la station** : les banques qui disent aussi le nom de la radio, par exemple un jingle saisonnier ; un de leurs passages compte comme un station ID ;
- **Minimum** et **Maximum entre deux station ID**, en minutes ;
- **Placement** : avant le morceau qui ferait dépasser le maximum, dès que le minimum est passé ; ou après le maximum, au premier changement de morceau : aucun morceau n'est alors avancé, mais l'écart dépasse le maximum ;
- **Enregistrer** garde ces réglages.

Un minimum au-dessus du maximum, ou sans banque choisie, est refusé, et rien n'est écrit.
La prochaine simulation prend aussitôt les réglages enregistrés ; relancer la diffusion pour que Machin player les prenne.

Un morceau plus long que le maximum passe juste après un station ID : rien ne le coupe.
Le premier station ID passe dès le premier morceau, si aucun n'est connu.

## Choisir les événements

Dans la fiche d'un événement, cocher **Station ID régulier**, sous **Secours d'un stream tombé**, puis enregistrer.
L'infobulle de la case rappelle la banque et l'écart réglés.
Seule la liste de l'événement coché reçoit des station ID ; ni la suite d'une séquence, ni un sonore inséré à la main, ni le stream d'un feed n'en reçoivent avant eux.
