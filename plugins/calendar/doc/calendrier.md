# Le calendrier

Le planning des programmes des semaines à venir, pour l'afficher au studio, le distribuer à l'équipe ou le publier ([#662](https://github.com/dascritch/machincast/issues/662)).
Menu **Plugins**, **Calendrier**.

## Exporter le planning

1. **Présentation** : **Par semaine**, la grille horaire de l'agenda de l'intranet ([#715](https://github.com/dascritch/machincast/issues/715)), une colonne par jour, du premier jour de la semaine au dernier, les heures à gauche, chaque émission à ses heures et à sa couleur, chaque semaine sur sa page en PDF ; **Par jour**, un tableau par jour, avec l'heure de début, l'heure de fin et l'émission ; ou **Semaine type**, la vue du même nom du calendrier de l'interface ([#757](https://github.com/dascritch/machincast/issues/757), [#817](https://github.com/dascritch/machincast/issues/817)) : toute la grille sur une seule semaine, sans dates, chaque émission et chaque spécial récurrents à leurs jours, avec leur récurrence quand ce n'est pas chaque semaine, « semaine paire » par exemple.
	La semaine type s'exporte en HTML et en PDF, pas en CSV ; elle n'a pas de dates à choisir, **Du** et **Au** sont alors grisés, et elle ne montre ni les sessions datées, comme un spécial, ni les sessions annulées.
	Un bloc seul sur son créneau n'en prend que la part que lui donne un plugin, comme le plugin d'alternance pour une émission qui ne passe qu'une fois toutes les 4 semaines, la moitié ([#856](https://github.com/dascritch/machincast/issues/856)) ; en PDF, la police des blocs est plus petite.
	Par semaine comme en semaine type, un jour commence à l'heure réglée par la station, minuit ou 2 h, 4 h ou 6 h : à 4 h, une émission du lundi à 2 h est dans la colonne du dimanche ([#817](https://github.com/dascritch/machincast/issues/817)).
	Par jour et en CSV, elle est de même dans le jour du dimanche, et sa colonne « Jour » dit le dimanche, ses heures restant celles de l'horloge.
	Par semaine, chaque bloc ne dit que le nom de l'émission ; **Heures et priorité dans les blocs, par semaine**, décochée par défaut, y ajoute ses heures et sa priorité ([#717](https://github.com/dascritch/machincast/issues/717)).
	Par semaine, le fichier HTML est autonome : il s'ouvre dans un navigateur, ou se pose sur un site, sans rien d'autre ; une session annulée y est hachurée.
2. **Noms** : **Noms publics**, ceux que l'antenne annonce, sinon le nom interne ; ou **Noms internes**, ceux de l'équipe.
3. **Inclure les sessions annulées, marquées « (annulée) »** : décochée par défaut, une session annulée n'apparaît pas.
4. **Indiquer les rediffusions** : cochée par défaut, une rediffusion (plugin « Rediffusions », [#664](https://github.com/dascritch/machincast/issues/664)) dit « (rediffusion du 02/12/2026) » après le nom de l'émission rediffusée ; décochée, elle apparaît comme une autre session.
5. **Couleurs des émissions, quand un plugin les donne** : avec le plugin « Couleurs des émissions » ([#628](https://github.com/dascritch/machincast/issues/628)), chaque session a la couleur de son genre, ou de sa priorité, son texte en noir ou en blanc, le plus lisible.
6. **Métadonnées à montrer** : avec le plugin « Métadonnées » ([#649](https://github.com/dascritch/machincast/issues/649)), une case par champ ; en HTML et en PDF, la valeur de chaque champ coché s'écrit sous le nom, un lien cliquable, une adresse e-mail, une image ou un texte ; en CSV, une colonne par champ coché.
7. **Du** et **Au** : les quatre semaines à venir, depuis le premier jour de cette semaine, lundi ou dimanche selon le réglage de la station ([#762](https://github.com/dascritch/machincast/issues/762)), sont proposées.
	Les dates vont du jour le plus ancien que garde la base, le lendemain de ce que la purge efface (`database.retention`), à autant de jours après aujourd'hui.
8. **Format** : **PDF, pour l'imprimer**, en A4, **HTML, pour une page web**, ou **CSV, pour un tableur**, une session par ligne, séparée par des points-virgules, sans présentation à choisir.
9. **Garder ces réglages pour les prochains exports**, cochée par défaut : à chaque export, les réglages sont gardés en base, pour tous les postes de la station, et la fenêtre les reprend à son ouverture ; la période garde sa durée, et repart du premier jour de la semaine en cours.
	Décochée, la fenêtre propose de nouveau les réglages par défaut, cette case décochée.
10. **Exporter…**, puis choisir où écrire le fichier : la fenêtre dit combien de sessions y sont.

Le planning compte les émissions et les spéciaux, ni le fil musical, ni les secours.
Un créneau en alternance (plugin « Émissions en alternance ») y montre l'émission que la rotation fait jouer ce jour-là.

Le fichier écrit s'inscrit à la liste des fichiers de MachinCast ; un fichier du même nom qui n'est pas de MachinCast n'est pas remplacé, et la fenêtre le dit.

## Le CSV

Ses colonnes : **Jour** (`2026-12-01`), **Début**, **Fin**, **Émission**, **Priorité**, **Rediffusion du**, le jour de la session rediffusée, **Annulée**, **Couleur**, `#rrggbb`, puis une colonne par métadonnée cochée, sous le nom interne de son champ.
