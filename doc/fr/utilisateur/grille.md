# Programmer la grille

[Guide de l'antenne](README.md) › Programmer la grille

- [Fiche d'un événement](#fiche-dun-événement)
- [Fiche d'une séquence](#fiche-dune-séquence)
- [Calendrier](#calendrier)
	- [Prochaine diffusion](#prochaine-diffusion)
	- [Sauter une session](#sauter-une-session)
- [Simulation](#simulation)

Les fiches s'ouvrent dans leur onglet, depuis les listes ([Listes et actions](listes.md)), l'onglet Antenne, le calendrier ou la recherche. Elles se comportent toutes de la même façon : voir [Enregistrer, annuler, fermer](listes.md#enregistrer-annuler-fermer).

Une fiche plus haute que la fenêtre défile, ses boutons toujours visibles en bas ; dans une fenêtre étroite, ses encarts passent l'un sous l'autre. La molette y fait défiler : elle ne change une liste, un nombre ou un curseur que si vous avez d'abord cliqué dessus.

## Fiche d'un événement

La fiche d'un événement s'ouvre dans un onglet nommé « Événement : » suivi de son nom ; **Nouvel événement**, dans la liste des événements, ouvre une fiche vide, de priorité `Émission`.

![La fiche de l'émission « Matinale » : ses noms, sa priorité, sa grille du lundi au vendredi de 07:00 à 09:00, et sa liste de lecture](../captures/fiche-evenement.png)

| Champ | Rôle |
| --- | --- |
| Nom interne | Obligatoire, et propre à l'événement : son nom dans les listes, l'historique et le log. |
| Nom public | Facultatif. Affiché sur la page publique à la place de l'artiste et du titre masqués ([Page publique et masquage](antenne.md#page-publique-et-masquage)). |
| Priorité | De la plus basse à la plus haute : `Secours`, qui ne joue qu'à la place d'un stream tombé ([Streams](antenne.md#streams)), puis `Fil musical`, `Émission` et `Spécial` ([Quel événement est à l'antenne](antenne.md#quel-événement-est-à-lantenne)). Au-dessus, l'`Imprévu`, pour une situation qu'on ne programme pas, comme une alerte de la sécurité civile, ne se choisit pas : la fiche d'un imprévu le montre grisé, et refuse un jour coché, puisqu'il ne se répète pas. |
| Artiste et titre | `Masqué par le nom public de l'événement` ou `Affichés` sur la page publique, pour tout ce que l'événement fait jouer ; `Selon la séquence, la banque ou le sonore` laisse décider ceux-ci. |

**Grille** : le **Début** et la **Fin** de la première occurrence, chacun à cocher, puis les **jours** où elle revient chaque semaine, à la même heure. Aucun jour coché : une seule occurrence. Dès qu'un jour est coché, **Début** et **Fin** ne montrent plus que l'heure de chaque occurrence ; la date de la première occurrence est gardée.

- Un début coché part de l'heure du moment, à la minute ; une fin cochée, d'une heure après le début.
- Une émission qui revient peut passer minuit : une heure de fin avant celle du début est celle du lendemain, et la fiche affiche « le lendemain » à côté. De 22:00 à « 00:00 le lendemain », ou de 22:00 à 02:00.
- Un fil musical sans début est permanent, et sert de fond. Décocher le début décoche aussi la fin et les jours.
- Un événement de secours n'a ni début, ni fin, ni jours : choisir `Secours` les décoche.
- Une émission ou un spécial a un début ; sans fin, il dure jusqu'au bout de sa liste.

**Fin de la liste** : ce que fait une émission ou un spécial qui a une fin quand sa liste se termine avant elle.

- **Rejouer la liste de lecture**, le choix par défaut : la liste reprend au début.
- **Basculer vers le fil musical** : l'émission s'arrête là, et le fil musical reprend l'antenne jusqu'à l'heure de fin.
- **Basculer vers un secours** : le secours choisi à côté joue sa liste, en boucle, jusqu'à l'heure de fin. S'il n'a rien de jouable, le fil musical reprend.
- **Prêter son nom au fil musical** : le fil musical joue jusqu'à l'heure de fin, mais **au nom de l'émission** : son nom public s'affiche sur la page publique, et l'artiste et le titre y sont masqués si l'émission les masque. Avec une **liste vide**, c'est le cas dès l'heure de début, sans couper le morceau en cours : utile quand l'émission est annoncée, mais que l'équipe ne peut pas prendre l'antenne à l'heure. Avec un générique seul dans la liste, il passe d'abord, puis le fil musical continue au nom de l'émission. Si une autre émission est en dessous, c'est elle qui joue sa liste, au nom de celle-ci. **Diffusion → Couper › cet événement par un fil musical** met fin au prêt. Une liste vide n'est alors pas une anomalie : ni la fiche, ni l'onglet Événements ne la signalent.

Le choix est grisé, sur **Rejouer la liste de lecture**, sans fin cochée, et pour un fil musical ou un secours, qui rejouent toujours leur liste.

**Secours d'un stream tombé** : le secours qui joue quand un stream de la liste tombe ([Streams](antenne.md#streams)). Il l'emporte sur celui que donne la fiche du stream ; **Celui de chaque stream** garde le secours de chaque stream. Grisé tant que la liste n'a pas de stream.

**Rien n'est enregistré**, et la fiche dit pourquoi, en haut, sur un liseré rouge, avec ⚠️ devant chaque champ en cause ([Enregistrer, annuler, fermer](listes.md#enregistrer-annuler-fermer)), pour :

- un nom interne vide, ou celui d'un autre événement ;
- une émission ou un spécial sans début, ou une fin qui ne suit pas le début ;
- un **chevauchement** avec un autre événement de même priorité, occurrences récurrentes comprises : « Chevauche l'événement « Journal », de même priorité, le 21/10/2026 à 09:00. ». Seul compte ce qui chevauche à partir de maintenant : ce que la grille a déjà diffusé ne bloque rien, et un chevauchement en cours est daté de l'instant présent ;
- une priorité changée pour un événement de secours qu'un stream ou un événement désigne ;
- **Basculer vers un secours** sans secours choisi.

**Session sautée** : quand la prochaine session de l'événement est [sautée](#sauter-une-session), en cours ou à venir, la fiche le dit en haut, sur un liseré orange : « La session du jeudi 22 octobre 2026 à 07:00 est sautée : elle ne jouera pas. ». Ce n'est qu'un avertissement : la fiche s'enregistre.

- Le saut tient au **jour** de la session, pas à son heure : changer l'heure de l'événement ne le rétablit pas, et la fiche annonce la session à sa nouvelle heure.
- **Rétablir** rétablit la session, comme le clic droit du calendrier, sans enregistrer la fiche ni toucher à ses champs. La barre d'état l'annonce, et la diffusion en tient compte aussitôt.
- Le bouton est grisé, et son infobulle dit pourquoi, pour une session qui a déjà commencé, ou dont une émission de même priorité a pris la place.

**Événement vide** : un événement sans élément s'enregistre, pour être complété plus tard. La fiche avertit de ce qu'en fera la diffusion, en haut, sur un liseré orange : une émission vide laisse l'événement en dessous prendre le relais, sans couper le sonore en cours, et l'onglet Antenne n'annonce aucune coupure à son heure ; un fil musical vide laisse un blanc à l'antenne, avec une alerte. La liste des événements le montre en anomalie.

**Secours non local** : un secours sert quand un flux tombe, souvent à une perte du réseau. S'il fait appel à un flux externe, un stream, directement, par une banque ou par une séquence, il tomberait avec lui : la fiche l'avertit en haut, « Un secours qui fait appel à un flux externe n'est pas recommandé : une perte du réseau le ferait taire, comme le flux qu'il secourt. », et la liste des événements le montre en anomalie, « secours non local ». Préférer des fichiers du poste.

**À l'antenne, aussitôt** : un événement enregistré, supprimé ou restauré vaut tout de suite, si la diffusion tourne. Une émission avancée coupe le sonore en cours à sa nouvelle heure ; une émission déplacée, raccourcie ou retirée change les sonores à venir de l'onglet Antenne. Un nom, un nom public ou un masquage changés ne retirent pas les sonores déjà annoncés : ils passeront comme prévu.

**Liste de lecture** : les sonores, les banques et les séquences que l'événement joue, dans l'ordre.

- **Ordre** : un élément se déplace par glisser-déposer, ou avec **↥ Monter** et **↧ Descendre**, qui déplacent ensemble tous les éléments choisis. Un même élément peut revenir.
- **➕ Ajouter des sonores…**, **➕ Ajouter des banques…**, **➕ Ajouter des séquences…** ouvrent la liste de ceux déjà en base, avec son filtre ; plusieurs se choisissent avec <kbd>Ctrl</kbd> ou <kbd>Maj</kbd>, puis **➕ Ajouter**.
- **➕ Ajouter des feeds…** ajoute un stream depuis un [feed](sonores.md#feeds), pour retransmettre une émission en extérieur : le stream qui suit déjà ce feed, sinon un nouveau stream, créé à l'enregistrement (la ligne le dit : « nouveau stream »).
- Un bouton d'ajout qui n'aurait rien à proposer, sans sonore, banque, séquence ou feed en base, est caché ; il revient dès qu'il y a de quoi ajouter, à la prochaine ouverture de la fiche ou par <kbd>F5</kbd>.
- **Déposer des fichiers** glissés depuis le navigateur de fichiers les ajoute en fin de liste ([Ajouter un sonore](sonores.md#ajouter-un-sonore)).
- **➖ Retirer l'élément** retire les lignes choisies, sans rien demander : le sonore, la banque ou la séquence reste en base.
- **Copier et coller** : plusieurs lignes se choisissent à la fois, avec <kbd>Ctrl</kbd> (une par une) ou <kbd>Maj</kbd> (d'une ligne à une autre). <kbd>Ctrl</kbd>+<kbd>C</kbd>, ou **Copier** au clic droit, les copie ; <kbd>Ctrl</kbd>+<kbd>V</kbd>, ou **Coller**, les ajoute après la ligne courante, ou en fin de liste, dans la même fiche ou dans celle d'un autre événement, ou d'une séquence ; les sonores d'une [banque](sonores.md#fiche-dune-banque) et les résultats de la [recherche](prise-en-main.md#rechercher) se copient et se collent de même ; un événement copié depuis la recherche est laissé de côté. Les lignes collées restent choisies. Une séquence ne se colle pas dans une séquence : la fiche dit ce qu'elle a laissé de côté. Copiées, les lignes passent aussi en texte, à coller dans un tableur ou un message. Rien n'est en base avant **Enregistrer**.
- **Couper et tout sélectionner** : <kbd>Ctrl</kbd>+<kbd>X</kbd>, ou **Couper** au clic droit, copie les lignes choisies puis les retire, prêtes à être collées ailleurs ; **Tout sélectionner**, au clic droit ou par <kbd>Ctrl</kbd>+<kbd>A</kbd>, choisit toutes les lignes. Le menu **Tableau** propose les mêmes actions.
- **Banque « ne pas répéter »** : la fiche signale chaque appel d'une banque marquée juste après elle-même, qui sera toujours sauté. Ce n'est qu'un avertissement.
- **Ouvrir un élément** : un double-clic, ou <kbd>Entrée</kbd>, ouvre sa fiche dans un autre onglet.
- **Longue liste** : la fiche ne montre d'abord que ses 1 000 premiers éléments ; arriver au bas de la liste charge les suivants, et le titre de la liste le dit tant que tous ne sont pas montrés : « Éléments : 1000 montrés sur 3000, la suite se charge en descendant ». Ce nombre se règle dans les [préférences](prise-en-main.md#préférences-de-linterface), page **Interface**. Les ajouts chargent d'abord toute la liste, puisqu'ils vont à sa fin ; l'avertissement d'une banque « ne pas répéter » ne porte que sur les éléments montrés. Enregistrer une fiche dont on n'a pas touché à la liste ne la réécrit pas.

## Fiche d'une séquence

La fiche d'une [séquence](antenne.md#séquences) s'ouvre dans un onglet nommé « Séquence : » suivi de son nom ; **Nouvelle séquence** ouvre une fiche vide.

![La fiche de la séquence « Passage pub » : un jingle, deux appels à la banque « Publicité », l'identifiant de la station](../captures/fiche-sequence.png)

| Champ | Rôle |
| --- | --- |
| Nom interne | Obligatoire, et propre à la séquence. |
| Nom public | Facultatif. Affiché sur la page publique à la place de l'artiste et du titre masqués, si l'événement n'en a pas. |
| Artiste et titre | `Masqué par le nom public de la séquence` ou `Affichés` sur la page publique, pour les sonores que joue la séquence, sauf si l'événement en décide ; `Selon la banque ou le sonore` laisse décider ceux-ci. |

**Éléments** : la liste ordonnée des sonores et des banques que joue la séquence, avec un détail : l'emplacement d'un sonore, le mode d'une banque et « ne pas répéter » si elle l'est. Elle se gère comme la liste de lecture d'un événement : glisser-déposer, **Monter** et **Descendre**, **➕ Ajouter des sonores…**, **➕ Ajouter des banques…**, dépôt de fichiers, **➖ Retirer l'élément**, copier et coller, et une longue liste se charge au fil de la descente. Un même sonore ou une même banque peut revenir ; une séquence ne contient jamais une autre séquence. La fiche signale les appels qui seront sautés à cause d'une banque « ne pas répéter ».

**Séquence vide** : elle s'enregistre, pour être complétée plus tard ; la fiche avertit en haut, sur un liseré orange, qu'elle ne joue rien, et la diffusion la saute.

**Événements** : la liste des événements où figure la séquence ; un double-clic ouvre leur fiche.

## Calendrier

Le **Calendrier**, deuxième onglet, ouvert juste après l'onglet Antenne dès qu'un événement a un début ou une fin, sans croix pour le fermer, montre ce qui est prévu, et ce qui a été diffusé ; **Affichage → Ouvrir l'onglet Grille horaire**, ou <kbd>Maj</kbd>+<kbd>F2</kbd>, le ramène au premier plan. Il s'ouvre sur la semaine du jour, du premier jour de la semaine, lundi ou dimanche, au dernier ; une ligne rouge marque l'heure qu'il est.

![Le calendrier de la semaine : la Matinale et le Journal du lundi au vendredi, la Matinale du vendredi sautée et hachurée, un spécial le samedi, et à droite de chaque jour passé ce qui a réellement été diffusé](../captures/calendrier.png)

- **Naviguer** : en haut à gauche, « Aujourd'hui » revient à la semaine, ou au jour, d'aujourd'hui ; « ◀ Avant » et « Après ▶ » passent à la semaine, ou au jour, d'avant ou d'après, jusqu'à 28 jours après aujourd'hui. Vers le passé, le calendrier s'arrête à la durée de péremption, 60 jours par défaut, réglable dans les [paramètres du service](prise-en-main.md#page-tâches), page **Tâches** : la base n'a plus rien d'avant. Dans la semaine de cette limite, les jours d'avant sont grisés et vides. La liste déroulante, à droite, choisit la vue : « Jour » montre un seul jour ; « Semaine » revient à la semaine ; « Semaine type » montre la grille entière (voir plus bas).
- **Semaine type** : le troisième choix de la liste déroulante montre toute la grille sur une semaine sans date.
  Chaque événement récurrent y figure à ses jours et heures, même s'il ne revient qu'une semaine sur deux ou une fois par mois, avec sa récurrence sous son nom.
  Les émissions qui se partagent un créneau en alternance se placent côte à côte, chacune avec sa règle, comme « 1er, 3e et 5e mercredi du mois ».
  Les événements ponctuels, les sessions sautées, l'airplay et le fil musical permanent n'y figurent pas.
  Les boutons de navigation y sont inactifs ; un double-clic sur un bloc ouvre sa fiche.
- **Lire une nuit d'un seul tenant** : un jour du calendrier va de minuit à minuit, ou de 2 h, 4 h ou 6 h à la même heure le lendemain, au choix des [paramètres du service](prise-en-main.md#page-préférences-locales), page **Préférences locales** ; la page **Calendrier** de l'intranet le suit aussi. Quand il commence à 4 h, une émission de 23 h à 1 h reste un seul bloc, à la suite de la soirée ; les heures, à gauche, vont de 04:00 à 03:00. À 2 h 30 du matin, le jour en gras et la ligne rouge sont encore ceux de la veille, et un clic sur 02:00 dans la colonne du mercredi propose un événement le jeudi à 2 h. Seul l'affichage change : une émission calée le lundi à 2 h commence bien le lundi à 2 h, et se dessine dans la colonne du dimanche.
- **Nommer les blocs** : la liste « Vue privée » / « Titres affichés », sur la deuxième ligne, nomme chaque bloc par le nom de l'événement, celui de l'équipe, ou par son titre affiché, son nom public, celui des auditeurs ; un événement sans nom public, ou dont le nom public est un format qui cite `{artiste}` ou `{titre}`, garde son nom. Le choix reste d'une ouverture à l'autre. Un nom trop long pour son bloc finit par « … », et celui d'un événement très court s'écrit plus petit ; survoler le bloc le donne en entier.
- **Zoomer sur les heures** : la liste **🔍**, en haut à droite, montre 4, 8, 12 ou 24 heures dans la hauteur de la grille (« vue 4h » … « vue 24h », 12 heures à l'ouverture). <kbd>Maj</kbd> + molette, dans la grille, passe au zoom voisin : vers le haut, plus près ; vers le bas, plus loin. La molette seule fait défiler les heures. Le zoom garde l'heure du haut de la grille.
- **Ce qui est prévu** : chaque occurrence d'un événement est un bloc, à la couleur de sa priorité. Le bloc est **plein** là où l'événement passerait à l'antenne, **estompé** là où un autre, plus prioritaire, le masque. Les fils musicaux permanents et les occurrences de 24 heures ou plus sont dans la **bande de la journée entière**, sous le nom du jour. Une émission sans fin se dessine jusqu'au prochain événement de même priorité, au plus tard jusqu'à la fin de son jour : minuit, ou l'heure où commence un jour du calendrier. Les événements de secours n'y sont pas. Un événement [supprimé](listes.md#supprimer-un-élément) garde ses blocs d'avant sa suppression, jusqu'à ce qu'il soit effacé de la base ; son infobulle dit quand il a été supprimé.
- **Ce qui a été diffusé** : à droite de chaque jour passé, une bande étroite par événement réellement joué. Un écart entre le bloc et la bande montre un écart entre la grille et l'antenne. Un événement de secours, joué à la place d'un stream tombé, a sa bande en orange ; elle est toujours montrée, puisqu'il n'a pas de case.
- **Spécial, Émission, Fil musical** : chaque case montre ou cache les blocs de sa priorité. Un carré devant son nom donne leur couleur : rouge pour les spéciaux, bleu pour les émissions, vert pour les fils musicaux. Un imprévu n'a pas de case : ses blocs et sa bande, en violet, sont toujours montrés.
- **Survoler** un bloc donne l'événement, ses heures, sa récurrence et ce qui en joue ; une bande, ses heures et son nombre de passages.
- **Double-cliquer** sur un bloc ou une bande ouvre la fiche de l'événement.
- **Cliquer sur une heure libre**, pas encore passée, propose de créer un événement sur l'heure entière : « Créer un événement le dimanche 25 octobre 2026 de 13:00 à 14:00 ? ». **Créer** ouvre la fiche d'un nouvel événement réglé sur cette heure ; rien n'est en base avant **Enregistrer**.

### Prochaine diffusion

Dans l'onglet **Événements**, la colonne **Prochaine diffusion** donne le prochain passage à l'antenne de chaque événement, sur huit semaines, comme le calendrier le montre : une session sautée ou recouverte par un événement plus prioritaire ne compte pas, et une émission en alternance prend les passages que lui donne son événement méta.
Un événement déjà à l'antenne y est marqué **à l'antenne**.
Au clic droit sur cette cellule, **Reprogrammer la prochaine diffusion…** décale cette seule session, comme **Décaler cette session…** du calendrier : la fenêtre du choix montre la semaine de la session, pour voir les émissions qui l'entourent.

### Sauter une session

Pour des vacances, un jour férié ou une émission exceptionnelle, une session d'un événement récurrent se saute, sans toucher à l'événement. **Clic droit** sur le bloc d'une session à venir :

- **Sauter cette session** : elle ne passe pas à l'antenne ;
- **Sauter les sessions jusqu'au…** : un calendrier fait choisir le dernier jour, et toutes les sessions de l'événement jusqu'à ce jour, compris, sont sautées. **OK** ou <kbd>Entrée</kbd> valide, **Annuler : Sauter des sessions** ou <kbd>Échap</kbd> ne saute rien ;
- **Décaler cette session…** : choisir le nouveau début, date et heure, à partir de maintenant ; la session est sautée, et une copie de l'événement, en occurrence unique, la joue au nouveau moment, de même durée, avec les mêmes éléments et réglages. Elle s'appelle « {événement} (session décalée du {jour}) », et se modifie ou se supprime depuis sa fiche. Une session décalée sur celle d'un autre événement de même priorité ne bouge pas : la barre d'état dit laquelle elle chevaucherait. Rétablir la session d'origine laisse la copie : la supprimer, pour ne pas jouer deux fois.

Une session sautée reste dans le calendrier, **hachurée** : à sa place, l'antenne joue ce qui jouerait sans elle, en général le fil musical. Pour la remplacer par une autre émission, **cliquer** sur son créneau, comme sur une heure libre : la nouvelle émission peut l'occuper. La diffusion en tient compte aussitôt, et l'onglet Antenne montre les nouveaux sonores à venir. La barre d'état dit ce qui a été sauté.

**Clic droit** sur une session sautée, tant qu'elle est à venir : **Rétablir cette session**. Si une émission a pris sa place entre-temps, elle n'est pas rétablie, et la barre d'état dit laquelle la chevaucherait. Seules les sessions à venir d'un événement qui revient chaque semaine se sautent ; un événement unique se supprime, ou se déplace dans sa fiche. La [fiche de l'événement](#fiche-dun-événement) annonce aussi sa prochaine session sautée, et la rétablit.

## Simulation

**Affichage → Ouvrir l'onglet Simulation** vérifie une grille avant sa mise à l'antenne : il montre ce qui serait diffusé sur une période, sans rien jouer et sans rien changer.

![La simulation de la fin de matinée : les passages prévus, aucune alerte ni incident](../captures/simulation.png)

- **Période** : du début à la fin, à la minute. À l'ouverture, l'heure qui vient.
- **Simuler** : la diffusion rejoue la période selon ses règles, à partir de l'historique réel : position dans chaque liste, cycle de chaque banque, nombre de lectures de chaque sonore. Rien n'est écrit en base, aucun son n'est joué, et l'interface reste utilisable pendant ce temps. Le tableau est alors grisé, sous un encadré **Calcul en cours** dont la barre montre l'avancement. Chaque simulation tire au hasard.
- **Résultat** : chaque passage simulé, avec son début, sa fin, son artiste, son titre, l'emplacement de son fichier, son événement, sa séquence et sa banque, puis son nom public diffusé ; l'artiste et le titre y restent toujours renseignés, même quand l'événement les masque au public : seul le nom public diffusé montre ce que les auditeurs liront ; l'événement prend la couleur que lui donne un plugin, s'il y en a un. Au-dessus, le bilan, par exemple « 68 passages, aucune alerte ni incident. Rien n'a été écrit en base. » ; en dessous, les alertes et incidents simulés, comme un blanc.
- **Filtrer…**, le clic droit sur une cellule et l'entonnoir ne gardent qu'une partie des passages, comme dans tous les tableaux ([Filtrer un tableau](listes.md#filtrer-un-tableau)) ; les filtres restent pour la simulation suivante.
- **Exporter…** enregistre le résultat, les seuls passages montrés, au format choisi dans le sélecteur de fichier : **Tableur CSV**, **Playlist PLS** ou **Page HTML**, et, avec le plugin [Tableurs LibreOffice et Excel](../../../plugins/spreadsheets/doc/tableurs.md), un classeur LibreOffice ou Excel. Le fichier reçoit l'extension du format s'il ne l'a pas déjà : un export ne remplace jamais un fichier sonore.
- **Exporter le son** : dans le même sélecteur, **Son Ogg Vorbis**, **Son MP3** et **Son M4A, en AAC** enregistrent ce que l'antenne aurait fait entendre, fondus, coupures et gains compris : un sonore de secours, à diffuser quand le site émetteur n'a plus le réseau. L'export porte toujours sur toute la période simulée, même si un filtre en cache des passages.
  - Une fenêtre demande la **qualité**, un débit moyen en kb/s, et donne la **taille estimée** du fichier, à côté de la place libre : environ 86 Mo pour une heure à 192 kb/s. En Ogg Vorbis et en MP3, le débit est variable : de la parole pèse moins.
  - Un encadré montre ensuite l'avancement de l'export, et **Annuler l'export** l'arrête sans rien laisser. L'interface reste utilisable pendant ce temps ; fermer l'onglet arrête aussi l'export. Il s'efface devant la diffusion : sur un poste chargé, il dure plus longtemps.
  - Un stream ou une entrée audio laisse un silence de sa durée, que la fenêtre annonce : la simulation ne les capte pas. Un fichier illisible aussi, que MachinCast nomme à la fin.
  - Le fichier est toujours nouveau : choisissez un nom libre, hors des répertoires de vos banques, où MachinCast n'écrit jamais. Pour le diffuser, ajoutez-le ensuite vous-même à une banque.
- **Échec** : une base injoignable s'affiche à la place du bilan, après « Simulation impossible : ».
- Une nouvelle simulation remplace la précédente. Fermer l'onglet pendant une simulation l'arrête.
