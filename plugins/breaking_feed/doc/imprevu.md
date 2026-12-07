# L'imprévu vers un feed

Une émission imprévue arrive par un feed, un studio mobile, un relais : le plugin « Imprévu vers un feed » lui donne l'antenne aussitôt, sans fiche à remplir ([#473](https://github.com/dascritch/machincast/issues/473)).

## Couper vers un feed

1. Menu **Diffusion**, **Couper**, **vers un feed…** ; ou clic droit sur le sonore en cours, ou le prochain, de l'onglet Antenne, **Couper**, **vers un feed…**.
2. Dans la fenêtre :
	- le **Titre public** de l'émission, ce que montrent la page publique et les métadonnées de l'antenne ;
	- le **Feed**, parmi tous ceux en base ;
	- **À l'antenne** : **Jusqu'à la prochaine émission**, qui la nomme avec son heure, une émission ou un spécial des sept prochains jours ; **Pendant** quelques heures ; ou **Jusqu'à la coupure du feed**.
3. **Couper vers le feed**.

L'imprévu prend l'antenne aussitôt, avant tout autre événement : la barre d'état dit « L'imprévu « Édition spéciale » prend l'antenne, sur le feed « Studio mobile ». ».
Son nom interne n'est pas demandé : « Breaking feed » suivi de la date et de l'heure ISO de son début, « Breaking feed 2026-12-02T11:00:00 » ([#725](https://github.com/dascritch/machincast/issues/725)).
Un feed qu'aucun stream actif ne suit en reçoit un, titré de son nom, comme quand on ajoute un feed à une liste.
Jusqu'à la coupure du feed, il n'a pas de fin : quand le stream s'arrête, l'antenne revient à ce qui est en dessous, l'émission en cours ou le fil musical.

L'imprévu est un événement, de priorité « imprévu ».
Terminé, il devient effaçable : quand il quitte l'antenne pour un autre événement, fin atteinte, prochaine émission, coupure du feed ou coupure à la main, Machin player le marque supprimé ([#729](https://github.com/dascritch/machincast/issues/729)).
Il passe alors de l'onglet Événements à « Éléments supprimés », où sa fiche le restaure, jusqu'à ce que Machin purge l'efface, après le délai de conservation.
Un arrêt de la diffusion ne le marque pas : à la reprise, il reprend l'antenne s'il n'est pas fini.
Un imprévu créé par une fiche, dans l'onglet Événements, n'est jamais marqué.

## Vérifier le feed avant de couper

La fenêtre écoute le feed choisi, sans le jouer : son **VU-mètre** montre le son qui arrive, et la **mémoire tampon** se remplit, jusqu'à 100 % de celle du feed, réglée dans sa fiche.
Un flux qui ne répond pas le dit, à la place de la mémoire tampon.
Un feed d'entrée audio s'écoute par l'entrée elle-même, sans mémoire tampon.
**Pré-écoute** ouvre le stream du feed dans la fenêtre de pré-écoute, sur le casque.

## Sans feed

Sans feed en base, la fenêtre dit « Aucun feed en base. », et ne coupe rien : créer d'abord le feed, dans l'onglet Feeds.
