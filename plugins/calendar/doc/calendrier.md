# Le calendrier

Le planning des programmes des semaines à venir, pour l'afficher au studio, le distribuer à l'équipe ou le publier ([#662](https://github.com/dascritch/machincast/issues/662)).
Menu **Plugins**, **Calendrier**.

## Exporter le planning

1. **Présentation** : **Par semaine**, une colonne par jour, du lundi au dimanche, chaque semaine sur sa page en PDF ; ou **Par jour**, un tableau par jour, avec l'heure de début, l'heure de fin et l'émission.
2. **Noms** : **Noms publics**, ceux que l'antenne annonce, sinon le nom interne ; ou **Noms internes**, ceux de l'équipe.
3. **Inclure les sessions annulées, marquées « (annulée) »** : décochée par défaut, une session annulée n'apparaît pas.
4. **Indiquer les rediffusions** : cochée par défaut, une rediffusion (plugin « Rediffusions », [#664](https://github.com/dascritch/machincast/issues/664)) dit « (rediffusion du 02/12/2026) » après le nom de l'émission rediffusée ; décochée, elle apparaît comme une autre session.
5. **Couleurs des émissions, quand un plugin les donne** : avec le plugin « Couleurs des émissions » ([#628](https://github.com/dascritch/machincast/issues/628)), chaque session a la couleur de son genre, ou de sa priorité, son texte en noir ou en blanc, le plus lisible.
6. **Du** et **Au** : les quatre semaines à venir, depuis le lundi de cette semaine, sont proposées.
	Les dates vont du jour le plus ancien que garde la base, le lendemain de ce que la purge efface (`database.retention`), à autant de jours après aujourd'hui.
7. **Format** : **PDF, pour l'imprimer**, en A4, **HTML, pour une page web**, ou **CSV, pour un tableur**, une session par ligne, séparée par des points-virgules, sans présentation à choisir.
8. **Garder ces réglages pour les prochains exports**, cochée par défaut : à chaque export, les réglages sont gardés en base, pour tous les postes de la station, et la fenêtre les reprend à son ouverture ; la période garde sa durée, et repart du lundi de la semaine en cours.
	Décochée, la fenêtre propose de nouveau les réglages par défaut, cette case décochée.
9. **Exporter…**, puis choisir où écrire le fichier : la fenêtre dit combien de sessions y sont.

Le planning compte les émissions et les spéciaux, ni le fil musical, ni les secours.
Un créneau en alternance (plugin « Émissions en alternance ») y montre l'émission que la rotation fait jouer ce jour-là.

Le fichier écrit s'inscrit à la liste des fichiers de MachinCast ; un fichier du même nom qui n'est pas de MachinCast n'est pas remplacé, et la fenêtre le dit.

## Le CSV

Ses colonnes : **Jour** (`2026-12-01`), **Début**, **Fin**, **Émission**, **Priorité**, **Rediffusion du**, le jour de la session rediffusée, **Annulée**, et **Couleur**, `#rrggbb`.
