# L'imprévu vers un feed

Une émission imprévue arrive par un feed, un studio mobile, un relais : le plugin « Imprévu vers un feed » lui donne l'antenne aussitôt, sans fiche à remplir ([#473](https://github.com/dascritch/machincast/issues/473)).

## Couper vers un feed

1. Menu **Diffusion**, **Couper**, **vers un feed…** ; ou clic droit sur le sonore en cours, ou le prochain, de l'onglet Antenne, **Couper**, **vers un feed…**.
2. Dans la fenêtre :
	- le **Nom** de l'événement, « Imprévu » suivi du nom du feed, tant qu'il n'est pas écrit ;
	- son **Titre public**, ce que montrent la page publique et les métadonnées de l'antenne ;
	- le **Feed**, parmi ceux qu'un stream actif suit ;
	- **À l'antenne** : **Jusqu'à la prochaine émission**, qui la nomme avec son heure, une émission ou un spécial des sept prochains jours ; **Pendant** quelques heures ; ou **Jusqu'à la coupure du feed**.
3. **Couper vers le feed**.

L'imprévu prend l'antenne aussitôt, avant tout autre événement : la barre d'état dit « L'imprévu « Flash spécial » prend l'antenne, sur le feed « Studio mobile ». ».
Jusqu'à la coupure du feed, il n'a pas de fin : quand le stream s'arrête, l'antenne revient à ce qui est en dessous, l'émission en cours ou le fil musical.

L'imprévu est un événement, de priorité « imprévu » : il reste dans l'onglet Événements, et dans l'historique de l'antenne.

## Vérifier le feed avant de couper

La fenêtre écoute le feed choisi, sans le jouer : son **VU-mètre** montre le son qui arrive, et la **mémoire tampon** se remplit, jusqu'à 100 % de celle du feed, réglée dans sa fiche.
Un flux qui ne répond pas le dit, à la place de la mémoire tampon.
**Pré-écoute** ouvre le stream du feed dans la fenêtre de pré-écoute, sur le casque.

## Ce qui est refusé

- Un nom vide : « Donnez un nom à l'imprévu. »
- Un nom déjà pris par un autre événement : « Le nom « Matinale » est déjà pris. »
- Sans feed qu'un stream actif suit, la fenêtre le dit, et ne coupe rien.
