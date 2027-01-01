# Ce qui passe à l'antenne

[Guide de l'antenne](README.md) › Ce qui passe à l'antenne

- [Quel événement est à l'antenne](#quel-événement-est-à-lantenne)
- [Comment une liste de lecture se déroule](#comment-une-liste-de-lecture-se-déroule)
- [Séquences](#séquences)
- [Quel sonore une banque fournit](#quel-sonore-une-banque-fournit)
- [Expiration des sonores](#expiration-des-sonores)
- [Enchaînements](#enchaînements)
- [Blanc dans un sonore](#blanc-dans-un-sonore)
- [Blanc entendu à l'antenne](#blanc-entendu-à-lantenne)
- [Silences au début et à la fin](#silences-au-début-et-à-la-fin)
- [Streams](#streams)
- [Page publique et masquage](#page-publique-et-masquage)
- [Piloter la diffusion](#piloter-la-diffusion)
- [Interrompre l'antenne](#interrompre-lantenne)
	- [Depuis le prochain sonore](#depuis-le-prochain-sonore)
- [Historique et incidents](#historique-et-incidents)

## Quel événement est à l'antenne

À tout instant, l'antenne suit **un seul événement**, choisi ainsi :

- **Priorité** : un `imprévu`, comme une alerte de la sécurité civile, l'emporte sur tout ; un `spécial` l'emporte sur une `émission`, qui l'emporte sur un `fil musical`. Quand l'événement prioritaire se termine, celui qui est en dessous reprend.
- **Fil musical permanent** : un fil musical sans date de début ni de fin sert de fond ; il couvre tout le temps où rien d'autre n'est programmé, pas même un autre fil musical.
- **Fils musicaux selon l'heure** : plusieurs fils musicaux peuvent se relayer, par exemple un fil de nuit de 00:00 à 06:00, tous les jours, sur un fil de jour permanent.
- **Toujours un fil musical** : s'il n'en existe aucun, l'interface en crée un, « Fil musical », permanent et vide ([Les premiers pas](prise-en-main.md#les-premiers-pas)). Vide, il laisse un blanc à l'antenne, avec une alerte.
- **Heures** : un événement est à l'antenne de son début, inclus, à sa fin, exclue : une émission de 20:00 à 22:00 laisse la place à 22:00 pile. Toutes les heures sont celles de Paris, l'heure locale du poste.
- **Récurrence** : un événement qui se répète revient chacun des jours cochés, à la même heure, à partir de sa première diffusion, sans date de fin. Pour des vacances ou un jour férié, ses sessions se sautent depuis le calendrier ([Sauter une session](grille.md#sauter-une-session)).
- **Passage de minuit** : un événement peut finir le lendemain, par exemple de 23:00 à 01:00 ; pour un événement récurrent, c'est le jour du début qui compte.
- **Émission ou spécial sans fin** : il reste à l'antenne jusqu'au bout de sa liste, qui ne boucle pas ; l'événement en dessous reprend alors. Un événement de même priorité qui commence après lui prend l'antenne ; il reprend ensuite là où il en était, si sa liste n'est pas épuisée.
- **Chevauchement** : deux événements de même priorité ne se chevauchent pas : la [fiche d'un événement](grille.md#fiche-dun-événement) le refuse.
- **Changement d'heure** : un événement garde son heure. Une émission de 21:00 reste à 21:00 après le passage à l'heure d'été ou d'hiver ; l'heure sautée ou répétée, la nuit du changement, tombe dans le fil musical de nuit. Une émission programmée pendant cette heure-là : à l'heure d'été, une émission de 02:30 commence à 03:00, quand l'horloge saute ; à l'heure d'hiver, une émission de 02:30 à 03:30 joue de 02:30 à 03:00, laisse le fil musical pendant la première demi-heure de l'heure répétée, puis reprend de 02:30 à 03:30.

Le [calendrier](grille.md#calendrier) montre la grille qui en résulte, semaine par semaine.

## Comment une liste de lecture se déroule

- **Ordre** : les éléments passent dans l'ordre de la liste. Un même élément peut y revenir, par exemple un jingle entre chaque titre. Une banque fait jouer un seul de ses sonores ; une [séquence](#séquences), tous ses éléments.
- **Éléments sautés** : une banque dont aucun sonore n'est jouable, ou un sonore qui ne l'est pas, est sauté : la liste passe à l'élément suivant.
- **Boucle** : arrivée au bout avant la fin de l'événement, la liste reprend au début. Une émission ou un spécial **sans fin** ne boucle pas : une fois sa liste jouée, l'événement en dessous reprend.
- **Début d'un événement** : il coupe **net** le sonore en cours, quel qu'il soit. Une émission de 20:00 démarre à 20:00 pile.
- **Fin d'un événement** : si aucun autre ne commence, le dernier sonore est joué jusqu'au bout, puis le fil musical reprend. Si un autre commence juste après, il coupe ce dernier sonore.
- **Retour au fil musical** : il reprend à l'élément qui suit le dernier qu'il a joué, pas au début de sa liste.
- **Chaque occurrence** d'une émission récurrente reprend sa liste au début.
- **Rien à diffuser** : un blanc à l'antenne, et une alerte `blanc`. Le blanc cesse dès qu'un sonore redevient jouable ou qu'une émission commence.

La diffusion lit sa position dans son historique : après un redémarrage, elle reprend là où elle en était.

## Séquences

Une **séquence** est une suite de sonores et de banques, jouée dans l'ordre, qu'on place comme un seul élément dans la liste d'un ou de plusieurs événements. Par exemple, « Passage pub » joue le sonore « Début de publicité », deux fois la banque « Publicité », puis la banque « Identifiant station ».

- **Ordre** : les éléments passent dans l'ordre de la séquence ; chaque banque fait jouer un seul sonore. Une séquence ne contient jamais une autre séquence.
- **Éléments sautés** : un élément non jouable est ignoré. Une séquence dont rien n'est jouable est sautée, comme une banque vide.
- **Comme un seul sonore** : à la fin de son événement, la séquence va jusqu'au bout. Un événement qui commence la coupe net, avec son sonore en cours : ses éléments restants ne sont pas joués.
- **Ensuite** : la liste de l'événement reprend à l'élément qui suit la séquence.

Les séquences se créent dans leur [fiche](grille.md#fiche-dune-séquence).

## Quel sonore une banque fournit

Une banque appelée par une liste fait jouer **un seul** de ses sonores, selon son mode :

- **Ordre descendant du tableau des sonores** : le sonore qui suit, en descendant le tableau des sonores de la banque, le dernier qu'elle a fait jouer ; après le dernier, elle reprend au début.
- **Ordre ascendant du tableau des sonores** : de même, en remontant le tableau, du dernier sonore au premier ; après le premier, elle reprend au dernier. Un nouveau fichier, ajouté en fin de tableau, passe donc le premier.
- **A→Z du nom de fichier**, **Z→A du nom de fichier** : comme une banque séquentielle, mais dans l'ordre alphabétique du nom des fichiers, ou dans l'ordre inverse, quel que soit leur dossier. La rotation se prépare en nommant les fichiers : un numéro de même longueur en tête, comme `01-hiver.mp3`, `02-printemps.mp3`, `03-été.mp3`, et pas `1-…` et `10-…`, qui passerait avant `2-…`. Un fichier ajouté ou renommé prend sa place dès le sonore suivant.
- **Aléatoire** : un sonore tiré au hasard parmi ceux qu'elle n'a pas encore joués dans son cycle. Tant que tous ne sont pas passés, aucun ne revient, et un nouveau cycle ne commence jamais par le dernier joué. Un sonore ajouté entre dans le cycle en cours.
- **Banque par banque** : seuls comptent les passages fournis par la banque elle-même. Un sonore présent dans deux banques suit le cycle de chacune séparément.
- **Sonores jouables** : seul un sonore à l'état `actif` est choisi, dans sa période de diffusion quand elle est renseignée, et sous son maximum de lectures ([États d'un sonore](sonores.md#états-dun-sonore)).
- **Rien de jouable** : la banque ne fournit rien, et la liste passe à l'élément suivant.

**Banque « ne pas répéter ».** Une banque marquée « ne pas répéter », comme une banque de jingles, ne passe jamais deux fois de suite :

- si le dernier sonore diffusé vient d'elle, l'élément suivant qui l'appelle est sauté : une liste « jingle, jingle, titre » donne un jingle puis le titre ;
- la règle tient d'un événement à l'autre, après une coupure nette et après un redémarrage ;
- si, la banque sautée, une émission ou un spécial n'a plus rien de jouable, il se termine (alerte `événement terminé plus tôt`) et l'événement en dessous reprend ; un fil musical, lui, se tait (alerte `blanc`) ;
- les fiches d'une [séquence](grille.md#fiche-dune-séquence) et d'un [événement](grille.md#fiche-dun-événement) préviennent quand une banque marquée est appelée juste après elle-même : ce deuxième appel sera toujours sauté.

## Expiration des sonores

La diffusion passe un sonore `actif` à l'état `expiré` :

- **Maximum de lectures** : dès le passage qui l'atteint. Toutes ses diffusions comptent, depuis son arrivée dans MachinCast, même celles que l'airplay ne montre plus. Le sonore finit de jouer ce passage.
- **Période de diffusion** : dès que sa date de fin est atteinte. Avant sa date de début, un sonore est `programmé` : il passe `actif`, et se joue, à cette date.

Un sonore expiré garde son fichier, ses banques et ses listes ; seul son état change. Pour le remettre à l'antenne, sa [fiche](sonores.md#fiche-dun-sonore) le repasse à `actif`, après avoir relevé son maximum ou repoussé sa période ; sinon il expire de nouveau.

## Enchaînements

Les sonores s'enchaînent selon leurs **crossfades** :

- le **crossfade de début** d'un sonore : il monte, de silencieux à plein volume, pendant ce temps ;
- le **crossfade de fin** : le sonore suivant démarre autant avant la fin, et celui-ci s'éteint pendant ce temps. Les deux se superposent ;
- **les deux sont nécessaires** : deux sonores ne se superposent que si le premier a un crossfade de fin **et** le second un crossfade de début. Sinon, le premier joue jusqu'au bout, puis le second démarre aussitôt, à plein volume ;
- **d'où viennent les crossfades** : ceux qu'impose la banque qui a fourni le sonore ; sinon ceux de la fiche du sonore, s'ils y sont paramétrés (0 seconde en est un) ; sinon ceux que la banque applique à défaut ; sinon ceux des [paramètres du service](prise-en-main.md#page-ajustements-de-sonores) ; sinon aucun ;
- **coupure nette** : au début d'un événement, le sonore en cours s'arrête aussitôt, sans fondu.
- **les essayer et les régler** : l'onglet [Enchaînements](aide/enchainements.md), du plugin **Ajustements du mixage**, montre et fait entendre l'enchaînement de deux sonores, sur la sortie de pré-écoute, et enregistre leurs fondus pour un sonore, pour une banque ou par défaut.

Un fichier disparu au moment de le jouer n'est pas joué : l'incident `fichier introuvable` est noté, la diffusion passe au sonore suivant, et ne le repropose pas pendant une heure.

Quand le poste est très chargé, il arrive qu'un fichier ne démarre pas. MachinCast le relance au bout de 2 secondes, et il joue alors en entier. S'il n'a toujours pas démarré 10 secondes après son premier essai, le sonore suivant le remplace, et l'incident `lecture bloquée` est noté. C'est fortuit : le sonore rejoue normalement à son tour suivant.

## Blanc dans un sonore

Un sonore qui ne donne plus de son pendant qu'il joue, 10 secondes sous -90 dB, présente un **blanc** : un fichier mal monté, ou un stream dont le studio ne transmet plus que du vide. L'incident `blanc dans un sonore` est noté dans le [log](#historique-et-incidents), avec l'endroit du fichier où commence le blanc et son niveau moyen, pour retrouver le défaut dans un éditeur audio. Les fondus d'un sonore ne sont pas des blancs.

Par défaut, le blanc est seulement noté, et le sonore continue. Avec **Passer au sonore suivant, ou au secours d'un stream**, dans les [paramètres du service](prise-en-main.md#page-audio), page **Audio** :

- un fichier laisse aussitôt l'antenne au sonore suivant ;
- un stream la laisse à son événement de secours, ou à l'événement en dessous, comme un flux tombé ; il reste à l'écoute, et reprend l'antenne en fondu dès que son son revient.

La durée et le niveau d'un blanc se règlent sur la même page. Ce n'est pas un [silence au début ou à la fin](#silences-au-début-et-à-la-fin) d'un fichier, que la diffusion peut retirer.

## Blanc entendu à l'antenne

La diffusion mesure chaque sonore, pas ce que la carte son en fait. Un second programme, `Machin cast`, écoute donc la carte de l'antenne pendant qu'un sonore joue, même quand personne n'a l'interface ouverte. S'il n'entend rien pendant la durée d'un blanc, plus 2 secondes, il note l'incident `blanc entendu à l'antenne` ; au retour du son, quand il l'entend depuis 3 secondes, il note la durée du blanc.

- Il prend la **durée** et le **niveau** réglés pour le [blanc dans un sonore](#blanc-dans-un-sonore).
- La diffusion plantée ou figée au milieu d'un sonore est aussi un blanc. Arrêtée exprès, ou sans rien à diffuser, elle n'en est pas un.
- Un sonore muet fait les deux incidents, l'un dit où est le défaut dans le fichier, l'autre ce qui s'est entendu.
- Il écoute **avant** la sourdine et le niveau de la carte : une carte muette, un câble débranché ou un ampli éteint ne se voient pas d'ici.
- Avec une sortie ALSA, qui n'a pas de port de monitoring, l'antenne n'est pas écoutée.

## Silences au début et à la fin

Un fichier peut commencer ou finir par un silence : un passage sous le seuil, un souffle, une fin de réverbération. Pour ne pas les entendre, la diffusion peut jouer un sonore **sans ses silences**. Le fichier n'est pas modifié : seule la durée de ses silences est notée.

- **Mesure** : l'**audit complet** mesure les silences de chaque fichier ([Indexation depuis l'interface](sonores.md#indexation-depuis-linterface)), sous le seuil des [paramètres du service](prise-en-main.md#page-ajustements-de-sonores), -40 dB par défaut. L'indexation rapide ne les mesure pas.
- **Quand** : jamais par défaut. Un sonore est joué sans ses silences si sa [fiche](sonores.md#fiche-dun-sonore) le demande, ou si la [banque](sonores.md#fiche-dune-banque) qui l'a fourni le demande.
- **Jeu** : ses fondus se placent autour de son début et de sa fin détectés. Par défaut, le **fade-in se termine** au début détecté : le son arrive à plein volume ; le **fade-out commence** à la fin détectée : le son va à plein volume jusqu'à sa fin, et s'éteint sur le silence qui suit. Chacun peut aussi « commencer » ou « être en cours » à sa borne. La lecture s'étend dans les silences d'autant que les fondus y débordent, sans jamais sortir du fichier : un fondu plus long que le silence commence, ou finit, en cours de route.
- **Réglage** : dans les [paramètres du service](prise-en-main.md#page-ajustements-de-sonores), page **Ajustements de sonores**, pour tous les sonores ; une [banque](sonores.md#fiche-dune-banque) ne règle que la présence et la durée de leurs crossfades. La [frise](sonores.md#frise-dun-fichier) de la pré-écoute et de l'onglet Antenne les montre.
- **Jamais audité** : un sonore dont les silences n'ont pas été mesurés est joué en entier. Après avoir ajouté des sonores ou activé la détection, demander un audit complet.
- **Correction** : le début et la fin détectés se corrigent à la main dans la fiche du sonore ; l'audit ne les modifie plus ensuite.

## Streams

Un **stream** relaie un flux audio par Internet, un direct extérieur par exemple, à son adresse ou à celle d'un [feed](sonores.md#feeds) :

- **Début d'un événement** de priorité égale ou supérieure : il coupe le stream net, comme un fichier.
- **Fin de son événement** : le stream s'éteint pendant son crossfade de fin, et le sonore suivant enchaîne.
- **Flux tombé** : un flux qui ne répond pas, qui s'arrête avant la fin de son événement, ou qui ne donne plus de son pendant 10 secondes, est tombé. L'incident `flux tombé` est noté, et l'**événement de secours** du stream joue sa liste à sa place, en boucle. Sans événement de secours, l'événement en dessous reprend, le plus souvent le fil musical.
- **Reconnexion** : tant que son événement est à l'antenne, la diffusion retente la connexion toutes les 5 secondes, sans rien faire entendre. Dès que le flux revient, le stream reprend l'antenne, et l'incident `reprise du flux` donne la durée de la panne.
- **Fin de l'événement pendant la panne** : la reconnexion est abandonnée, et la diffusion continue normalement.
- **Métadonnées** : l'historique note l'artiste et le titre du stream en base, jamais ceux qu'annonce le flux.
- **Entrée audio** : le stream d'une entrée audio joue ce qui arrive sur l'entrée, un studio par exemple, jusqu'à la fin de son événement ; une entrée débranchée est un flux tombé. L'onglet Antenne montre son VU-mètre, en cours ou prochain.

Un **événement de secours** est un événement de priorité `secours` : il n'a ni début, ni fin, ni jours, et ne passe à l'antenne qu'à la place d'un stream tombé, ou à la fin de la liste d'une émission qui y bascule ([Fiche d'un événement](grille.md#fiche-dun-événement)). Chaque stream désigne le sien dans [sa fiche](sonores.md#fiche-dun-sonore) ; l'événement qui joue le stream peut en choisir un autre, **Secours d'un stream tombé**, qui l'emporte.

## Page publique et masquage

La diffusion publie une **page publique**, pour le site de la radio : le sonore à l'antenne et les 20 précédents, avec l'heure. L'artiste et le titre d'un passage peuvent y être **masqués**, par exemple pour une publicité ou un habillage :

- le choix se fait à cinq niveaux, dans cet ordre : l'événement, la séquence, la banque, le sonore, puis le réglage général de la radio. C'est le premier niveau renseigné qui décide : un événement qui dit « afficher » l'emporte sur un sonore qui dit « masquer » ;
- masqués, l'artiste et le titre laissent la place au premier **nom public** renseigné : celui de l'événement, puis de la séquence, puis de la banque ; s'il n'y en a aucun, au texte public de la radio ;
- affichés, ils peuvent se mettre en forme : un nom public qui cite `{artiste}` ou `{titre}`, comme `♪ {artiste} - {titre} - Ma Radio`, est un **format** ;
- l'interface, réservée à l'équipe, affiche toujours tout.

**Le premier format qui convient sert** : celui de l'événement, puis de la séquence, puis de la banque, puis le **format des sonores**, le même pour tous, que règle la fenêtre du plugin « Titrage public », menu **Plugins**. Il convient quand le sonore a tout ce qu'il cite : pour un jingle sans artiste, `♪ {artiste} - {titre}` est laissé, et c'est le titre seul qui s'affiche. Un format ne sert jamais quand l'artiste et le titre sont masqués. Il vaut aussi pour les streams et les envois.

L'onglet Antenne montre le texte public du sonore en cours, tel que la page publique l'affiche.

Dans les fiches, le nom public et le choix **Artiste et titre** ne se montrent qu'avec le plugin [Titrage public](../../../plugins/public_title/doc/titrage-public.md) ; ce qui y a été réglé reste appliqué sans lui.

## Piloter la diffusion

Le menu **Diffusion** démarre et arrête la diffusion, sans terminal. Pour la redémarrer, l'arrêter puis la démarrer. Seuls les **Paramètres du service…** la redémarrent d'eux-mêmes, à leur validation ([Paramètres du service](prise-en-main.md#paramètres-du-service)). Il ne montre que l'entrée qui sert, **Démarrer la diffusion** ou **Arrêter la diffusion**, selon l'état de la diffusion, relu à chaque ouverture du menu. Dans ce menu comme dans les clics droits de l'onglet Antenne, chaque entrée qui pilote ou modifie l'antenne porte son icône : un triangle pour démarrer, un carré pour arrêter, et une icône pour recommencer, sauter, insérer ou couper. Tant que la diffusion ne tourne pas, la dernière ligne de la fenêtre affiche **🔇 Diffusion arrêtée**.

![Le menu Diffusion : démarrer, arrêter, puis les interruptions](../captures/menu-diffusion.png)

**Sur un poste installé pour l'antenne**, la diffusion tourne comme un service du poste :

| État de la diffusion | Entrée du menu |
| --- | --- |
| Arrêtée | Démarrer la diffusion |
| En marche | Arrêter la diffusion |
| En échec (elle a planté trop souvent) | Démarrer la diffusion |

Chaque entrée demande le mot de passe d'un administrateur du poste. La barre d'état dit ensuite ce qu'il en est : `Diffusion démarrée.`, `Diffusion arrêtée.`, ou l'échec et sa raison, par exemple quand le mot de passe est refusé.

**Le poste d'antenne ne s'éteint pas par mégarde** : l'éteindre, le redémarrer ou le mettre en veille, depuis le menu du bureau comme depuis l'écran de connexion, demande aussi le mot de passe d'un administrateur. Depuis l'écran de connexion, qui ne sait pas le demander, ce n'est pas possible : ouvrir une session d'abord. Un appui bref sur le bouton d'alimentation, une touche de veille, la fermeture du capot ou Ctrl+Alt+Suppr ne coupent plus l'antenne ; seul un appui long sur le bouton d'alimentation éteint le poste, de force, en cas de blocage.

Après **Démarrer la diffusion**, la barre d'état dit `Démarrage de la diffusion…` pendant quelques secondes, le temps de voir si la diffusion tient. Si elle s'arrête aussitôt, une alerte **Diffusion non démarrée** le dit, avec son code et ce qu'il veut dire, et, en détails, les dernières lignes du journal du service. Le code 2, une configuration invalide, se voit surtout après une mise à jour de MachinCast : l'administrateur du poste relance l'installation, qui met le service à jour. Le code 1 : base de données injoignable, sortie audio indisponible, ou une autre diffusion déjà en cours. Dans tous les cas, l'administrateur en trouve plus dans le [journal du service](../administration/commandes.md#suivre-le-journal--machin-logs).

**Sur un poste d'essai**, sans ce service, la barre d'état affiche en permanence `Installation non définitive : diffusion sans service`, l'onglet s'appelle **🟩 Antenne** au lieu de **🟥 Antenne**, et le menu pilote une **diffusion d'essai**, qui joue bel et bien à l'antenne :

| Entrée | Ce qu'elle fait |
| --- | --- |
| Démarrer la diffusion d'essai | Ouvre la diffusion dans une fenêtre de terminal, qui en montre le journal. Fermer l'interface ne l'arrête pas. |
| Arrêter la diffusion d'essai | L'arrête proprement : le passage en cours se termine. La barre d'état annonce `Diffusion d'essai arrêtée.` |

## Interrompre l'antenne

Le menu **Diffusion** propose aussi, après un trait, de corriger ce qui passe, sans attendre, dans quatre sous-menus : **Recommencer**, **Sauter**, **Insérer après ce sonore** et **Couper**, puis **Régénérer les prochains titres** : le prochain sonore et les sonores à venir sont tirés de nouveau, sans arrêter le sonore en cours, même si rien n'a changé dans la grille ; utile après avoir modifié un événement ou une séquence, ou pour des titres tirés au hasard qui ne plaisent pas. Le **clic droit sur le sonore en cours** et sur le **prochain sonore**, sur l'onglet Antenne, proposent les quatre sous-menus :

| Entrée | Effet |
| --- | --- |
| Recommencer › ce sonore | Pour un début raté : le sonore en cours repart de son début, dans un nouveau passage ; la séquence et les sonores à venir continuent après lui. Inactive sur un stream, qui n'a pas de début. |
| Recommencer › cette séquence | La séquence à l'antenne repart de son premier sonore jouable, puis continue jusqu'au bout. Inactive hors d'une séquence. |
| Recommencer › cet événement | L'événement à l'antenne repart du premier élément de sa liste, même le fil musical ; une émission qui prête son nom au fil musical le reprend, rejoue sa liste, puis le prête de nouveau. Une séquence en cours est abandonnée. |
| Sauter › au sonore suivant | Le sonore en cours est coupé, et le prochain sonore annoncé sur l'onglet Antenne passe aussitôt ; les sonores à venir avancent d'un cran. |
| Sauter › après cette séquence | Le sonore en cours est coupé, et le reste de sa séquence n'est pas joué : le sonore prévu après la séquence passe aussitôt, et les sonores à venir qui le suivent sont gardés. |
| Insérer après ce sonore › une séquence | Choisie dans la liste des séquences, elle passe en entier après le sonore en cours, qui n'est pas coupé ; puis la liste de l'événement reprend. Une séquence de l'événement en cours ne reprend pas après l'insertion : la liste repart de l'élément qui la suit. |
| Insérer après ce sonore › un sonore d'une banque | Choisie dans la liste des banques, elle fournit un sonore, selon son mode, qui passe après le sonore en cours ; puis la liste de l'événement reprend. |
| Couper › cet événement par un fil musical | Le sonore en cours est coupé, et le fil musical prend aussitôt l'antenne, jusqu'à la fin prévue de l'événement coupé : un spécial et l'émission qu'il recouvre laissent tous les deux la place. Inactive dans le fil musical, sauf quand il joue au nom d'une émission : elle coupe alors cette émission, et le fil musical reprend sous son propre nom. |
| Couper › par un secours | Comme la coupure par le fil musical, mais c'est un **événement de secours** qui joue sa liste, jusqu'à la fin prévue de l'événement coupé ; dans le fil musical, jusqu'au début de l'événement suivant. Inactive sans événement de secours. Avec plusieurs secours, un sous-menu les nomme. Si le secours n'a plus rien à jouer, le fil musical reprend. |

- Chaque entrée n'est active que si son élément est à l'antenne ; son infobulle le nomme, ou dit pourquoi elle est inactive (« Rien à l'antenne », « Aucune séquence à l'antenne », « Le fil musical est déjà à l'antenne »).
- La demande part **aussitôt, sans question** : l'antenne n'attend pas. La barre d'état l'annonce, par exemple `Saut au sonore suivant demandé.` Une insertion est notée dans le log : `insertion manuelle`, `de la séquence « Annonce » après le sonore « … »`.
- Le sonore coupé s'éteint pendant le crossfade de fin par défaut des [paramètres du service](prise-en-main.md#page-ajustements-de-sonores), et le suivant monte pendant le crossfade de début par défaut ; sans crossfade par défaut, la coupure est nette, quels que soient les crossfades du sonore. Son passage se termine sans incident, et le log note `interruption manuelle`.
- Un événement coupé par le fil musical, par le secours ou par un feed ne revient pas avant sa prochaine diffusion, sauf si la diffusion redémarre entre-temps.
- **Couper par un feed** : dans l'onglet **Feeds**, le clic droit sur un feed propose **Pré-écoute…** de son stream, et **Couper l'événement par ce feed**, ou, dans le fil musical, **Couper le fil musical par ce feed**. Le stream qui suit le feed passe aussitôt, jusqu'à la fin prévue de l'événement coupé, ou jusqu'au début de l'événement suivant ; s'il tombe, le fil musical prend le relais, sans retenter le feed. L'entrée est inactive sans stream actif qui suive le feed. La barre d'état l'annonce : `Coupure par le feed « Studio mobile » demandée.`
- Chaque coupure est notée dans le log, comme les autres interruptions : `interruption manuelle`, `de l'événement « Matinale » par le secours « Attente »`.
- Si le sonore annoncé n'est plus jouable, la diffusion en choisit un autre, et recalcule les sonores à venir.

### Depuis le prochain sonore

Sur l'onglet Antenne, le **clic droit sur le cadre du prochain sonore** propose :

| Entrée | Effet |
| --- | --- |
| Pré-écoute… | Ouvre le prochain sonore dans la [pré-écoute](sonores.md#pré-écoute), au casque. |
| Sauter à ce sonore | Comme « Sauter › au sonore suivant » : le sonore en cours s'arrête, et le prochain sonore passe aussitôt. |
| Recommencer, Sauter, Insérer après ce sonore, Couper | Les mêmes sous-menus que dans le menu **Diffusion**, actifs selon ce qui est à l'antenne |
| Avancer « Journal », prévu le mercredi 21 octobre à 12:00 | L'événement suivant de la grille commence aussitôt, avant son heure, et passe jusqu'à sa fin prévue, comme s'il avait commencé plus tôt : le sonore en cours s'arrête, et sa liste commence. À son heure prévue, rien ne change. |

- L'événement suivant est le prochain qui prendra l'antenne d'après la grille, dans les sept jours : une émission, un spécial, ou un fil musical daté. Il passe au-dessus de tout, même d'un spécial en cours. Une émission qui a une fin reprend sa liste depuis le début quand elle l'a jouée en entier, jusqu'à sa fin.
- Sans événement suivant dans les sept jours, l'entrée est inactive. Pendant un blanc, l'événement suivant s'avance quand même ; il n'y a alors rien à sauter.
- Comme pour les autres interruptions, la demande part aussitôt, sans question, et la barre d'état l'annonce : `Avance de l'événement « Journal » demandée.` Si la grille a changé entre-temps et qu'un autre événement est devenu le suivant, la diffusion ignore la demande : rien ne change à l'antenne.
- Une avance n'est retenue que par la diffusion en cours : si elle redémarre, la grille reprend telle qu'elle est prévue.

## Historique et incidents

Chaque passage à l'antenne est noté dans l'**historique**, l'airplay : son début, sa fin, la durée diffusée, l'artiste et le titre **tels qu'ils étaient au moment du passage**, l'événement, la séquence et la banque, et s'il s'est déroulé sans incident. Un sonore coupé net par un événement, ou interrompu à la main, n'est pas un incident. L'onglet Antenne en montre les 10 derniers passages, sous les sonores à venir et celui à l'antenne, l'[onglet Airplay](prise-en-main.md#onglet-airplay) les dernières heures, réglables et exportables, et la fiche d'un sonore ses 50 derniers passages.

La diffusion tient aussi un **log** de ce qu'elle fait. L'onglet **Incidents** en montre les alertes et les incidents, du plus récent au plus ancien : horaire, niveau, nature, message, et le sonore, la banque et l'événement concernés. L'indexation, la maintenance et la purge de la base y notent aussi une fin en erreur, et un `plantage probable` quand leur lancement précédent n'est pas allé au bout : c'est à signaler à l'administrateur du poste.

![L'onglet Incidents : un fichier introuvable, un événement terminé plus tôt, un blanc](../captures/incidents.png)

Pour ne pas avoir à le surveiller, le plugin Push envoie un e-mail [à chaque incident](../../../plugins/push/doc/push.md#être-prévenu-dun-incident), ou [leur bilan chaque jour](../../../plugins/push/doc/push.md#recevoir-le-bilan-du-jour).

- **Montrer aussi les informations** ajoute les opérations normales : démarrages, débuts et fins d'événements, interruptions manuelles…
- **Filtre** : comme dans les listes, sans tenir compte des majuscules ni des accents. Le clic droit sur une cellule ne montre qu'un niveau, une nature, un message, une banque ou un événement, ou le cache ([Filtrer un tableau](listes.md#filtrer-un-tableau)) ; il choisit alors dans tout le log, et non dans les seules entrées déjà lues.
- **Double-clic** sur le sonore, la banque ou l'événement d'une ligne : sa fiche.
- L'écran se relit à l'ouverture de son onglet, et une nouvelle entrée s'y ajoute seule, en tête, en quelques secondes ; seules les 500 entrées les plus récentes sont lues à l'ouverture.

| Nature | Niveau | Quand |
| --- | --- | --- |
| `démarrage`, `arrêt`, `fin` | info | La diffusion démarre, ou s'arrête ; de même pour l'indexation, la maintenance et la purge. Une `fin` en erreur est un incident. |
| `début d'événement`, `fin d'événement` | info | Un événement prend l'antenne, ou la laisse : « « Journal », émission, de 20:00 à 20:30 ». |
| `début de séquence`, `fin de séquence` | info | De même pour une séquence : « « Pub », dans « Continue » ». |
| `coupure nette` | info | Un événement commence et coupe le sonore en cours. |
| `interruption manuelle` | info | Le sonore, la séquence ou l'événement a été interrompu depuis l'interface, ou depuis le [cartouchier](../../../plugins/cartwall/doc/cartouchier.md) de l'intranet. |
| `insertion manuelle` | info | Une séquence, un sonore ou le sonore d'une banque a été inséré après celui qui jouait. |
| `événement avancé` | info | L'événement suivant a été avancé depuis l'interface : « de l'événement « Journal », prévu le 21/10/2026 à 12:00 ». |
| `élément sauté` | info | Un élément rappelle la banque « ne pas répéter » qui vient de passer. |
| `sonore activé` | info | La date de début d'un sonore `programmé` est venue : il devient `actif`. |
| `sonore expiré` | info | Un sonore a atteint son maximum de lectures ou la fin de sa période. |
| `analyse du prochain sonore` | info | Le prochain sonore n'a jamais été vérifié en entier : il l'est en arrière-plan, avant de passer. |
| `reconnexion abandonnée` | info | L'événement d'un stream tombé n'est plus à l'antenne, ou un autre stream, comme son secours, est tombé à son tour. |
| `interruption manuelle ignorée`, `avance ignorée`, `insertion ignorée` | alerte | Une demande du cartouchier n'a pas pu être suivie ; le message dit pourquoi, comme « aucune séquence à l'antenne ». |
| `blanc` | alerte | Rien à diffuser : un blanc à l'antenne. |
| `adresse de flux sans son` | alerte | Une adresse d'un feed ne donne pas de son ; son [adresse de secours](sonores.md#feeds) suivante est essayée. |
| `événement terminé plus tôt` | alerte | Une émission n'a plus rien de jouable une fois la banque « ne pas répéter » sautée. |
| `fichier modifié` | alerte | Le fichier a changé depuis sa dernière vérification ; il est quand même joué, et sera revérifié. |
| `analyse impossible` | alerte | La vérification du prochain sonore n'a pas pu être lancée ; il est joué quand même. |
| `sortie inaccessible` | alerte | La page publique, la playlist ou le fichier de l'historique ne peut pas être écrit. |
| `socket d'état indisponible` | alerte | L'onglet Antenne ne peut pas suivre la diffusion, qui continue sans lui. |
| `fichier illisible` | alerte | Sur le poste d'antenne, le service de diffusion n'a pas le droit de lire le fichier ; il n'est pas joué ([Ajouter un sonore](sonores.md#ajouter-un-sonore)). |
| `fichier introuvable` | incident | Le fichier a disparu ; il n'est pas joué. |
| `lecture bloquée` | incident | La lecture d'un fichier n'a pas démarré au bout de 10 secondes, même relancée ; le sonore suivant le remplace ([Enchaînements](#enchaînements)). |
| `lecture interrompue` | incident | La lecture d'un fichier s'est arrêtée sur une erreur. |
| `blanc dans un sonore` | incident | Le sonore en cours ne donne plus de son ([Blanc dans un sonore](#blanc-dans-un-sonore)) ; le message dit où, dans le fichier, et à quel niveau. |
| `blanc entendu à l'antenne` | incident | La carte de l'antenne n'a rien donné pendant qu'un sonore jouait ([Blanc entendu à l'antenne](#blanc-entendu-à-lantenne)). |
| `retour du son à l'antenne` | info | Le son est revenu après ce blanc ; le message en donne la durée. |
| `flux tombé` | incident | Le flux d'un stream ne répond plus. |
| `reprise du flux` | incident | Le flux, tombé ou en blanc, est revenu ; le message donne la durée de la panne. |
| `player interrompu` | incident | La diffusion s'était arrêtée d'un coup, par une coupure de courant par exemple : le passage en cours est fermé à son redémarrage. |
| `plantage probable` | incident | Un programme de MachinCast n'était pas allé au bout de son lancement précédent : le signaler à l'administrateur. |

Les plugins ajoutent les leurs, que décrivent leurs guides : `push failed`, un envoi à un partenaire qui échoue ([Push](../../../plugins/push/doc/push.md)) ; `stream failed`, un relais qui ne répond pas ([Diffusion en stream](../../../plugins/streaming/doc/stream.md)) ; `niveau ajusté`, un ajustement ramené sous le plafond ([Normalisation du niveau](../../../plugins/loudness_normalization/doc/normalisation.md)).

L'historique et le log ne sont jamais modifiés : la diffusion ne peut qu'y ajouter des lignes. Seule la purge quotidienne en efface ce qui dépasse la durée de péremption, 60 jours par défaut ([Paramètres du service](prise-en-main.md#page-tâches), page **Tâches**).
