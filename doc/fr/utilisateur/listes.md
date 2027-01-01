# Listes et actions

[Guide de l'antenne](README.md) › Listes et actions

- [Listes](#listes)
- [Filtrer un tableau](#filtrer-un-tableau)
- [Colonnes des tableaux](#colonnes-des-tableaux)
- [Enregistrer, annuler, fermer](#enregistrer-annuler-fermer)
- [Agir sur plusieurs sonores ou banques](#agir-sur-plusieurs-sonores-ou-banques)
- [Dupliquer un élément](#dupliquer-un-élément)
- [Supprimer un élément](#supprimer-un-élément)

## Listes

Les onglets **Événements**, **Séquences**, **Banques**, **Sonores** et **Feeds** donnent chacun la liste de tous les éléments de ce type.

![La liste des événements : le spécial, les émissions, les fils musicaux et l'événement de secours, du plus prioritaire au moins prioritaire](../captures/liste-evenements.png)

| Onglet | Colonnes | Ordre |
| --- | --- | --- |
| Événements | ⚠️, nom, nom public, priorité, début, fin (l'heure seule pour un événement récurrent), récurrence, prochaine diffusion, anomalie (`événement vide`, `secours non local` : un secours qui fait appel à un stream) | du plus prioritaire au moins prioritaire, puis par nom |
| Séquences | ⚠️, nom, nom public, anomalie (`séquence vide`) | par nom |
| Banques | ⚠️, nom, nom public, mode, « ne pas répéter », premier répertoire | par nom |
| Sonores | ⚠️, artiste, titre, type, état, durée, emplacement | par artiste, puis par titre |
| Feeds | nom, adresse, nombre de streams qui le suivent | par nom |

- **Filtre** : le champ « Filtrer… » garde les lignes dont une colonne contient le texte tapé, sans tenir compte des majuscules ni des accents : `cafe` trouve « Café à minuit », `stream` tous les streams. Le compte dit combien de lignes restent, « 2 sonores sur 340 ». Le clic droit sur une cellule et l'entonnoir du champ font davantage : [Filtrer un tableau](#filtrer-un-tableau).
- **Grandes listes** : une liste ne montre d'abord que ses 1 000 premières lignes ; la suite se charge en descendant. Le filtre, le tri et le compte portent sur toute la liste, pas seulement sur les lignes déjà chargées, et **Exporter ce tableau…** l'exporte en entier. Ce nombre se règle dans les [préférences](prise-en-main.md#préférences-de-linterface), page **Interface**. Avec un filtre, la liste ne charge que 500 lignes à la fois, quel que soit ce nombre, et la suite se charge de même en descendant. Une liste se lit sans bloquer l'interface : on peut continuer à taper ou changer d'onglet. Quand la lecture dure, les lignes d'avant restent affichées, et le compte dit « Recherche en cours… ».
- **Anomalies** : dans les listes des événements, des séquences, des banques et des sonores, la première colonne, **⚠️**, marque d'un ⚠️ chaque ligne qui a un problème, et l'infobulle de la ligne dit lequel. Un clic sur son titre regroupe les lignes en anomalie. Sont en anomalie : une séquence ou un événement vide, qui ne joue rien ; une banque sans sonore actif, qui ne fournit rien, ou qui contient un sonore erroné ou non supporté ; un sonore erroné (fichier illisible ou endommagé) ou non supporté (fichier qui n'est pas un son lisible), que la diffusion ne joue pas. Un sonore désactivé, expiré ou en aperçu ne l'est pas : c'est voulu, ou en attente de l'indexation. Taper `vide` dans le filtre ne garde que les séquences et les événements vides. Un sonore hors des durées d'une banque n'est signalé que dans la [fiche de cette banque](sonores.md#fiche-dune-banque) et dans les relations de la [fiche du sonore](sonores.md#fiche-dun-sonore).
- **Tri** : un clic sur le titre d'une colonne trie la liste ; un second inverse l'ordre. Les lignes dont la cellule est vide restent à la fin, dans les deux sens, sauf les sonores sans artiste ou sans titre. La colonne **Priorité** des événements se trie par importance, pas par ordre alphabétique : imprévu, spécial, émission, fil musical, secours. Les colonnes de temps suivent le temps : la **Durée** des sonores, du plus court au plus long, puis les fichiers pas encore mesurés, puis les streams ; le **Début** et la **Fin** des événements, du plus tôt au plus tard : d'abord les événements récurrents, par l'heure, puis les événements ponctuels, par la date ; la **Récurrence**, du lundi au dimanche ; la **Prochaine diffusion**, de l'événement à l'antenne au plus lointain.
- **Mise à jour** : une liste se relit chaque fois que son onglet s'ouvre, et par <kbd>F5</kbd>.
- **Ouvrir** : un double-clic sur une ligne, ou <kbd>Entrée</kbd>, ouvre la fiche de l'élément.
- **Créer** : **Nouvel événement**, **Nouvelle séquence**, **Nouvelle banque**, **Nouveau stream** et **Nouveau feed** ouvrent une fiche vide. La liste des sonores a aussi **➕ Ajouter des fichiers…** ([Ajouter un sonore](sonores.md#ajouter-un-sonore)).
- **Clic droit** : **Dupliquer**, dans les listes Événements, Séquences et Banques ; des actions sur plusieurs éléments, dans les listes Sonores et Banques ; ne montrer que ce que dit la cellule, ou le cacher.

## Filtrer un tableau

Les listes, l'[airplay](prise-en-main.md#onglet-airplay), la [simulation](grille.md#simulation), la [recherche](prise-en-main.md#rechercher) et les [incidents](antenne.md#historique-et-incidents) se filtrent de la même façon.

**Un clic droit sur une cellule** propose de ne montrer que ce qu'elle dit, ou de le cacher :

| Cellule | Ce que propose le clic droit |
| --- | --- |
| Artiste, titre | **Seulement l'artiste « Les Gaufres »**, **Cacher l'artiste « Les Gaufres »**, **Seulement les sonores sans artiste** |
| Emplacement | **Seulement le dossier « pubs »**, **Cacher le dossier « pubs »** : le dossier du fichier, et ceux qu'il contient |
| Événement, séquence, banque, type, état, mode, priorité | **Seulement la banque « Pubs »**, **Cacher la banque « Pubs »** |
| Nom public | **Seulement ceux sans nom public**, **Cacher ceux sans nom public** |
| Nom public diffusé, dans l'airplay et la simulation | **Seulement les sonores masqués au public**, **Cacher les sonores masqués au public** |
| Niveau, nature, message, dans les incidents | **Seulement le niveau « alerte »**, **Cacher le niveau « alerte »** |

**L'entonnoir**, au bout du champ « Filtrer… », propose ce qui n'est pas dans une cellule.
Là où se montrent des sonores :

- **Nombre de diffusions…** : plus de, ou moins de, tant de fois, depuis que le sonore est dans MachinCast ;
- **Date de création…** : après, ou avant, un jour ; ce jour n'en fait pas partie ;
- **Seulement les sonores sans titre** ;
- **Étiquette…**, avec le plugin [Étiquettes](../../../plugins/tags/doc/etiquettes.md).

Une petite fenêtre règle le filtre, d'une phrase : « Seulement les sonores diffusés plus de 50 fois ».
**Seulement** se change en **Cacher**.

**Chaque filtre posé se lit au-dessus du tableau**, « Banque : Pubs », « Sauf artiste : Les Gaufres », et l'entonnoir se remplit.
Sa croix le retire ; **Retirer tous les filtres** les retire tous, au bout de la ligne, dans l'entonnoir ou au clic droit sur l'un d'eux.
Sans filtre, cette ligne disparaît.

- Les filtres s'ajoutent entre eux, et au texte tapé : une ligne n'est montrée que si elle répond à tous.
- Un second « seulement » sur la même colonne remplace le premier ; les « cacher » s'ajoutent. Un sonore peut porter plusieurs étiquettes : là, les « seulement » s'ajoutent aussi.
- Les exports n'enregistrent que les lignes montrées : **Exporter ce tableau…** comme **Exporter…**, dans l'airplay et la simulation.

### Vues enregistrées

Des filtres qui servent souvent se gardent sous un nom, pour **toute la station** : chaque poste les retrouve dans l'entonnoir du même tableau.

- **Enregistrer cette vue…** garde les filtres, le texte tapé et le tri. Elle ne garde ni la période montrée, ni les colonnes, que chaque compte règle pour lui. Un nom déjà pris demande s'il faut remplacer la vue.
- **Choisir une vue**, par son nom, dans l'entonnoir : ses filtres et son texte remplacent ceux du tableau.
- **Renommer ou supprimer une vue…** ouvre la liste des vues du tableau. Renommée ou supprimée, elle l'est pour toute la station.

## Colonnes des tableaux

Tous les tableaux de l'interface se règlent de la même façon : les listes, la recherche, les incidents, l'airplay de l'onglet Antenne et son onglet, la simulation, et les tableaux des fiches.

![Le clic droit sur les titres de la liste des sonores : une case par colonne, et « Rétablir les colonnes »](../captures/menu-colonnes.png)

- **Largeur** : les colonnes s'ajustent à leur contenu à chaque lecture du tableau. Pour en élargir ou en rétrécir une, glisser la bordure droite de son titre ; dès lors, le tableau garde les largeurs choisies, et ne s'ajuste plus de lui-même.
- **Ordre** : glisser le titre d'une colonne la déplace.
- **Colonnes montrées** : un clic droit sur les titres ouvre le menu des colonnes. Chaque case montre ou cache sa colonne ; la dernière colonne montrée ne se cache pas.
- **Colonnes cachées au départ** : la liste des sonores et la recherche en ont trois, à cocher dans ce menu.
	- **Date de création** : l'arrivée du sonore dans MachinCast, pas la date de son fichier.
	- **Banques** : les banques qui le contiennent.
	- **Nombre de diffusions** : depuis son arrivée, même celles que l'airplay ne montre plus.

	Un clic sur leur titre trie, par exemple pour trouver les sonores jamais diffusés. Le texte tapé ne se cherche pas dans ces trois colonnes ; l'entonnoir, lui, [filtre](#filtrer-un-tableau) par la date et par les diffusions.
- **Rétablir les colonnes**, en bas de ce menu, revient à l'ordre et aux colonnes d'origine, ajustées au contenu ; le tri du tableau reste.
- **Hauteur** : dans une fiche, les préférences ou la fenêtre d'un plugin, tirer vers le bas le petit trait sous un tableau l'agrandit, et la page défile d'autant. Un double-clic sur ce trait rend la hauteur d'origine. Un tableau montre toujours au moins 5 lignes, sauf celui de l'onglet Antenne sur un petit écran.
- **Exporter ce tableau…** : un clic droit dans le tableau, sur une ligne ou à côté, propose en dernier d'enregistrer le tableau en CSV, pour un tableur, ou en classeur LibreOffice ou Excel avec le plugin [Tableurs LibreOffice et Excel](../../../plugins/spreadsheets/doc/tableurs.md). Le fichier se choisit dans le sélecteur ; il reçoit l'extension du format s'il ne l'a pas. Il contient le tableau tel qu'il est affiché : les colonnes montrées, dans leur ordre, et les lignes que garde le filtre, dans l'ordre du tri. La barre d'état dit où il est enregistré.
- **Gardé d'une session à l'autre** : chaque tableau garde sa disposition pour toutes les fois où il s'ouvre, par exemple le tableau des sonores de toutes les fiches de banque. Elle est gardée pour votre compte : un autre compte du poste a la sienne.

## Enregistrer, annuler, fermer

Toutes les fiches, d'un événement, d'une séquence, d'une banque, d'un sonore ou d'un feed, se comportent de la même façon :

- **Un emoji dit ce que fait un bouton**, dans les fiches comme dans les menus et les questions : ➕ ajoute des lignes à un tableau, ➖ en retire, ❌ supprime la fiche.
- **Un onglet par élément** : une fiche déjà ouverte revient au premier plan.
- **Enregistrer** écrit toutes les modifications à la fois ; pendant ce temps, la fiche est grisée. S'il dure plus d'une seconde, pour une banque de dizaines de milliers de sonores par exemple, une barre de progression au milieu de la fiche dit ce qui s'enregistre et où il en est. Réussi, il **ferme l'onglet** de la fiche, sans autre annonce : la fiche se rouvre depuis sa liste. Refusé, la fiche se dégrise, reste ouverte, et dit pourquoi. **Annuler les modifications** remet la fiche telle qu'elle est en base. Les deux boutons ne servent que quand la fiche est modifiée.
- **Refus** : un nom interne vide, ou déjà pris par un élément du même type, n'est pas enregistré ; la fiche dit pourquoi, et garde ses modifications. De même si la base ne répond pas : « Enregistrement impossible : … ».
- **Erreurs en évidence** : l'erreur s'affiche **en haut de la fiche**, encadrée d'un liseré rouge, et chaque champ en cause est précédé de ⚠️ : le nom interne pour un nom vide ou déjà pris, le début et la fin pour une fin qui ne suit pas le début, la priorité, le début et la fin pour un chevauchement. Elle reste jusqu'au prochain **Enregistrer**, à **Annuler les modifications**, ou à la relecture de la fiche. Une suppression ou une restauration impossible s'y affiche de même. Le bas de la fiche ne garde que ce qui informe : fichiers ignorés d'un dépôt, élément supprimé.

![La fiche de l'émission « Matinale » refusée : « Le nom interne est obligatoire. » en haut, sur un liseré rouge, et ⚠️ devant « Nom interne »](../captures/fiche-erreur.png)

- **Fermer une fiche modifiée**, par son onglet ou en fermant la fenêtre, demande quoi faire : **Enregistrer** (<kbd>Entrée</kbd>), **Abandonner**, ou **Continuer l'édition** (<kbd>Échap</kbd>), qui la garde ouverte et modifiée.
- **Pendant la modification**, ce qu'une indexation ou la diffusion change en base (un sonore rattaché à une banque, un sonore qui expire) est gardé à l'enregistrement.

## Agir sur plusieurs sonores ou banques

Dans les listes **Sonores** et **Banques**, plusieurs lignes se sélectionnent à la fois, avec <kbd>Ctrl</kbd> (une par une) ou <kbd>Maj</kbd> (d'une ligne à une autre). Le **clic droit** propose des actions sur toute la sélection ; dans les sonores, **Pré-écoute…**, en tête, ne vaut que pour la ligne cliquée ([Pré-écoute](sonores.md#pré-écoute)). Chacune demande confirmation, « Désactiver 3 sonores ? », puis la barre d'état dit ce qui a changé, « 2 sonores désactivés. ».

| Liste | Action | Effet |
| --- | --- | --- |
| Sonores | **Activer maintenant** | Les sonores choisis deviennent `actif`. La diffusion d'un sonore `programmé` commence aussitôt : sa date de début devient l'heure de l'action. Un sonore en aperçu le reste, jusqu'à sa vérification. Un sonore `erroné`, `non supporté` ou `introuvable` est laissé de côté, et la barre d'état les compte : seule une vérification réussie de son fichier le rend `actif`. Le fichier d'un sonore qui était `désactivé` ou `expiré` est vérifié aussitôt. |
| Sonores | **Désactiver** | Les sonores choisis deviennent `désactivé`, et ne passent plus. Un sonore en aperçu le reste. |
| Sonores | **➕ Ajouter à des banques…** | Chaque sonore s'ajoute à la fin de chaque banque choisie, s'il n'y est pas déjà. |
| Sonores | **➖ Retirer de banques…** | Les sonores sont retirés des banques choisies. Un sonore dont le fichier est dans un répertoire de la banque y reviendra à la prochaine indexation. |
| Sonores | **Demander un audit complet** | La prochaine indexation, même rapide, vérifie ces fichiers en entier et mesure leurs silences, sauf ceux déjà vérifiés ainsi et inchangés depuis. La colonne État dit « actif, audit demandé » en attendant. |
| Banques | **Demander l'audit complet de leurs sonores** | La même demande, pour tous les sonores des banques choisies. |
| Banques | **Masquer l'artiste et le titre**, **Afficher l'artiste et le titre**, **Artiste et titre hérités du sonore** | Le réglage « Artiste et titre » de chaque banque choisie. |

Quand **Activer maintenant** porte à la fois sur des sonores dont la diffusion ne commence qu'à une date ultérieure et sur d'autres, une question remplace la confirmation :

- **Activer dès maintenant** : leur diffusion commence aussitôt, comme celle des autres ;
- **Laisser en attente** : ils gardent leur date de début, `programmé` jusque-là, et les autres deviennent `actif` ;
- **Annuler l'activation** : aucun sonore ne change.

Si tous les sonores choisis commencent plus tard, la confirmation habituelle suffit : **Activer maintenant** les active tous.

Une activation faite par erreur s'annule, même enregistrée dans la fiche d'une banque. Dans la liste des sonores, le clic droit sur l'un des sonores ainsi activés, ou laissés en attente, propose **Annuler l'activation** : il retrouve l'état et la date de début qu'il avait. S'il a été activé avec d'autres, une question propose d'annuler toute l'activation, ou seulement la sienne.

C'est possible tant que le sonore est `actif` ou `programmé`. Changer son état ou sa période de diffusion dans sa fiche y met fin.

## Dupliquer un élément

Pour créer une variante d'un événement, d'une séquence ou d'une banque, **Dupliquer** en fait une copie : le bouton au pied de sa fiche, ou le clic droit sur sa ligne. Le bouton n'est actif que pour un élément enregistré, sans modification en cours.

La copie s'ouvre dans un nouvel onglet, par exemple « Nouvelle séquence, copie de Passage pub ». **Rien n'est enregistré tant qu'on n'a pas cliqué sur Enregistrer.** Son nom interne est celui de l'original suivi de « (copie) », puis « (copie 2) »… ; on le change avant d'enregistrer.

| Copie d'une | Elle garde | Elle n'a pas |
| --- | --- | --- |
| Séquence | le nom public, le masquage et tous les éléments | — |
| Événement | la priorité, le nom public, le masquage et la liste de lecture | de dates ni de jours : choisir son créneau avant d'enregistrer |
| Banque | le nom public, le mode, le masquage, « ne pas répéter », les crossfades, les durées et les répertoires | de sonores : la prochaine indexation la remplit depuis ses répertoires |

L'original n'est jamais modifié.

## Supprimer un élément

Chaque fiche a un bouton **❌ Supprimer…**. Il demande toujours confirmation : **❌ Supprimer**, ou **Annuler la suppression** (<kbd>Entrée</kbd> et <kbd>Échap</kbd> annulent). La question dit où l'élément figure, et ce qui n'aurait plus rien après son retrait.

**Seule l'entrée en base change.** Les fichiers sonores et les répertoires des banques restent à leur place, intacts. L'historique de diffusion garde ses passages.

**Un élément supprimé se restaure**. Un sonore, une banque, une séquence ou un événement supprimé reste en base, marqué « supprimé » : il disparaît des listes, de la recherche et des choix, et n'est plus joué. Un double-clic sur sa cellule, dans l'airplay ou les incidents, rouvre sa fiche, qui dit quand il a été supprimé, et quand il sera effacé de la base ; elle ne se modifie pas, et son bouton **Restaurer** le remet en service. Restauré, il ne revient pas dans les listes d'où il avait été retiré, ni comme secours des streams. Si un autre élément a pris son nom entre-temps, ou son fichier pour un sonore, la fiche dit pourquoi elle ne peut pas le restaurer. Passé la durée de péremption, 60 jours par défaut, réglable dans les [paramètres du service](prise-en-main.md#page-tâches), page **Tâches**, il est effacé de la base pour de bon : il ne se restaure plus ; son fichier, lui, reste à sa place.

| Élément supprimé | Retiré de | Ce qui reste |
| --- | --- | --- |
| Sonore | ses banques, séquences et listes d'événements | Son fichier. S'il est dans un répertoire de banque, la prochaine indexation l'enregistre de nouveau : la question le rappelle. |
| Banque | ses séquences et listes d'événements | Ses répertoires et leurs fichiers ; ses sonores. |
| Séquence | ses listes d'événements | Ses sonores et ses banques. |
| Événement | — | Sa liste de lecture ; ses sonores, banques et séquences. Il ne joue plus, et les streams qui l'avaient pour secours n'en ont plus. |
| Feed | — | Rien : il quitte la base, sans se restaurer. Un feed qu'un stream suit ne se supprime pas. |

La fiche se ferme après la suppression.
