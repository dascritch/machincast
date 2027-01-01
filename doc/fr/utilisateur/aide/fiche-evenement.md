# Aide sur la fiche d'un événement

![La fiche d'un événement, ses éléments numérotés comme ci-dessous](../../captures/aide/fiche-evenement.png)

Un événement place une liste de lecture dans la grille : un spécial, une émission, un fil musical, ou un secours.
Les numéros renvoient à l'image ; **Aide → Aide contextuelle**, ou <kbd>F1</kbd>, donne chacune de ces aides en infobulle, sur l'élément lui-même.

1. **Nom interne**<!-- internal_name --> : obligatoire, et propre à l'événement.
2. **Nom public**<!-- public_name --> : facultatif ; affiché sur la page publique à la place de l'artiste et du titre masqués. Avec `{artiste}` ou `{titre}`, c'est un format, qui met en forme ceux qui sont affichés ; l'icône d'aide, à droite du champ, donne des exemples à reprendre. Sous le champ **Artiste et titre**, l'**aperçu** montre ce que liraient les auditeurs d'un sonore fictif.
3. **Priorité**<!-- priority --> : imprévu, spécial, émission, fil musical ou secours ; la plus haute prend l'antenne.
4. **Artiste et titre**<!-- hiding --> : masqués par le nom public de l'événement, affichés, ou laissés au choix des éléments.
5. **Fin de la liste**<!-- end_of_list --> : ce que fait une émission ou un spécial qui a une fin quand sa liste se termine avant elle : rejouer la liste, passer au fil musical, passer à un secours, ou prêter son nom au fil musical.
6. **Secours**<!-- end_fallback --> : le secours qui prend la suite, quand la fin de la liste passe à un secours.
7. **Secours d'un stream tombé**<!-- stream_fallback --> : le secours qui joue quand un stream de la liste tombe ; **Celui de chaque stream** garde le secours de chaque stream.
8. **Début**<!-- has_start --> : à cocher, le moment où l'événement commence ; de même pour **Fin**.
9. **Jours**<!-- monday --> : les jours de la semaine où l'événement revient, du premier jour de la semaine au dernier, lundi ou dimanche selon le réglage de la station. Cocher un jour place la première occurrence au premier jour coché de sa semaine, s'il n'est pas passé, sinon au suivant.
10. **Éléments**<!-- items --> : les sonores, banques, séquences et feeds joués, dans l'ordre ; glisser-déposer, couper, copier et coller les réordonnent.
11. **➕ Ajouter des sonores…**<!-- add_sounds --> : ajoute des sonores ; les boutons voisins ajoutent des banques, des séquences et des feeds ; un bouton qui n'aurait rien à proposer est caché.
12. **➖ Retirer l'élément**<!-- remove_item --> : retire les éléments choisis.
13. **↥ Monter**<!-- raise_ --> : monte les éléments choisis d'un rang ; **↧ Descendre** les descend.
14. **❌ Supprimer…**<!-- delete --> : supprime l'élément, après confirmation ; il reste restaurable jusqu'à son effacement de la base.
15. **Dupliquer**<!-- duplicate --> : ouvre la copie de l'élément dans une nouvelle fiche, à enregistrer.
16. **Annuler les modifications**<!-- cancel --> : revient à ce qui est en base ; <kbd>Ctrl</kbd>+<kbd>Échap</kbd> annule et ferme l'onglet.
17. **Enregistrer**<!-- save --> : enregistre la fiche en base, <kbd>Ctrl</kbd>+<kbd>S</kbd> ; <kbd>Ctrl</kbd>+<kbd>Entrée</kbd> enregistre et ferme l'onglet. Il est actif tant que la fiche a des modifications à enregistrer.

Pour aller plus loin : [Fiche d'un événement](../grille.md#fiche-dun-événement) et [Quel événement est à l'antenne](../antenne.md#quel-événement-est-à-lantenne).
