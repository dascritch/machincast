# Les émissions en alternance

Certaines émissions se partagent le même créneau horaire selon la semaine du mois : par exemple, le mercredi de 20 h à 21 h, « Sonia » le premier mercredi, « Les ahuris » le deuxième et le quatrième, « Zôtre » le troisième ([#609](https://github.com/dascritch/machincast/issues/609)).
D'autres alternent simplement une semaine sur deux, par quinzaine, une semaine sur trois ou une semaine sur quatre.
Le plugin « Émissions en alternance » fait jouer chaque semaine la bonne émission, et la montre sous son nom, partout : à l'antenne, dans le calendrier de l'interface et de l'intranet, et dans l'affichage public.

## Préparer les émissions

Chaque émission a sa fiche d'événement, une émission ou un spécial, avec sa liste de lecture, son nom public, sa fin de liste et ses secours, comme toute émission.
Leurs dates ne comptent plus dès qu'elles sont choisies pour une alternance : elles ne jouent alors que sur le créneau de l'événement méta.
Supprimer l'événement méta leur rend leurs propres dates, à partir de sa suppression, à l'antenne comme dans le calendrier ([#705](https://github.com/dascritch/machincast/issues/705)).

## L'événement méta

1. Créer l'événement du créneau, par exemple « Mercredi soir », une émission le mercredi de 20 h à 21 h, et l'enregistrer.
2. Dans sa fiche, choisir **Créneau en alternance** dans la liste du rythme, sous les jours de la récurrence : la liste de lecture disparaît, remplacée par la section du plugin ([#661](https://github.com/dascritch/machincast/issues/661)).
	Le rythme ne se choisit qu'une fois un jour de la semaine coché : les émissions alternent les jours de la récurrence ; sans jour, il revient à **Hebdomadaire**, et une alternance ne s'enregistre pas.
	La liste de lecture vide du créneau n'est pas une anomalie : ni la fiche ni l'onglet Événements ne la signalent.
3. Cocher, dans **Émissions qui se partagent le créneau**, celles qui alternent.
	Les créneaux en alternance n'y sont pas proposés : ils font déjà jouer d'autres émissions.
	Une émission qui n'existe pas encore se crée de là, par **Créer une émission sur ce créneau partagé**, à côté : son nom demandé, elle s'ajoute à la liste, « Clara (à créer) », cochée.
	Elle prend le premier choix vide de la **Rotation**.
	Elle n'est créée qu'à l'enregistrement de l'événement méta, sur son créneau, sans jour de récurrence : il reste à remplir sa liste de lecture dans sa propre fiche.
	Son nom est aussi son nom public ; elle reprend de la fiche de l'événement méta, telle qu'elle est enregistrée, **Artiste et titre**, la **Fin de liste** et son secours, et le **Secours de stream tombé**.
	Un nom déjà pris par un autre événement est refusé.
4. Choisir le **Rythme** :
	- **Par mois, selon la semaine du mois** : la **Rotation** a cinq lignes, « 1er mercredi du mois », « 2e mercredi du mois », jusqu'au « 5e mercredi du mois », qui ne revient que certains mois ;
	- **Par quinzaine, une semaine sur deux** : la **Rotation** a deux lignes, « 1re semaine de la quinzaine » et « 2e semaine de la quinzaine », chacune avec son prochain passage, « dont le 16/12/2026 » ; la quinzaine part de la semaine de la première occurrence de l'événement, et continue d'un mois à l'autre, sans recommencer au 1er ;
	- **Une semaine sur trois** et **Une semaine sur quatre** : de même, la **Rotation** a trois ou quatre lignes, « 1re semaine sur 3, dont le 23/12/2026 »…
5. Choisir, dans la **Rotation**, l'émission de chaque ligne. « — l'événement lui-même » laisse l'événement méta jouer sa propre liste ce jour-là.
6. Changer, au besoin, un des **Passages à venir** : chacun suit la rotation, « Selon la rotation : Sonia », ou une émission choisie pour ce jour-là seulement, par exemple pour un échange entre deux équipes.
7. Enregistrer.

Un événement qui revient plusieurs jours par semaine parle de « 1re semaine du mois » plutôt que de « 1er mercredi ».
Revenir à **Hebdomadaire**, puis enregistrer, retire l'alternance : l'événement retrouve sa liste, et les émissions leurs propres dates.

Un passage choisi à la main pour un jour qui n'est plus une session du créneau, ou pour une émission qui n'est plus dans l'alternance, ne joue plus.
**Vérifier la grille…**, du menu **Maintenance**, les signale, et les retire après confirmation ([#703](https://github.com/dascritch/machincast/issues/703)).

## La fiche d'une émission de l'alternance

Dans la fiche d'une émission qu'une alternance fait jouer, l'encadré « Grille : première occurrence, et jours où elle revient » laisse la place à l'encadré **Créneau partagé**, puisque ses propres dates ne comptent plus.
Il dit le créneau : « Cette émission partage le créneau « Mercredi soir », le mercredi de 20h à 21h. » ; un clic sur son nom ouvre la fiche du créneau.
Dessous, un tableau donne les émissions du créneau, par prochain passage, celle de la fiche en gras : la **Rotation** qui les fait jouer (« 1er et 5e mercredi du mois », « Choisie à la main », « Hors de la rotation »), leur **Prochain passage**, et leur nom.
Un double clic sur la ligne d'une autre émission ouvre sa fiche.
Retirée de l'alternance, elle retrouve l'encadré de sa grille.

Dans l'onglet **Événements**, la colonne **Récurrence** d'une émission de l'alternance dit son créneau et sa règle : « « Mercredi soir » : 2e et 4e mercredi du mois ».

## Une émission qui ne revient pas chaque semaine

Une émission seule sur son créneau, mais qui ne revient qu'une semaine sur deux, sur trois, sur quatre, ou une fois par mois, n'a pas besoin d'événement méta ([#661](https://github.com/dascritch/machincast/issues/661)).

1. Dans sa fiche, cocher ses jours de la récurrence, puis choisir le rythme : **Quinzomadaire**, **Toutes les 3 semaines**, **Toutes les 4 semaines** ou **Mensuel**.
2. Choisir, dans la seconde liste, la semaine où elle joue :
	- en quinzomadaire, **Semaine paire** ou **Semaine impaire**, d'après le numéro de la semaine dans l'année ;
	- toutes les 3 ou 4 semaines, **Semaine 1** à **Semaine 3** ou **4**, comptées de même ;
	- en mensuel, le jour du mois, « 1er jeudi du mois » à « 5e jeudi du mois ».
	La semaine proposée est celle du début de l'événement, ou, sans début, celle d'aujourd'hui.
3. Enregistrer.

Les autres semaines, l'émission ne joue pas : son créneau revient au fil musical, ou à ce qui est programmé en dessous.
Deux émissions peuvent ainsi se partager un créneau sans événement méta, même de durées différentes : l'une en **Semaine paire**, l'autre en **Semaine impaire** ; elles ne se chevauchent pas ([#712](https://github.com/dascritch/machincast/issues/712)).
Une émission de chaque semaine sur le même créneau, elle, chevauche celle qui s'espace, et sa fiche le refuse.
Certaines années, comme 2026, ont 53 semaines : la semaine 53 et la semaine 1 qui la suit sont alors toutes deux impaires, et l'émission joue, ou ne joue pas, deux semaines de suite.

Sous les listes, le tableau des **Semaines à venir** montre les 12 prochaines semaines : « Joue », « Ne joue pas », « Annulée », ou « Pas de session » hors des dates de l'événement.
Un clic droit sur une semaine propose :
- **Annuler cette session**, sur une semaine où elle joue : cette fois-là seulement, l'émission ne joue pas ;
- **Rétablir cette session**, sur une session annulée ;
- **Programmer une session**, sur une semaine où elle ne joue pas : une copie ponctuelle de l'événement, à son horaire ce jour-là, « Matinale (session programmée le 23/12) », que l'on modifie ensuite dans sa propre fiche.

Le changement vaut aussitôt, sans enregistrer la fiche, et la barre d'état l'annonce.
Dans l'onglet **Événements**, la colonne **Récurrence** dit le rythme : « mardi, 1er mardi du mois ».

Dans la semaine type exportée par le plugin calendrier ([#856](https://github.com/dascritch/machincast/issues/856)), une émission qui ne passe qu'une fois toutes les 4 semaines, seule sur son créneau, n'en occupe que la moitié, pour montrer l'alternance : un événement d'un rythme « Une semaine sur quatre », ou une émission à un seul rang d'une rotation sur 4 semaines.

## Rediffuser un créneau en alternance

Avec le plugin « Rediffusions » ([#664](https://github.com/dascritch/machincast/issues/664)), les rediffusions se règlent dans la fiche de l'événement méta : chacune rejoue l'émission que la rotation y a fait jouer, sous son nom, le jeudi « Sonia » après le mercredi de « Sonia », « Les ahuris » après celui des « Ahuris ».
Un créneau espacé, une semaine sur deux, n'est rediffusé qu'après les semaines où il joue ; guide : [plugins/rerun/doc/rediffusion.md](../../rerun/doc/rediffusion.md).
