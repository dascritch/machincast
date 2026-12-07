# Les rediffusions

Une émission du lundi matin repasse le mardi soir ; un spécial du samedi est rediffusé le dimanche.
Le plugin « Rediffusions » rejoue la session précédente d'une émission ou d'un spécial, quelques jours plus tard, sans recopier sa liste ni ses réglages ([#664](https://github.com/dascritch/machincast/issues/664)).
À l'antenne, dans le calendrier de l'interface et de l'intranet, et dans l'affichage public, la rediffusion joue et se montre sous le nom de l'émission.

## Ajouter une rediffusion

1. Ouvrir la fiche de l'émission ou du spécial à rediffuser.
	La section **Rediffusions** ne se montre que pour une émission ou un spécial qui a une **Fin** : un fil musical, un secours, ou un événement sans fin, n'en a pas ([#721](https://github.com/dascritch/machincast/issues/721)).
2. Dans la section **Rediffusions**, **Ajouter une rediffusion**.
3. Régler la ligne :
	- le jour, de **Le même jour** à **J+15**, nommé d'après celui de l'émission : **J+1 (mardi)** pour une émission du lundi ;
	- l'heure du début ; la rediffusion dure autant qu'une session de l'émission ;
	- ce qu'elle rejoue : **Ses mêmes sonores**, ceux qui sont passés à la session, dans le même ordre, ou **Sa liste, tirée de nouveau** ;
	- quand : **Après chaque session**, ou **Une seule fois, après la session du …**, l'une des huit prochaines sessions.
4. Enregistrer la fiche de l'émission : chaque ligne devient un événement, « Matinale ® J+1 », toujours marqué « ® » ([#701](https://github.com/dascritch/machincast/issues/701)), de la priorité de l'émission.

Une émission a autant de rediffusions que de lignes.
Retirer une ligne, puis enregistrer, supprime sa rediffusion ; changer les dates ou les jours de l'émission déplace ses rediffusions à l'enregistrement.
Une émission qui a des rediffusions garde la section, même sans fin, pour pouvoir les retirer ; son enregistrement sans fin est refusé : « Donnez une fin à l'événement, pour rediffuser ses sessions. »

L'enregistrement est refusé si une rediffusion chevauche, sur les douze semaines à venir, un événement de même priorité ou plus haute, l'émission elle-même ou une autre rediffusion comprises : « La rediffusion du 08/12/2026 à 21:00 chevauche « Journal », de même priorité ou plus haute. »
Elle peut recouvrir le fil musical.

## Ce que joue une rediffusion

- **Ses mêmes sonores** : les fichiers qui sont passés à la session rediffusée, dans le même ordre, ses jingles et ses station ID compris ; un direct, un stream, ne se rejoue pas.
	Un sonore qui n'est plus jouable est sauté.
	Tout passé, ou rien à rejouer, pour une émission faite en direct hors MachinCast, la rediffusion rend l'antenne à ce qui est en dessous, le plus souvent le fil musical.
- **Sa liste, tirée de nouveau** : la liste de l'émission, depuis son début ; une banque aléatoire peut faire jouer d'autres sonores.

Dans les deux cas, la rediffusion prend les réglages de l'émission : son nom public, artiste et titre, sa fin de liste et ses secours.

Une rediffusion ne joue pas après une session annulée, ni, pour une émission qui ne joue qu'une semaine sur deux, après une semaine où elle ne joue pas : son créneau revient à ce qui est en dessous.

## Les créneaux en alternance

La rediffusion d'un créneau en alternance (plugin « Émissions en alternance ») rejoue l'émission que la rotation y a fait jouer : le jeudi qui suit le mercredi de « Sonia », c'est « Sonia » qui repasse, sous son nom, avec ses sonores.

## La fiche d'une rediffusion

La fiche d'une rediffusion ne montre que son nom interne et sa grille : son nom public, sa priorité, artiste et titre, sa fin de liste, ses secours, sa liste et les sections des autres plugins sont ceux de la session rejouée.
Elle dit ce qu'elle rediffuse, « Rediffusion de « Matinale », J+1 (mardi) : ses mêmes sonores. » ; un clic sur le nom de l'émission ouvre sa fiche, où se règlent ses rediffusions.

Dans l'onglet Événements, sa récurrence est « Rediffusion de « Matinale », J+1 », et sa liste vide n'est pas une anomalie.

## Le calendrier publié

Le calendrier que publie le plugin « Push » ([#303](https://github.com/dascritch/machincast/issues/303)) montre une rediffusion sous le nom public de l'émission rediffusée, celle qu'un créneau en alternance a fait jouer.
Cochée dans la publication, **Signaler les rediffusions** y ajoute « (rediffusion du 02/12/2026) » ; décochée, par défaut, rien ne la distingue d'une autre session.
