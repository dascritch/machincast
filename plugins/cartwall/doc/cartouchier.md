# Le cartouchier

Le cartouchier ajoute à l'accueil de Machin webserver, sous l'antenne en direct, les boutons du compte connecté, faits pour un écran tactile au studio : pas de page à part, ni d'entrée dans le bandeau.
Cet accueil s'ouvre avec les plugins « API » et « Espace web » : cochez-les aussi, dans l'onglet « Plugins » des « Paramètres du service… ».

## Ce que montre l'accueil

En haut, l'antenne en direct : l'heure, le texte public, l'événement en cours (début, fin, temps restant) et le suivant (début, fin), le sonore en cours (durée, temps restant) et le prochain (durée, temps avant son début).
Les décomptes s'affichent à la seconde, calculés au centième ; la page se relit toute seule.

En dessous, la section « Cartouchier » : les boutons du compte connecté, larges, chacun de sa couleur.
Un compte sans bouton garde l'accueil tel quel.
Un bouton grisé ne peut pas servir maintenant ; son infobulle dit pourquoi :

- il insère un sonore d'une banque marquée « ne pas répéter », et le sonore à l'antenne vient d'elle ;
- ce qu'il vise, une séquence, une banque ou un secours, est supprimé.

Un compte « consulter » voit l'antenne, et ses boutons grisés : seul un compte « actions API » appuie.

## Appuyer

Chaque bouton demande une action à Machin player, au nom du compte connecté, et la ligne sous les boutons dit la réponse : ✓ faite, ✗ refusée avec sa raison (par exemple « aucune séquence à l'antenne »), ou ⚠ issue inconnue quand Machin player n'a pas répondu.
Dans ce dernier cas, vérifiez l'antenne avant d'appuyer de nouveau : pendant une minute, le cartouchier renvoie la même demande, que Machin player reconnaît et ne rejoue pas ; il répond ✓ si elle était faite.
Passé cette minute, ou si Machin player a redémarré, le bouton joue de nouveau.
Le log de MachinCast consigne chaque action avec le compte qui l'a demandée ; l'onglet Incidents montre l'action, ou la raison de son refus.

Les actions possibles sont celles du menu « Diffusion » de l'interface, sauf démarrer et arrêter la diffusion :

| Action | Ce qu'elle fait |
| --- | --- |
| Sauter au sonore suivant | Le sonore en cours s'éteint, le prochain sonore démarre. |
| Sauter après la séquence | La séquence en cours s'arrête, la suite de la liste reprend. |
| Couper l'événement par le fil musical | L'émission en cours s'arrête, le fil musical reprend l'antenne. |
| Revenir au début du sonore, Recommencer l'événement, Recommencer la séquence | Rejoue depuis le début. |
| Avancer l'événement suivant | L'événement suivant commence aussitôt, jusqu'à sa fin prévue. |
| Couper l'antenne par un secours, par un feed | Le secours, ou le stream du feed, tient l'antenne jusqu'à la fin prévue de l'émission coupée. |
| Insérer une séquence, un sonore d'une banque après ce sonore | Passe après le sonore en cours, avec, si le bouton le règle, un blanc de 5 secondes avant, après, ou les deux. |

## Régler les boutons

Dans Machin interface, menu « Plugins », « Cartouchier… » : choisir le compte, puis, pour chaque bouton, son intitulé, sa couleur (`#rrggbb`), son action, ce qu'elle vise (une séquence, une banque, un secours ou un feed) et, pour une insertion, son blanc.
Tant que l'intitulé n'est pas écrit, il se remplit du nom de l'action et de sa cible, par exemple « Couper l'antenne par un secours « Attente » » ; un intitulé écrit, ou celui d'un bouton déjà enregistré, n'est jamais remplacé.
« ➕ Ajouter » le met au bout, « Remplacer » change le bouton choisi, « ↥ Monter » et « ↧ Descendre » le déplacent, « ➖ Retirer » l'enlève.
Chaque changement s'enregistre aussitôt ; l'accueil le montre à son prochain chargement.

Par exemple, l'émission « Infos » aura « Couper l'antenne » par le secours, et des insertions de la banque « Identifiant station court », de la séquence « Partenariats » et de la séquence « Chronique info » ; l'émission « Les gaufres électriques » aura des insertions des banques « Identifiant station court », « Identifiant station long » et « Musiques jazz ».
