# Les formes d'onde arc-en-ciel

Le plugin « Formes d'onde arc-en-ciel » colore la forme d'onde d'un sonore d'après les fréquences qu'il contient : un morceau sourd, un passage criard ou un changement de timbre se voient sans l'écouter ([#807](https://github.com/dascritch/machincast/issues/807)).

## Ce qu'on voit

Chaque trait vertical de la forme d'onde prend la couleur de son contenu :

| Couleur | Fréquences |
| --- | --- |
| Rouge | Les graves, jusqu'à 250 Hz : basses, grosse caisse. |
| Vert | Les médiums, de 250 Hz à 4 kHz : voix, guitares, la plupart des instruments. |
| Bleu | Les aigus, de 4 à 20 kHz : cymbales, sifflantes, souffle. |

Les couleurs se mêlent : des graves et des médiums à parts égales donnent du jaune, des médiums et des aigus du cyan, des graves et des aigus du magenta.
Un trait où les trois se valent, ou un silence, reste gris, comme la forme d'onde sans le plugin.

La hauteur et la clarté ne changent pas : les crêtes restent pâles, et le niveau moyen, par-dessus, plus foncé.
La forme d'onde se lit comme avant ; seule sa couleur en dit plus.

## Où la voir

Partout où l'interface montre la forme d'onde d'un fichier : la pré-écoute, la fiche d'un sonore, et l'onglet Antenne.
Le VU-mètre et la forme d'onde en direct de la pré-écoute ne changent pas.

## L'activer

Cocher « Formes d'onde arc-en-ciel » dans l'onglet « Plugins » des « Paramètres du service… », valider, puis relancer l'interface.
Il n'a pas de réglage.
Désactivé, la forme d'onde redevient grise.

## À savoir

- La forme d'onde se calcule en tâche de fond, au fil du décodage du fichier : les couleurs apparaissent avec elle.
	Le calcul des fréquences demande un peu plus de travail au poste, sur les fichiers longs.
- Les couleurs viennent des niveaux de chaque bande, sur tout le trait : un son très grave dans un mix chargé en médiums peut paraître vert.
- Le plugin ne lit que les fichiers : aucun sonore n'est modifié.
