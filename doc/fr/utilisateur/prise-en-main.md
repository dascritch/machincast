# Prendre en main l'interface

[Guide de l'antenne](README.md) › Prendre en main l'interface

- [La fenêtre](#la-fenêtre)
- [Les premiers pas](#les-premiers-pas)
- [Écrans vides](#écrans-vides)
- [Connexions à distance](#connexions-à-distance)
- [Antenne](#antenne)
	- [VU-mètre de l'antenne](#vu-mètre-de-lantenne)
- [Onglet Airplay](#onglet-airplay)
- [Passer d'un onglet à l'autre](#passer-dun-onglet-à-lautre)
- [Menus](#menus)
- [Rafraîchir les onglets](#rafraîchir-les-onglets)
- [Rechercher](#rechercher)
- [Préférences](#préférences)
	- [Préférences de l'interface](#préférences-de-linterface)
	- [Paramètres du service](#paramètres-du-service)
	- [Page Ajustements de sonores](#page-ajustements-de-sonores)
	- [Page Audio](#page-audio)
	- [Page Tâches](#page-tâches)
	- [Page Intranet](#page-intranet)
	- [Page Préférences locales](#page-préférences-locales)
	- [Page Plugins](#page-plugins)
- [Fiches](#fiches)
- [Textes saisis](#textes-saisis)

## La fenêtre

**Pour l'ouvrir**, choisir **MachinCast** dans le menu des applications, rubrique Multimédia, ou double-cliquer sur son icône, le panneau orange au casque des équipes techniques, sur le bureau quand l'installation l'y a déposée. Aucun terminal n'est nécessaire. Déjà ouverte sur cet écran, sa fenêtre revient au premier plan, ou clignote dans la barre des tâches, au lieu de s'ouvrir une deuxième fois ; la case **Instance unique de l'interface** des [préférences](#préférences-de-linterface) le règle.

<img src="../../../src/machincast/interface/machincast.png" width="64" height="64" alt="Icône de MachinCast : un panneau de chantier orange en losange, avec un casque audio noir et les lettres AMR">

**Machin interface** s'ouvre sur une fenêtre à onglets, un par écran. Au lancement : **Antenne**, **Calendrier** (la grille d'antenne, seulement si un événement est borné dans le temps), **Événements**, **Séquences**, **Banques** et **Incidents**. Les listes des **Sonores** et des **Feeds** s'ouvrent à la demande, par le menu **Affichage** : « Ouvrir l'onglet Sonores » et « Ouvrir l'onglet Feeds » ; « Ouvrir l'onglet Grille horaire » ouvre ou ramène le calendrier au premier plan. **Un onglet s'ouvre à droite de celui où l'on est** : une fiche à droite de sa liste, la recherche ou une liste à la demande à droite de l'onglet ouvert. Comme dans Firefox, plusieurs fiches ouvertes depuis une même liste se suivent dans l'ordre où on les a ouvertes ; un onglet déjà ouvert revient au premier plan, sans changer de place. **Les onglets se déplacent à la souris**, en les faisant glisser dans la barre, sauf l'onglet **Antenne**, qui reste le premier ; les raccourcis <kbd>Maj</kbd>+<kbd>F1</kbd> à <kbd>Maj</kbd>+<kbd>F12</kbd> et le menu **Onglets** suivent le nouvel ordre. Les onglets ouverts à la demande, et ceux des fiches, se ferment par leur croix ; une liste fermée puis rouverte retrouve son filtre et son tri. **Les onglets ouverts sont retenus** : en relançant l'interface, on retrouve ceux qu'on avait laissés, dans leur ordre, fiches et onglets déplacés compris, et l'onglet qui était devant. La fiche d'un élément supprimé depuis, ou une nouvelle fiche jamais enregistrée, ne revient pas. Chaque compte du poste retrouve les siens.

**Retour à l'onglet où l'on était** : fermer l'onglet ouvert, ou enregistrer une fiche qui se ferme, ramène à l'onglet montré juste avant, la liste ou le calendrier d'où la fiche a été ouverte par exemple.

**Lignes alternées** : dans chaque tableau et chaque liste, une ligne sur deux a un fond un peu plus foncé (un peu plus clair en thème sombre), pour suivre une ligne d'un bout à l'autre. L'écart entre les deux fonds reste discret, et le texte garde sur l'un comme sur l'autre le contraste demandé par le RGAA.

**Style du bureau** : sous KDE, MachinCast se dessine comme les autres applications du bureau, dans le style, les couleurs et la police choisis dans la configuration du système : les menus, les boutons et les lignes des tableaux y réagissent de même au survol de la souris. Sous un autre bureau, il garde un style neutre.

**Icônes** : une même icône désigne partout un même genre, dans les onglets, le menu **Affichage**, la recherche, les relations d'un sonore et les boutons **Fiche…** de l'onglet Antenne. Elles prennent la couleur du texte, en thème clair comme en thème sombre.

| Icône | Genre |
| --- | --- |
| une croche | Sonore |
| une feuille et sa liste à puces | Séquence |
| un dossier | Banque |
| une montre | Événement |
| un calendrier | Grille horaire (onglet « Calendrier ») |
| une boule de divination | Simulation |
| deux courbes qui se croisent | Enchaînements |

**Sans base de données**, l'interface ne peut rien montrer : une fenêtre d'erreur, « MachinCast : base de données injoignable », l'explique, et son bouton « Ouvrir INSTALL.fr.md » mène à la section [En cas de problème](../../../INSTALL.fr.md#en-cas-de-problème), pour l'administrateur du poste.

**Si la base s'arrête pendant que l'interface est ouverte**, un cadre rouge, « Base de données inaccessible. », s'affiche au-dessus des onglets, et tout ce qui a besoin de la base est grisé, champs, boutons et menus :

- on passe toujours d'un onglet ouvert à l'autre, et chacun garde ce qu'il montrait. Une fiche en cours de modification garde sa saisie, à enregistrer une fois la base revenue ;
- l'onglet Antenne suit la diffusion tant qu'elle continue ;
- l'interface cherche la base toutes les 2 secondes. Dès qu'elle la retrouve, le cadre rouge disparaît, la barre d'état annonce « Base de données retrouvée. », et l'onglet affiché se relit : rien à fermer ni à rouvrir ;
- un enregistrement que la panne a interrompu n'est pas refait : la fiche dit « Enregistrement impossible : … », et il suffit de cliquer de nouveau sur **Enregistrer** une fois la base revenue.

## Les premiers pas

Sur une installation neuve, l'assistant de prise en main, **Machin prepare**, s'ouvre à la fin de l'installation : une application à part, qui demande la langue, le nom de la radio et le cas d'usage, crée les banques et le fil musical du cas choisi, et propose les plugins et les cartes son.
Elle est décrite dans la [prise en main d'une installation](../administration/commandes.md#prise-en-main-dune-installation--machin-prepare), qui dit aussi comment reprendre une installation sauvegardée.

Au lancement de l'interface, si aucun fil musical n'existe, elle en crée un, permanent et vide, et le dit dans la barre d'état.
Elle en recrée aussi un après la suppression ou l'enregistrement d'un événement, s'il n'en reste aucun.

## Écrans vides

Tant qu'aucun élément d'un genre n'existe, son onglet explique à quoi il sert, au lieu d'un tableau vide.
Le texte et les boutons sont au milieu de l'onglet ; chaque bouton crée le premier élément, dans une fiche que l'on enregistre ou non.

| Onglet | Ce qu'il propose |
| --- | --- |
| Antenne, sans aucun événement | ➕ Créer un premier événement pour la programmation continue (un fil musical) ; ➕ Créer une banque de sonores. |
| Événements, sans aucun | ➕ La programmation continue (un fil musical) ; ➕ Une émission régulière (la prochaine heure pleine, chaque semaine ce jour-là) ; ➕ Un événement vierge. |
| Banques, sans aucune | ➕ Créer une banque. |
| Séquences, sans aucune | ➕ Créer une séquence. |
| Feeds, sans aucun | ➕ Créer un feed. |

Ils disparaissent dès que le genre a un élément, à la relecture de l'onglet (<kbd>F5</kbd>) ; un filtre qui ne trouve rien garde le tableau.
Le lancement recrée un fil musical s'il n'en existe aucun : ces écrans se voient donc surtout sur les genres autres que le fil musical.

L'onglet **Calendrier** n'existe qu'une fois un événement créé avec un début ou une fin.
Avant, **Affichage** › **Ouvrir l'onglet Grille horaire** l'ouvre, avec ce message : « Bienvenue dans la grille horaire de vos événements. Cliquez un horaire pour créer un événement. »

## Connexions à distance

Quand l'[intranet](intranet.md) est allumé, quelqu'un qui s'y connecte d'un autre poste doit être validé au studio : un **bandeau orange** s'affiche au-dessus des onglets, avec son nom de compte, l'adresse et le navigateur de son poste, et l'heure limite. Si vous attendiez cette connexion, **Accepter** montre un **code à 6 chiffres** : donnez-le-lui, par téléphone par exemple, il le saisit sur son poste. Si la première connexion est réglée sur **Validation au pupitre**, sans code, **Accepter** suffit : son navigateur entre de lui-même dans les secondes qui suivent. Un navigateur validé est retenu : ses connexions suivantes ne passent plus par le studio, sauf si le second facteur est la **Validation au pupitre**. Sinon, **Refuser** la ferme. Le bandeau disparaît dès que la connexion est validée, refusée ou trop vieille.

## Antenne

L'onglet **Antenne** montre en un coup d'œil ce qui passe et ce qui va passer.

- **Le témoin de son titre** dit si la diffusion est installée pour de bon : **🟩 Antenne** tant que le service de diffusion n'est pas installé (un [poste d'essai](antenne.md#piloter-la-diffusion)), **🟥 Antenne** dès qu'il l'est, que la diffusion tourne ou non.
- **La couleur de l'état de la diffusion** dit, d'un coup d'œil, si l'on est à l'antenne pour de bon ou en essai : un liseré permanent **rouge** quand le service de diffusion est installé, **vert** sur un poste d'essai. `En diffusion` prend aussi ce fond, avec un texte blanc ou noir, le plus lisible des deux.
- **Le titre de la fenêtre**, dans la barre des tâches du bureau, dit « MachinCast », puis 🟥 ou 🟩 tant que la diffusion tourne, même pendant un blanc à l'antenne, ou ⛶ quand elle est à l'arrêt, et enfin le nom de la radio, le texte public de la configuration ; par exemple « MachinCast 🟥 Radio FMR ».
- **🔇 Diffusion arrêtée**, en permanence à droite de la dernière ligne de la fenêtre, tant que la diffusion ne tourne pas : rien ne part à l'antenne. Il disparaît dès qu'elle reprend.

![L'onglet Antenne : l'heure, le texte public, l'état de la diffusion, l'événement à l'antenne, le sonore en cours et le prochain, le VU-mètre, les sonores à venir et l'historique](../captures/accueil.png)

- **En haut** : l'heure du poste, à la seconde (la date est dans son infobulle) ; le **texte public** du sonore en cours, tel que l'affiche la page publique de la radio (`—` sans texte, par exemple pour un sonore masqué) ; et l'état de la diffusion : `En diffusion`, `Blanc à l'antenne` (rien à diffuser) ou `À l'arrêt`.
- **Événement à l'antenne** : son nom et ses heures, « de 20:00 à 22:00 », « depuis 19:00 » pour une occurrence sans fin, ou « permanent » pour un fil musical.
- **Sonore en cours**, à gauche : l'artiste et le titre, l'événement qui le joue (« Continue, au nom de « Matinale » » quand le fil musical joue au nom d'une émission, [Fin de la liste](grille.md#fiche-dun-événement)), la séquence et la banque d'où il vient (`—` s'il n'en vient pas), l'horaire (début, fin prévue et durée, « 20:00:00 → 20:03:34 (3:34) »), et, pour un fichier, à droite de cette ligne, sous les boutons à icônes, le gain que le plugin de normalisation du niveau lui applique s'il n'est pas nul, « Gain +2,3 dB », et, pour un stream, son adresse. Pour un fichier, sa **frise**, en tête, au-dessus du titre, à la hauteur de celle du prochain sonore : la forme d'onde, ses silences hachurés et ses fondus, tels que l'antenne les joue, règles de sa banque comprises, la tête de lecture, et les curseurs de la pré-écoute, en lecture seule : les grands crochets rouges du début et de la fin joués, et la fin du fade-in et le début du fade-out ; au milieu, le temps qui reste, « reste 3:05 », dans un cartouche, ses chiffres dans la police des horloges. C'est la frise de la [pré-écoute](sonores.md#frise-dun-fichier), qui ne fait ici que se regarder : un clic n'y déplace rien. Un stream n'a pas de frise : le même cartouche dit le temps qui lui reste, s'il est connu.
- **Prochain sonore**, à droite : les mêmes informations, avec l'horaire prévu et, pour un fichier, sa frise sans tête de lecture ; les dernières secondes avant son début, 10 par défaut, un cartouche en fait le décompte, « début dans 0:08 », au milieu de sa frise, ou seul pour un stream (réglable dans les [préférences](#préférences-de-linterface)) ; et **Sain** : `oui` si son fichier est présent, actif, lisible, et que sa dernière lecture s'est passée sans incident ; `non` sinon. Sur la ligne **Sain**, **Pré-écoute** l'ouvre dans la [pré-écoute](sonores.md#pré-écoute), comme un clic sur sa frise ; pour un stream, **Tester la connexion du flux** dit dessous si du son arrive, de quel type et à quel débit. Le prochain sonore annoncé est bien celui qui passera, même tiré au hasard : il ne change que si un événement coupe la diffusion, si son événement est fini, ou s'il est désactivé ou expiré entre-temps. Le clic droit sur son cadre propose sa pré-écoute, d'y sauter aussitôt, ou d'avancer l'événement suivant ([Depuis le prochain sonore](antenne.md#depuis-le-prochain-sonore)), puis son emplacement.
- **Pendant un fondu** : le sonore qui finit reste à gauche, et celui qui commence joue déjà à droite, avec sa tête de lecture ; il ne passe à gauche qu'une fois le fondu fini.
- **Coupure annoncée** : quand un événement commencera pendant le sonore en cours, il le coupera net. L'horaire finit alors à la coupure et nomme l'événement, « 20:00:00 → 20:02:00 (coupé par « Journal », sur 3:34) », le temps qui reste dit « reste 1:30 avant « Journal » », et le prochain sonore est celui que jouera cet événement.
- **Stream** : il passe jusqu'à la fin de son événement ; son horaire est « 19:00:00 → 20:00:00 (fin de l'événement) », avec le temps qui lui reste, et le prochain sonore est celui qui reprendra l'antenne à cette fin. Sans fin d'événement, son horaire est « 20:00:00, durée inconnue ». Il n'est pas testé à l'avance : `non testé`.
- **Emplacement** : celui d'un fichier n'est pas montré. Le clic droit sur le sonore en cours propose d'abord les sous-menus **Recommencer**, **Sauter**, **Insérer après ce sonore** et **Couper** ([Interrompre l'antenne](antenne.md#interrompre-lantenne)). Le clic droit sur le sonore en cours ou le prochain propose **Copier l'emplacement**, le chemin du fichier, à coller ailleurs, et **Ouvrir le dossier**, qui le montre dans le navigateur de fichiers. L'adresse d'un stream reste montrée, puisqu'elle compte quand le flux tombe : une longue adresse ne déborde pas, sa fin reste visible, et son infobulle la donne en entier ; le clic droit propose **Copier l'URL du feed**. Sous l'adresse du stream d'un feed en cours, **Mémoire tampon** montre ce qu'elle contient, « 1,2 s sur 2 s » : une barre qui se vide annonce un flux qui peine. Pour le stream d'une [entrée audio](sonores.md#feeds), en cours ou prochain, **Entrée** montre à la place le VU-mètre de l'entrée : un studio qui envoie du son se voit d'un coup d'œil ; une entrée introuvable le dit. **Tester le flux** ne s'y propose pas.
- **Boutons Fiche…** : à droite du titre, de l'événement, de la séquence et de la banque, ils ouvrent la fiche de l'élément ; grisés, ils ne mènent à rien, comme celui de la séquence d'un sonore qui n'en vient pas.
- **Témoins** : le titre **Sonore en cours** commence par 🟥 quand la diffusion le joue, ⛶ sinon ; **Prochain sonore**, par 🟥 quand il a déjà commencé, en fondu sous le sonore en cours, ⛶ sinon ; la colonne **Antenne**, par le témoin du titre de la fenêtre : ⛶ sans diffusion, 🟩 en diffusion sans le service installé, 🟥 avec lui.
- **Sonores : les 5 prochains, à l'antenne, et les 10 derniers** : un seul tableau, dans l'ordre du temps, le plus vieux en bas. De haut en bas : les 5 prochains sonores, le plus lointain en haut, jusqu'au prochain sonore annoncé ; le sonore à l'antenne, ou les deux pendant un fondu, ses cases **Début**, **Fin**, **Durée** et **Incident** en blanc sur rouge, de **Artiste** à **Banque** en couleurs inversées ; puis les 10 derniers passés, du plus récent au plus ancien. Le tableau ne se trie pas : l'ordre du temps est le seul. Les colonnes : début et fin (prévus pour un sonore à venir, `en cours` pour celui à l'antenne), durée, artiste, titre, événement, séquence, banque, nom public diffusé (ce que les auditeurs lisent, ou liront, du sonore, masquage appliqué ; l'événement qui prêtera son nom au fil musical le donne déjà à ses 5 sonores annoncés), et dans la colonne « Incident », `oui` pour un passage qui en a eu un, `pas sain` pour un sonore à venir dont le fichier a posé problème. Comme le prochain, les sonores à venir passeront dans cet ordre, même tirés au hasard ; la liste avance d'un cran à chaque sonore, et elle est recalculée quand quelque chose d'imprévu arrive : une [interruption](antenne.md#interrompre-lantenne), un événement ajouté ou modifié dans la grille, un sonore désactivé. Elle s'arrête avant un blanc, ou après un stream dont la fin n'est pas connue. Un double-clic sur une ligne ouvre la fiche du sonore, de l'événement, de la séquence ou de la banque cliqué ; un clic droit propose la [pré-écoute](sonores.md#pré-écoute) du sonore, puis son emplacement, tel qu'il était au passage, même pour un sonore supprimé depuis : **Copier l'emplacement** et **Ouvrir le dossier** pour un fichier, **Copier l'URL du feed** pour un stream. L'interface est réservée à l'équipe : l'artiste et le titre y sont toujours affichés, même masqués sur la page publique. Pour remonter plus loin, l'[onglet Airplay](#onglet-airplay).
  Le tableau se relit au début et à la fin de chaque sonore, à l'arrêt et au démarrage de la diffusion, et encore quelques secondes tant qu'un sonore fini y paraît à l'antenne ; il ne remonte jamais avant le dernier lancement de Machin player : un sonore d'avant un arrêt n'y paraît plus à l'antenne.
- **Séquence, événement et banque** ne se montrent, en colonnes, en lignes et dans les menus, que s'il y a de quoi distinguer : au moins une séquence, deux événements ou deux banques. Il en va de même dans les onglets Airplay, Incidents et Simulation.
- **Encart repliable** : un clic sur le titre « Sonores : les 5 prochains, à l'antenne, et les 10 derniers » replie l'encart, ou le déplie ; la flèche devant le titre le dit, vers la droite ou vers le bas. Replié, il le reste aux prochaines ouvertures de l'interface.

L'onglet Antenne suit la diffusion en direct. Quand elle s'arrête, il affiche `À l'arrêt`, et la retrouve tout seul dès qu'elle reprend. Il doit tourner sur le poste de la diffusion : avec le compte de MachinCast, ou, quand le service de diffusion est installé, un compte du groupe `machincast` ; sinon il ne la voit pas.

### VU-mètre de l'antenne

Entre les deux sonores, la colonne **Antenne** montre le son que MachinCast donne à la carte de l'antenne :

- **Saturation**, au-dessus : ce voyant s'allume, rouge, dès qu'une crête atteint -1 dB, et le reste 3 secondes. Il se cache dans les [préférences](#préférences-de-linterface), page **Audio**.
- **VU-mètre** : une barre par canal, « G » et « D », de -60 dB en bas à 0 dB en haut, séparées par l'échelle. La partie pleine est le niveau moyen ; la partie plus claire au-dessus, la crête du moment ; un trait garde la plus haute crête pendant 2 secondes. Vert, orange au-delà de -12 dB, rouge au-delà de -3 dB.
- **Blanc**, en dessous : ce voyant s'allume, orange, quand le son reste à -50 dB ou moins pendant 5 secondes : un blanc à l'antenne. Il s'éteint dès que le son revient.
- **Muet**, tout en bas, rouge : la carte de l'antenne est en sourdine. Rien n'en sort, même si le VU-mètre bouge : il écoute la carte avant sa sourdine et son niveau. La sourdine se lève dans **Fichier → Paramètres du service…**, page **Audio**. Si le niveau de la carte est sous 100 %, l'infobulle du VU-mètre le donne.
- **Écouter l'antenne** : un double-clic sur le VU-mètre, le bouton du casque, dans le cartouche **En diffusion**, absent quand la diffusion est à l'arrêt, **Diffusion → Moniteur de l'antenne**, ou <kbd>Alt</kbd>+<kbd>P</kbd>, ouvrent le **moniteur de l'antenne** et l'écoutent aussitôt ; pendant l'écoute, l'entrée et le bouton deviennent **Arrêter le moniteur de l'antenne**, et <kbd>Alt</kbd>+<kbd>P</kbd> l'arrête aussi. Le titre de la fenêtre, et sa ligne **Antenne**, donnent le texte public du sonore à l'antenne, et le suivent d'un sonore à l'autre. Le moniteur n'a ni lecture, ni pause, ni temps, ni **⇤ Début joué**, **Fin jouée ⇥** et **Écouter comme à l'antenne** : à la place de la frise d'un sonore, il dessine à la volée la forme d'onde du direct, sur les trente dernières secondes.

Le VU-mètre écoute le périphérique de l'antenne, quel que soit le programme qui y joue. Quand il ne peut pas, toute sa zone, voyants compris, se grise : sa raison s'affiche en infobulle, en passant la souris sur le VU-mètre. Quand elle demande d'agir (sortie ALSA, périphérique de l'antenne à renseigner, compte hors du groupe `machincast`), la barre d'état l'annonce aussi, une fois. La zone se dégrise d'elle-même dès que l'écoute revient.

| Infobulle | Ce qu'il faut faire |
| --- | --- |
| `Indisponible avec la sortie ALSA, qui n'a pas de port de monitoring.` | Rien : le poste utilise une sortie qui ne permet pas d'écouter l'antenne. L'administrateur peut passer à PipeWire ou PulseAudio. |
| `Indisponible : périphérique de l'antenne à renseigner.` | Choisir le périphérique de l'antenne dans **Fichier → Paramètres du service…**, page **Audio**. |
| `Indisponible : le port de monitoring ne donne plus rien depuis 3 secondes.` | Rien : le son du poste ne donne plus l'antenne au VU-mètre, souvent au retour d'une session verrouillée ou d'un écran éteint. Le VU-mètre ne garde pas ses derniers niveaux : il se vide, puis réessaie toutes les 5 secondes, et reprend tout seul. |
| `En pause : session verrouillée ou économiseur d'écran actif.` | Rien : personne ne regarde le VU-mètre pendant que l'écran est verrouillé ou éteint, alors il ne mesure plus rien. Il repart tout seul au déverrouillage. La diffusion, elle, continue normalement. |
| `Indisponible : le port de monitoring précédent ne s'est pas encore fermé.` | Rien : le son du poste tarde à répondre, souvent au retour d'une session verrouillée. Le VU-mètre attend qu'il réponde, réessaie toutes les 5 secondes, et reprend tout seul. |
| `Indisponible : le PipeWire du service de diffusion ne répond pas (…) ; …` | Sur le poste d'antenne, votre compte n'entend pas encore le service de diffusion : fermer la session, puis la rouvrir, après l'installation du service ; sinon, demander à l'administrateur d'ajouter votre compte au groupe `machincast`. |
| `Indisponible :` suivi d'une erreur | Le périphérique est débranché, ou le son du poste ne répond pas. Le VU-mètre réessaie toutes les 5 secondes. |

## Onglet Airplay

**Affichage → Ouvrir l'onglet Airplay** ouvre l'historique de diffusion dans un onglet à part, fermé au lancement de l'interface ; sa croix le ferme.

![L'onglet Airplay : le réglage des dernières heures et le bouton d'export en haut, puis les passages, du plus récent au plus ancien](../captures/onglet-airplay.png)

- **Dernières heures**, en haut : combien d'heures remonter, 12 par défaut, jusqu'à un mois. Le réglage est retenu pour les prochaines ouvertures.
- **Aujourd'hui**, à gauche des dernières heures : coché au départ. Décoché, il remplace les dernières heures par deux moments du passé, **Du** et **Au**, pour retrouver et exporter ce qui est passé à l'antenne, par exemple pour justifier d'une diffusion. Le début ne remonte pas plus loin que la durée de péremption ([Paramètres du service](#page-tâches), page **Tâches**), la fin va du début à maintenant. Le début et la fin de chaque passage s'affichent alors avec leur date et leur heure : `2026-10-16 18:00:00`.
- **La table** a les mêmes colonnes que l'airplay de l'onglet Antenne, et s'utilise de même : double-clic vers les fiches, clic droit pour la [pré-écoute](sonores.md#pré-écoute). Elle se met à jour à chaque nouveau sonore à l'antenne.
- **Filtrer…**, en haut : ne garde que les passages dont une colonne contient le texte tapé, sans tenir compte des majuscules ni des accents : « cafe » trouve « Café à minuit ». Le compte, à côté, dit combien de passages sont montrés, sur combien. La croix du champ le vide.
- **Ne montrer qu'un artiste, un événement ou une banque, ou les cacher** : le clic droit sur la cellule, et l'entonnoir au bout du champ, comme dans tous les tableaux ([Filtrer un tableau](listes.md#filtrer-un-tableau)).
- **Trier** : un clic sur le titre d'une colonne trie la table selon elle, un second clic inverse l'ordre. Le début et la fin se trient dans l'ordre du temps, même d'un jour à l'autre, la durée dans l'ordre des durées, le passage en cours avant les autres. À l'ouverture, la table va du plus récent au plus ancien.
- **Exporter…** enregistre ce que montre l'onglet, filtres et texte tapé compris, au format choisi dans la fenêtre d'enregistrement : **Tableur CSV**, **Page HTML** ou **Liste de lecture M3U**, et, avec le plugin [Tableurs LibreOffice et Excel](../../../plugins/spreadsheets/doc/tableurs.md), un classeur LibreOffice ou Excel. Chaque export donne à la fois l'artiste, le titre et l'emplacement du fichier, et le **texte public**, tel que la page publique de la radio l'affiche, masquage compris. La liste M3U va du plus ancien au plus récent, et se lit dans un lecteur ; le texte public y est en commentaire. Le nom reçoit l'extension du format : un export ne remplace jamais un fichier sonore. La barre d'état dit où il est enregistré.

## Passer d'un onglet à l'autre

Les 12 premiers onglets s'ouvrent au clavier, par <kbd>Maj</kbd>+<kbd>F1</kbd> à <kbd>Maj</kbd>+<kbd>F12</kbd>, selon leur rang : <kbd>Maj</kbd>+<kbd>F1</kbd> est toujours l'onglet Antenne ; au lancement, <kbd>Maj</kbd>+<kbd>F2</kbd> mène au Calendrier, <kbd>Maj</kbd>+<kbd>F3</kbd> à <kbd>Maj</kbd>+<kbd>F5</kbd> aux Événements, Séquences et Banques, <kbd>Maj</kbd>+<kbd>F6</kbd> aux Incidents, puis aux fiches et aux autres onglets, dans l'ordre où ils sont ouverts. Ouvrir ou fermer un onglet décale ceux qui le suivent. L'infobulle de chaque onglet donne son raccourci. Un titre de plus de 40 caractères est coupé, et finit par « … » : son infobulle le donne en entier. Le menu **Onglets** liste tous les onglets ouverts, avec leur titre entier et leur raccourci ; l'onglet ouvert y est coché, et choisir une entrée y mène.

De proche en proche, où que soit le curseur, dans un tableau ou un champ de texte compris :

| Raccourci | Onglet |
| --- | --- |
| <kbd>Ctrl</kbd>+<kbd>PageUp</kbd> | Celui de gauche ; sur l'onglet Antenne, rien. |
| <kbd>Ctrl</kbd>+<kbd>PageDown</kbd> | Celui de droite ; sur le dernier, rien. |
| <kbd>Ctrl</kbd>+<kbd>Home</kbd> | Le premier, l'onglet Antenne. |
| <kbd>Ctrl</kbd>+<kbd>End</kbd> | Le dernier. |

Sur l'onglet ouvert :

| Raccourci | Effet |
| --- | --- |
| <kbd>Ctrl</kbd>+<kbd>W</kbd> | Le ferme, comme sa croix, s'il se ferme : une fiche, les listes Sonores et Feeds, la recherche, la simulation, l'airplay. Une fiche modifiée demande d'abord quoi faire de ses modifications. Sur un onglet fixe, rien. |
| Clic du milieu sur le label d'un onglet | Le ferme, comme <kbd>Ctrl</kbd>+<kbd>W</kbd>. |
| <kbd>Ctrl</kbd>+<kbd>S</kbd> | Enregistre la fiche, qui reste ouverte. Sur une fiche sans modification, ou un autre onglet, rien. |
| <kbd>Ctrl</kbd>+<kbd>Entrée</kbd> | Enregistre la fiche, puis la ferme, comme son bouton **Enregistrer** ; une fiche sans modification se ferme simplement. Une fiche que MachinCast refuse d'enregistrer reste ouverte, et dit pourquoi. Les deux touches Entrée, celle du clavier et celle du pavé numérique, conviennent. Sur un autre onglet, rien. |
| <kbd>Ctrl</kbd>+<kbd>Échap</kbd> | Ferme la fiche sans rien enregistrer ni rien demander : ses modifications sont perdues. Sur un autre onglet, rien. Sous KDE Plasma, ce raccourci ouvre d'ordinaire l'activité du système : il faut alors le libérer dans les raccourcis de Plasma. |
| <kbd>Ctrl</kbd>+<kbd>Maj</kbd>+<kbd>T</kbd> | Rouvre le dernier onglet fermé, puis celui d'avant, à droite de l'onglet ouvert. |

Dans une fenêtre qui n'est pas la principale, comme **Espace disque…**, **Éléments supprimés…**, **Vérifier la grille…** ou **Statut des indexations…**, <kbd>Ctrl</kbd>+<kbd>W</kbd> ferme la fenêtre.
Ces fenêtres s'ouvrent à la taille de la fenêtre principale, moins 60 points en largeur et 40 en hauteur, pour qu'on lise leurs éléments sans les agrandir.

**Retrouver un raccourci** : maintenez <kbd>Ctrl</kbd>, ou <kbd>Alt</kbd>, une seconde. Les raccourcis qui commencent par cette touche s'affichent par-dessus la fenêtre : sur les boutons, comme <kbd>Ctrl</kbd>+<kbd>S</kbd> et <kbd>Ctrl</kbd>+<kbd>Entrée</kbd> sur **Enregistrer** d'une fiche, et ceux des menus dans un encart, en bas à droite. Ils disparaissent dès qu'on relâche la touche ou qu'on en presse une autre.

## Menus

Une fonction pas encore écrite a déjà son entrée, grisée.

| Menu | Entrée | Rôle |
| --- | --- | --- |
| Fichier | Préférences de l'interface… | Ce qui vaut aussitôt, sans toucher la diffusion ([Préférences de l'interface](#préférences-de-linterface)). |
| Fichier | Paramètres du service… | La diffusion, l'indexation, l'intranet et les plugins ; OK redémarre la diffusion si ses réglages ont changé ([Paramètres du service](#paramètres-du-service)). |
| Fichier | Quitter | Ferme l'interface, aussi par <kbd>Ctrl</kbd>+<kbd>Q</kbd>, le raccourci standard du bureau. Demande d'abord quoi faire des fiches modifiées. La diffusion, elle, continue. |
| Affichage | Rechercher… | Ouvre une nouvelle recherche, aussi par <kbd>Ctrl</kbd>+<kbd>F</kbd> ([Rechercher](#rechercher)). |
| Affichage | Ouvrir l'onglet Sonores, Ouvrir l'onglet Feeds | Ouvrent ces listes, ou les ramènent au premier plan ([Listes](listes.md#listes)). Celle des feeds est montrée avec le plugin **Feeds**, ou si un feed existe déjà. |
| Affichage | Ouvrir l'onglet Grille horaire | Ouvre le calendrier, ou le ramène au premier plan, après l'onglet Antenne ([Calendrier](grille.md#calendrier)) : sans événement borné, une fenêtre explique la grille. |
| Affichage | Ouvrir l'onglet Simulation | Ouvre la simulation ([Simulation](grille.md#simulation)). Montrée avec le plugin **Simulations**. |
| Affichage | Ouvrir l'onglet Enchaînements | Ouvre l'essai de l'enchaînement de deux sonores ([aide](aide/enchainements.md)). Montrée avec le plugin **Ajustements du mixage**, dont la fenêtre, au menu **Plugins**, l'ouvre aussi. |
| Affichage | Ouvrir l'onglet Airplay | Ouvre l'historique de diffusion, réglable et exportable ([Onglet Airplay](#onglet-airplay)). |
| Affichage | Ouvrir l'onglet API | Ouvre les comptes de l'intranet et de l'API : les créer, changer leur rôle et leur mot de passe, les désactiver, les supprimer, voir et couper leurs sessions ([Comptes de l'intranet](../administration/configuration.md#comptes-de-lintranet)). |
| Affichage | Pré-écoute… | Ouvre la fenêtre de pré-écoute ([Pré-écoute](sonores.md#pré-écoute)). Comme chaque bouton et chaque entrée de pré-écoute, elle porte un casque. |
| Affichage | Rouvrir l'onglet fermé | Rouvre le dernier onglet fermé, aussi par <kbd>Ctrl</kbd>+<kbd>Maj</kbd>+<kbd>T</kbd> ; inactive tant qu'aucun onglet n'a été fermé. |
| Affichage | Onglets fermés récemment | Les 5 derniers onglets fermés, le plus récent en tête : choisir l'un d'eux le rouvre. La fiche d'un élément supprimé, ou pas encore enregistrée, n'y est pas. |
| Onglets | Un onglet ouvert par entrée | Mène à l'onglet ; l'onglet ouvert est coché, et chaque entrée donne le titre entier et le raccourci. |
| Onglets | Fermer tous les onglets fermables, à la fin | Ferme les fiches, les listes Sonores et Feeds, la recherche, la simulation et l'airplay, jamais les onglets fixes ; une fiche modifiée demande quoi faire de ses modifications, et **Continuer l'édition** laisse ouverts elle et les onglets qui la suivent. |
| Tableau | Copier des lignes, Couper des lignes, Coller des lignes | Agissent sur le tableau de l'onglet affiché, comme <kbd>Ctrl</kbd>+<kbd>C</kbd>, <kbd>Ctrl</kbd>+<kbd>X</kbd> et <kbd>Ctrl</kbd>+<kbd>V</kbd> dans ce tableau. Couper et coller ne servent qu'aux listes qui se modifient : les éléments d'un événement ou d'une séquence, les sonores d'une banque. Un onglet sans tableau, comme le calendrier, ne propose rien. |
| Tableau | Exporter des lignes…, Rétablir les colonnes | Exporte le tableau de l'onglet affiché, ou lui rend ses colonnes d'origine, comme le clic droit sur le tableau et sur ses titres. |
| Diffusion | Moniteur de l'antenne, Arrêter le moniteur de l'antenne | En tête du menu : écoute aussitôt l'antenne sur la sortie de pré-écoute ([Pré-écoute](sonores.md#pré-écoute)), puis, pendant l'écoute, l'arrête ; aussi par <kbd>Alt</kbd>+<kbd>P</kbd>. |
| Diffusion | Démarrer la diffusion, ou Arrêter la diffusion | Pilotent la diffusion ([Piloter la diffusion](antenne.md#piloter-la-diffusion)) ; seule l'entrée qui sert est montrée. |
| Diffusion | Recommencer › ce sonore, cette séquence, cet événement | Reprennent un début raté ([Interrompre l'antenne](antenne.md#interrompre-lantenne)). |
| Diffusion | Sauter › au sonore suivant, après cette séquence | Corrigent l'antenne sans attendre ([Interrompre l'antenne](antenne.md#interrompre-lantenne)). |
| Diffusion | Insérer après ce sonore › une séquence, un sonore d'une banque | Font passer, après le sonore en cours, une séquence ou un sonore d'une banque. |
| Diffusion | Couper › cet événement par un fil musical, par un secours | Rendent l'antenne au fil musical ou à un secours ([Interrompre l'antenne](antenne.md#interrompre-lantenne)). |
| Diffusion | Régénérer les prochains titres | Tire de nouveau le prochain sonore et les sonores à venir, sans arrêter le sonore en cours ([Interrompre l'antenne](antenne.md#interrompre-lantenne)). |
| Plugins | Une entrée par plugin activé | Ouvre la fenêtre du plugin : sa version, sa description et ses réglages, s'il en a. Une icône d'avertissement, avec sa raison, signale un plugin qui demande d'agir. **Aucun plugin activé** le dit quand il n'y en a pas. |
| Maintenance | Indexation rapide, Audit complet | Vérifient les sonores ([Indexation depuis l'interface](sonores.md#indexation-depuis-linterface)). Les deux peuvent tourner ensemble ; chacune est inactive tant qu'elle tourne. |
| Maintenance | Statut des indexations… | Où en sont les indexations : répertoires scannés et à scanner, sonores détectés, indexés sommairement ou complètement, en nombres et en camemberts ([Statut des indexations](sonores.md#statut-des-indexations)). |
| Maintenance | Maintenance de la base de données… | Après confirmation, sauvegarde, vérifie et optimise la base, dans une fenêtre de terminal, qui reste ouverte à la fin : la fermer une fois le compte rendu lu. La question donne le répertoire où la sauvegarde sera enregistrée, et « Choisir l'emplacement… » en propose un autre ; Entrée ou Échap l'annulent. Inactive pendant une indexation. Voir le [guide d'administration](../administration/commandes.md#maintenance-de-la-base--machin-maintenance-db). |
| Maintenance | Exporter la base… | Enregistre une sauvegarde de la base, sans rien demander ni rien changer, dans le répertoire des sauvegardes (page **Tâches** des [paramètres du service](#page-tâches)) ; la barre d'état dit où, ou pourquoi elle n'a pas pu. Inactive le temps de l'export. Sur un poste neuf, l'installation propose de reprendre cette sauvegarde ([guide d'administration](../administration/commandes.md#export-et-réimportation-de-la-base--machin-backup-db-machin-restore-db)). |
| Maintenance | Exporter le fichier de paramètres… | Copie le fichier de réglages de MachinCast dans le répertoire des sauvegardes, sous un nom daté comme celui des sauvegardes de la base, sans rien demander : la barre d'état dit où, ou pourquoi elle n'a pas pu. La copie n'est lisible que par son compte, et ne remplace jamais un autre fichier. C'est la même copie que **Copier machincast.toml…** des paramètres du service, sans choix du répertoire. |
| Maintenance | Sauvegarder sur un support externe… | Copie sur une clé USB ou un disque externe tout ce qu'il faut pour réinstaller MachinCast ailleurs, sauf vos sonores ([Sauvegarder sur un support externe](#sauvegarder-sur-un-support-externe)). |
| Maintenance | Donner les droits de lecture des fichiers sonores au service de diffusion… | Donne au service la lecture des sonores de toutes les banques, sans rien changer d'autre sur les fichiers ([Ajouter un sonore](sonores.md#ajouter-un-sonore)). Inactive tant que le service de diffusion n'est pas installé. |
| Maintenance | Espace disque… | Ouvre une fenêtre qui dit où il reste de la place pour déposer des sonores : les disques où la diffusion peut lire un sonore, avec leur espace libre et leur taille, une ligne « Cache des formes d'onde » pour le disque où MachinCast garde les formes d'onde déjà décodées, qui dit s'il n'écrit plus faute de place, puis chaque répertoire indexé par une banque, avec sa banque, ce qu'il occupe, compté pendant que la fenêtre est ouverte, et l'espace libre de son disque. Un double-clic sur un répertoire l'ouvre dans le gestionnaire de fichiers. |
| Maintenance | Éléments supprimés… | Liste les événements, séquences, banques et sonores supprimés, que la base garde jusqu'à leur péremption, avec le jour de leur suppression et celui de leur effacement. Un double-clic ouvre la fiche de l'élément, où « Restaurer » le remet en service, sauf si un autre a repris son nom ou, pour un événement, son créneau. |
| Maintenance | Vérifier la grille… | Liste les restes périmés de la grille à venir, comme les sessions annulées d'un jour qui n'est plus une session de leur événement, que « Retirer les restes périmés » retire après confirmation, puis les chevauchements à venir entre événements de même priorité, dont un double-clic ouvre la fiche. |
| Maintenance | Moniteur de la sortie… | À venir. |
| Aide | Aide sur … | Nommée d'après l'onglet affiché, comme **Aide sur la liste des banques** : ouvre la page d'aide de cet onglet dans le navigateur web, avec son image annotée, dont les numéros renvoient à chaque élément de l'écran. Les [pages d'aide](aide/antenne.md) sont aussi dans ce guide. |
| Aide | Aide contextuelle | <kbd>F1</kbd> : survoler un élément de l'onglet affiché montre son aide en infobulle, et cliquer dessus la garde ouverte, sans agir. Le curseur de la souris devient celui de l'aide, avec son point d'interrogation, tant qu'elle est active. L'entrée devient alors **Désactiver l'aide contextuelle**, et <kbd>F1</kbd> la désactive. |
| Aide | Documentation | Ouvre ce guide dans le navigateur web. |
| Aide | Votre installation… | Ouvre le document de votre équipe, à compléter : qui appeler en cas de souci sur le poste, l'antenne ou l'émetteur, la programmation musicale, les partenariats, les publicités, les émissions enregistrées et les directs extérieurs. Il est sur le Bureau, sauf s'il a été placé ailleurs (page **Interface** des préférences) ; s'il a disparu, il est recréé depuis le modèle, jamais par-dessus le vôtre. Il s'ouvre toujours dans un éditeur de texte : Kate, KWrite, l'Éditeur de texte de GNOME, gedit, Mousepad, Xed, Pluma ou FeatherPad, le premier présent, sinon l'éditeur que le bureau associe aux fichiers texte, jamais une visionneuse comme Okular ; sans aucun, la barre d'état le dit, et donne le chemin du document. |
| Aide | Lien de l'équipe… | Ouvre dans le navigateur l'adresse de votre équipe : un cloud, un Gitlab, un Jira, un Drive… Grisée tant qu'aucune adresse n'est donnée, page **Interface** des préférences. |
| Aide | Signaler un problème… | Ouvre les tickets de MachinCast dans le navigateur web. |
| Aide | Version | Donne la version de MachinCast, sa date de publication ou de sa dernière modification, et les nouveautés de la version, avec quatre liens : **Code**, le dépôt de MachinCast, **Auteur : DaScritch**, **Co-auteur : Guillaume St Étienne** et **Pour : &lt;FMR&gt;**, la radio. |

**Nouveautés.** Au premier lancement d'une nouvelle version de MachinCast, une fenêtre en donne les nouveautés, dans la langue de la session : en français, ou en anglais pour une autre langue. Elle ne revient pas aux lancements suivants ; **Aide → Version** les redonne quand on veut.

### Sauvegarder sur un support externe

Après une panne, un vol ou un incendie, une sauvegarde gardée hors du studio permet de réinstaller MachinCast sur un autre ordinateur.

1. Brancher une clé USB ou un disque externe, et l'ouvrir une fois dans le gestionnaire de fichiers.
2. Menu **Maintenance → Sauvegarder sur un support externe…**, et choisir le support.
3. Cliquer sur **Sauvegarder**, et attendre « Sauvegarde finie. »
4. Copier soi-même les sonores : la fenêtre donne la liste de leurs répertoires.
5. Éjecter le support, et le ranger en lieu sûr, hors du studio.

Chaque sauvegarde fait un nouveau dossier du support, `sauvegarde machincast` suivi de la date et de l'heure, avec :

- la base de données : les sonores, les banques, les événements ;
- le fichier de paramètres ;
- le document « Votre installation » de votre équipe.

**Les fichiers sonores n'y sont pas** : MachinCast n'en écrit jamais aucun.

**Le support contient les mots de passe de vos services** : qui le trouve peut les lire.

Fermer la fenêtre n'arrête pas une sauvegarde lancée : la barre d'état en dit la fin.
Un dossier dont le nom finit par « (en cours) » vient d'une sauvegarde interrompue : il est incomplet, et peut être effacé.

## Rafraîchir les onglets

Chaque onglet relit la base quand on y passe : une liste, les incidents, le calendrier, la recherche, l'airplay, l'onglet Antenne, et une fiche, sauf si on est en train de la modifier. Une fiche modifiée reste telle quelle, sans question ; une fiche dont l'élément a été effacé depuis un autre poste se ferme, et la barre d'état le dit. Pendant qu'un onglet reste affiché, ce qu'un autre poste, l'indexation ou la diffusion changent n'apparaît pas tout seul. <kbd>F5</kbd> relit tout d'un coup, sans entrée de menu :

- l'onglet ouvert : une liste, les incidents, le calendrier, la recherche ou l'airplay ;
- l'airplay de l'onglet Antenne ;
- toutes les fiches ouvertes. Une fiche modifiée demande d'abord quoi faire de ses modifications : **Enregistrer** les écrit puis relit la fiche, **Abandonner** les perd et relit la fiche, **Continuer l'édition** la laisse telle quelle.
- La fiche d'un élément effacé depuis un autre poste se ferme, sans question.

La barre d'état le confirme, « Onglets rafraîchis. », et nomme les fiches laissées telles quelles ou fermées.

## Rechercher

**Affichage → Rechercher…**, ou <kbd>Ctrl</kbd>+<kbd>F</kbd>, ouvre un nouvel onglet **Recherche**, le curseur dans le champ. Plusieurs recherches peuvent être ouvertes à la fois, pour remplir une banque à partir de plusieurs termes par exemple. Chaque onglet prend le texte cherché pour titre, comme **Recherche : jingle**. Sur une recherche encore vide, <kbd>Ctrl</kbd>+<kbd>F</kbd> n'en ouvre pas d'autre : le curseur y va seulement.

Une recherche fermée par erreur se rouvre avec son texte et ses résultats, par <kbd>Ctrl</kbd>+<kbd>Maj</kbd>+<kbd>T</kbd> ou **Affichage → Onglets fermés récemment**. Les recherches ouvertes à la fermeture de l'interface se rouvrent de même au lancement suivant.

![La recherche de « café » : un résultat par sonore dont l'artiste ou le titre contient le texte tapé](../captures/recherche.png)

Au clic droit sur une séquence, une banque ou un sonore trouvés, **Insérer après le sonore en cours** le fait passer à l'antenne juste après le sonore en cours, comme **Diffusion → Insérer après ce sonore**.
La barre d'état l'annonce ; sans rien à l'antenne, l'entrée est inactive.

Dès 2 caractères, sans tenir compte des majuscules ni des accents, le texte tapé est cherché dans le nom interne et le nom public des **événements**, des **séquences** et des **banques**, et dans l'artiste et le titre des **sonores**. La table suit la frappe : 500 résultats à la fois, la suite se charge en descendant, avec leur type, nom interne, nom public et statut (l'état d'un sonore), dans l'ordre événements, séquences, banques, puis sonores. Un double-clic ou <kbd>Entrée</kbd> sur une ligne ouvre sa fiche. Le compte dit combien il y a de résultats, ou « 500 premiers résultats sur … » tant que la suite n'est pas chargée.

L'entonnoir, au bout du champ, et le clic droit sur un résultat restreignent encore la recherche ([Filtrer un tableau](listes.md#filtrer-un-tableau)) : un type, un statut, les sonores peu diffusés… Un filtre suffit à chercher, même sans texte, et le titre de l'onglet le dit, « Recherche : jingle, Type : Sonore ». Une recherche rouverte reprend son texte, pas ses filtres : une [vue enregistrée](listes.md#vues-enregistrées) les garde.

Un clic sur le titre d'une colonne trie tous les résultats, pas seulement ceux déjà chargés ; un second clic inverse l'ordre. Les éléments sans nom public, ou sans statut, restent à la fin.

La recherche n'empêche pas de continuer à taper : chaque lettre abandonne la recherche en cours et en lance une autre. Dans une grande base, les résultats d'avant restent affichés en attendant, et le compte dit « Recherche en cours… ».

**Copier des résultats** : plusieurs résultats se choisissent avec <kbd>Ctrl</kbd> ou <kbd>Maj</kbd> ; <kbd>Ctrl</kbd>+<kbd>C</kbd>, ou **Copier** au clic droit, les copie, puis <kbd>Ctrl</kbd>+<kbd>V</kbd> les colle dans une [banque](sonores.md#fiche-dune-banque), un [événement](grille.md#fiche-dun-événement) ou une [séquence](grille.md#fiche-dune-séquence). Chacune ne prend que ce qu'elle peut contenir parmi les résultats choisis : une banque, seulement les sonores ; un événement, les sonores, banques et séquences. Ce qui est laissé de côté, un événement par exemple, est dit en haut de la fiche.

## Préférences

Le menu **Fichier** ouvre deux fenêtres :

- **Préférences de l'interface…** : ce qui vaut aussitôt, sans toucher la diffusion.
- **Paramètres du service…** : la diffusion, l'indexation, l'intranet et les plugins, pour tout le poste.

Dans les deux, **OK** enregistre les réglages, et la barre d'état le dit. **Annuler les modifications** ne change rien.

### Préférences de l'interface

Page **Audio** :

| Réglage | Rôle |
| --- | --- |
| Afficher le voyant de saturation de l'onglet Antenne | Cochée par défaut ; décochée, le voyant « Saturation » disparaît du [VU-mètre](#vu-mètre-de-lantenne). |
| Pré-écoute | La carte son de la [pré-écoute](sonores.md#pré-écoute), le casque de la régie par exemple. L'antenne et la pré-écoute n'utilisent jamais la même : celle de l'une est grisée dans l'autre. **Sortie factice** désactive la pré-écoute : ses boutons et ses menus sont alors grisés partout. |
| Tester | À côté de la carte : 2 secondes d'un son continu, aigu, pour vérifier qu'elle est la bonne. Sous la carte, une ligne dit si le son a été joué. |

Page **Interface** :

| Réglage | Rôle |
| --- | --- |
| Démarrer l'interface graphique à la connexion… | L'interface s'ouvre d'elle-même quand vous ouvrez votre session sur ce poste. Cochée d'office sur le poste d'antenne, pour le compte qui a installé MachinCast ; décochée, elle le reste, même après une mise à jour. Chaque utilisateur a la sienne. |
| Démarrer l'interface graphique à la connexion… | L'interface s'ouvre d'elle-même à l'ouverture de la session de cet utilisateur sur ce poste. Cochée d'office sur le poste d'antenne, pour le compte qui a installé MachinCast ; décochée, elle le reste, même après une mise à jour. Chaque utilisateur a la sienne. |
| Instance unique de l'interface | Cochée par défaut : relancer MachinCast ramène la fenêtre déjà ouverte au premier plan. Décochée, chaque lancement ouvre une autre fenêtre. Vaut dès le prochain lancement, pour tous les utilisateurs du poste. |
| Précision des réglages | `Au dixième de seconde` (par défaut) ou `À la seconde` : le pas des crossfades dans les fiches. |
| Décompte du prochain sonore | Les secondes avant le début du prochain sonore où l'onglet Antenne en montre le décompte : un curseur de 0 à 60 secondes, 10 par défaut, ou **toujours**. |
| Lignes chargées à la fois | 1 000 par défaut, 100 au moins : les sonores qu'une fiche de banque, les éléments qu'une fiche de séquence ou d'événement, ou les lignes que la liste des Sonores, montre d'abord, et ceux qu'elle charge de plus chaque fois qu'on arrive au bas de sa liste. Un nombre plus grand peut fortement ralentir l'interface pour une banque qui a un très grand nombre de sonores. Vaut pour les fiches ouvertes ensuite. |
| Icône de l'application | L'icône des fenêtres de MachinCast, de son raccourci dans le menu des applications et sur le bureau, et de la barre des tâches. **Choisir une image…** en prend une autre, SVG, PNG ou JPEG, de préférence carrée, le logo de la radio par exemple ; **Icône de MachinCast** revient à celle d'origine. Une image illisible n'est pas prise : `Image illisible : …`. La nouvelle icône vaut dès **OK**. |
| Document | Sous **Votre installation** : celui que **Aide → Votre installation…** ouvre, sur le Bureau quand le champ est vide, ou un autre choisi par **Choisir le document…**. |
| Lien de l'équipe | L'adresse que **Aide → Lien de l'équipe…** ouvre ; elle commence par `http://` ou `https://`. **OK** reste grisé tant que ce n'est pas une adresse web. |

Page **Réglages par défaut**, ce dont part une nouvelle fiche :

- d'un événement : **Artiste et titre**, et **Fin de la liste** ;
- d'une séquence : **Artiste et titre** ;
- d'un sonore : **Toujours jouer sans les silences en début et en fin**, et ses crossfades ;
- d'une banque : son **Mode**, **Artiste et titre**, la **Détection de silence**, et les durées de ses sonores, 2 secondes au moins par défaut.

Une fiche déjà enregistrée, ou une copie, garde ses valeurs. Un nouveau fichier trouvé par l'indexation prend celles d'un sonore.

### Paramètres du service

Avec le service de diffusion installé, la fenêtre demande d'abord le mot de passe d'un administrateur, le vôtre si vous l'êtes. Sans lui, elle s'ouvre en consultation : tout s'y lit, rien ne s'y règle, et seul **Fermer** reste.

La diffusion prend les durées par défaut des crossfades dès le sonore suivant. Elle ne prend ses autres réglages qu'à son démarrage : la durée maximale, la position et le seuil de crête des crossfades, la langue des services, et ceux des pages **Audio** et **Plugins**. S'ils ont changé, **OK** la redémarre : avec le service de diffusion en marche, le poste demande le mot de passe d'un administrateur. S'il est refusé, ou si le redémarrage échoue, les paramètres précédents reviennent, et la barre d'état le dit. `Machin demo` relance la sienne, sans mot de passe. Service arrêté, ou sans service ni `Machin demo`, ils valent au prochain démarrage de la diffusion.

### Page Ajustements de sonores

![Les paramètres du service, page « Ajustements de sonores » : le seuil de silence, les durées et la position des fades, et leur frise de démonstration](../captures/preferences.png)

| Réglage | Rôle |
| --- | --- |
| Seuil de silence | De -100 à -0,1 dB, -40 dB par défaut : le niveau sous lequel le début et la fin d'un sonore sont un silence, mesuré par l'audit complet, et autour duquel se placent les fondus ([Silences au début et à la fin](antenne.md#silences-au-début-et-à-la-fin)). Le changer lance aussitôt un **audit complet**, dans sa propre fenêtre, pour remesurer les silences ; si un audit complet tourne déjà, la barre d'état demande de le relancer à sa fin. |
| Durée maximale | Le crossfade le plus long que proposent les fiches, la pré-écoute et la page **Réglages par défaut** : 10 secondes par défaut, et au plus, aucun fondu n'étant plus long en radio. |
| Début par défaut, fin par défaut | Le crossfade d'un sonore qui n'en a pas, et que sa banque ne règle pas ([Enchaînements](antenne.md#enchaînements)). Il se change aussi, sans le mot de passe d'un administrateur, depuis l'onglet [Enchaînements](aide/enchainements.md). |
| Le fade-in, au début détecté | Pour un sonore joué sans ses silences : le fade-in `commence`, `est en cours` ou `se termine` (par défaut) au début détecté ([Silences au début et à la fin](antenne.md#silences-au-début-et-à-la-fin)). |
| Le fade-out, à la fin détectée | De même, à la fin détectée : `commence` (par défaut), `est en cours` ou `se termine`. |
| Recul des fades dans le son, faute de silence | Un fondu qui tombe dans un silence plus court que lui est coupé, et un sonore sans silence perd le sien. Il peut plutôt reculer dans le son, pour garder sa durée : `toujours`, `sauf édition manuelle` (la lecture, le point ou la position du fondu est réglé à la main pour ce sonore), ou `jamais` (par défaut). Il se change aussi, sans le mot de passe d'un administrateur, depuis l'onglet [Enchaînements](aide/enchainements.md). |
| Seuil de crête | De -100 à 0 dB, -10 dB par défaut : au-delà, la dynamique d'un sonore compte comme un pic, qu'un fondu ne recouvre pas. Le fade-in finit avant le premier pic des 10 secondes qui suivent le début, le fade-out commence après le dernier des 10 secondes qui précèdent la fin. Une fiche de [sonore](sonores.md#fiche-dun-sonore) peut avoir le sien, et une [banque](sonores.md#fiche-dune-banque) forcer ou interdire les fondus près d'une crête. |

Sous ces positions, une **frise de démonstration** montre un sonore inventé de 30 secondes, aux silences de 3 et 4 secondes : ses fondus s'y placent selon les durées par défaut saisies, les positions et le recul choisis, à chaque changement.

### Page Audio

![Les paramètres du service, page « Audio » : le type de sortie, la carte son de l'antenne avec son bouton « Tester », et les entrées audio](../captures/preferences-audio.png)

| Réglage | Rôle |
| --- | --- |
| Type de sortie | Le système de son du poste : PipeWire, celui d'Ubuntu, sauf avis contraire de l'administrateur. En changer refait la liste des cartes son : la carte de l'antenne est alors à choisir de nouveau. |
| Antenne | La carte son de la diffusion. Tant qu'elle n'est pas choisie, la barre d'état affiche `Périphérique de l'antenne à renseigner`, et la diffusion refuse de démarrer. La nouvelle carte vaut au prochain démarrage de la diffusion. **Sortie factice** ne joue aucun son : pour essayer MachinCast sur un poste qui n'est pas encore celui de l'antenne ; elle est grisée sur le poste d'antenne, sauf si un plugin qui diffuse l'antenne sans carte son, comme la [diffusion en stream](../../../plugins/streaming/doc/stream.md), est activé : l'entrée s'appelle alors **Sortie virtuelle (streaming)** et reste permise. Pendant la diffusion du poste d'antenne, la carte de l'antenne ne se change pas : son choix est grisé, et son infobulle dit d'arrêter d'abord la diffusion, par le menu **Diffusion**. Sur le poste d'antenne, la liste est celle des cartes du service de diffusion, qui joue sous son propre compte : sa carte n'apparaît plus dans le réglage du son de votre session, ni dans la liste de la pré-écoute. Une autre carte choisie, ou la sortie virtuelle, l'ancienne revient aussitôt à votre session, et la pré-écoute peut la prendre ; un mot de passe d'administrateur peut être demandé. |
| **Niveau de l'antenne** et **Muet** | Sur le poste d'antenne seulement : le niveau de sortie de la carte de l'antenne, de 0 à 100 %, et sa sourdine, réglés dans le PipeWire du service de diffusion, comme si vous étiez son compte ; le réglage du son de votre session ne voit plus cette carte. Ils changent aussitôt, sans attendre **OK**. Indisponibles, leur infobulle dit pourquoi, par exemple quand le service est arrêté. |
| Tester | À côté de la carte : 2 secondes d'un son continu, aigu, pour vérifier qu'elle est la bonne. **Attention** : ce son part à l'antenne. Sous la carte, une ligne dit s'il a été joué. |
| Cartes son toujours éveillées | Agit aussitôt, sans attendre **OK** : cochée, les cartes son du poste ne passent plus en économie d'énergie, qui coupe ou fait claquer l'antenne à leur réveil, les cartes intégrées comme les cartes USB. Sur un poste d'essai, la cocher les règle, ou la décocher défait ces réglages, avec le mot de passe d'un administrateur ; l'économie d'énergie revient au prochain redémarrage. Ce qui est fait s'écrit sous la case. Avec le service de diffusion, l'installation du service les règle : la case est alors inactive. |
| Blanc dans un sonore, à l'antenne | Un sonore qui reste la **durée d'un blanc** (de 1 à 300 s, 10 s par défaut) sous le **niveau d'un blanc** (de -100 à -0,1 dB, -90 dB par défaut), pendant qu'il joue, est noté ([Blanc dans un sonore](antenne.md#blanc-dans-un-sonore)). **Passer au sonore suivant, ou au secours d'un stream**, décochée par défaut, le remplace aussitôt. La diffusion prend ces réglages à son prochain démarrage. |

Le bloc **Entrées audio** liste les entrées de carte son que MachinCast peut passer à l'antenne, un studio de production par exemple. Choisir une entrée du poste, **Ajouter cette entrée**, puis la nommer dans la colonne **Nom** ; **Retirer l'entrée** la retire. Chaque entrée demande un nom, différent des autres : sinon, **OK** reste inactif et le bloc dit pourquoi. Une entrée que le poste ne voit plus reste dans la liste, marquée « (introuvable) ». Chaque entrée a son VU-mètre, dans la colonne **Niveau**, qui montre si le studio envoie du son tant que la fenêtre est ouverte, ou dit qu'elle est introuvable ; **🎧 Pré-écoute** écoute l'entrée choisie sur la sortie de pré-écoute, jamais à l'antenne, jusqu'à **⏹ Arrêter la pré-écoute**. Avec le service de diffusion installé, **OK** réserve aussitôt les entrées au service, avec le mot de passe d'un administrateur : le réglage du son de la session ne les montre plus, comme la carte de l'antenne. La barre d'état dit si elles sont réservées.

Une entrée peut ne pas être réservée au service : mot de passe refusé, ou entrée écrite à la main dans la configuration. À la place de son VU-mètre, elle dit alors « Pas encore réservée au service de diffusion : ni écoute, ni antenne. » : un événement qui la joue passerait au secours. **Réserver au service**, sous le tableau, recommence ; le VU-mètre repart quelques secondes après. Une entrée qui vient d'être ajoutée le dit aussi, jusqu'à ce que **OK** la réserve.

### Page Tâches

![Les paramètres du service, page « Tâches » : l'heure de la tâche quotidienne, la durée de péremption et les sauvegardes](../captures/preferences-taches.png)

| Réglage | Rôle |
| --- | --- |
| Tâche quotidienne, à partir de | 10:00 par défaut : chaque jour à partir de cette heure, la base est purgée de ce qui dépasse la durée de péremption, puis tous les sonores sont vérifiés en entier, comme **Maintenance → Audit complet**. À 10 heures, il y a souvent quelqu'un au studio pour voir un souci. Une tâche manquée, poste éteint, passe dès qu'il redémarre. L'indexation rapide, elle, passe toutes les heures. La nouvelle heure vaut aussitôt, sans redémarrer la diffusion ni mot de passe. Grisé quand le poste n'a pas ses minuteurs : la page dit comment les installer. |
| Durée de péremption | De 1 à 3650 jours, 60 par défaut : l'airplay et le log plus anciens s'effacent de la base, comme les éléments [supprimés](listes.md#supprimer-un-élément) depuis plus longtemps, qui ne se restaurent plus, et les sonores dont le fichier a disparu depuis plus longtemps. Les fichiers sonores ne sont jamais touchés. L'effacement se fait chaque jour, à l'heure de la tâche quotidienne, sur le poste d'antenne ; la fiche d'un élément supprimé donne le jour où il sera effacé, et le [calendrier](grille.md#calendrier) ne remonte pas plus loin. |
| Répertoire des sauvegardes | Où **Maintenance → Exporter la base…** et la maintenance de la base enregistrent leur sauvegarde, un fichier nommé d'après sa date et son heure : le dossier personnel, par défaut. **Choisir…** en désigne un autre, comme une clé USB ou un disque de sauvegarde. |
| Copier machincast.toml… | Copie le réglage complet de MachinCast dans le dossier choisi, sous un nom daté comme les sauvegardes ; la page dit où, ou pourquoi elle n'a pas pu. Avec une sauvegarde de la base, c'est tout ce qu'il faut pour repartir sur un poste neuf, où l'installation propose de reprendre la base sauvegardée. Grisé quand l'interface n'a pas de fichier de réglages. |

### Page Intranet

Montrée avec le plugin **API**, cette page allume l'[intranet](intranet.md), qui se consulte depuis les autres postes de la radio.

| Réglage | Rôle |
| --- | --- |
| Allumer le serveur intranet | Décochée par défaut. Dessous, la page dit s'il est en marche, et les adresses à donner aux autres postes. Sans le service de diffusion, sur un poste d'essai, l'intranet ne répond qu'à ce poste. |
| Port | 8443 par défaut ; à ne changer qu'avec la personne qui gère le réseau. |
| Validation d'une connexion sous | Le délai pour accepter une connexion au studio, 30 minutes par défaut. |
| Passer par le nginx du poste, au lieu d'un nginx à lui | Décochée par défaut, et montrée seulement avec le service de diffusion. Pour un poste qui sert déjà d'autres sites : à cocher seulement avec la personne qui l'administre. |
| Première connexion | Ce que passe un navigateur jamais vu : `Validation au pupitre, avec un code` (par défaut), `Validation au pupitre`, ou `Aucune validation`, impossible sur le poste d'antenne. |
| Second facteur | Ce que passe ensuite chaque connexion : `Aucun` (par défaut), `Application d'authentification`, réglée pour chaque compte dans l'[onglet API](aide/api.md), ou `Validation au pupitre`. |

L'intranet ne fonctionne pas sans les plugins **API**, pour ses comptes, et **Espace web**, pour ses pages : la page le rappelle, avec un ⚠️ tant qu'il en manque un, à cocher à la [page **Plugins**](#page-plugins).

### Page Préférences locales

| Réglage | Rôle |
| --- | --- |
| Langue des services | Celle du poste, par défaut, l'anglais ou le français : la langue de la diffusion et de l'intranet, pour leurs journaux, leurs messages et le nom de leurs flux dans PipeWire. L'interface garde celle de votre session. |
| Premier jour de la semaine | Celui du système, par défaut, le lundi ou le dimanche : les calendriers, la fiche d'un événement et les listes le suivent dès **OK**. |
| Début d'un jour | Minuit, par défaut, 2 h, 4 h ou 6 h : l'heure où commence un jour du [calendrier](grille.md#calendrier), pour lire une nuit d'un seul tenant. |

### Page Plugins

Chaque plugin a sa ligne : une case, son nom, sa version, et `activable` ou `pas activable`. Un clic sur la ligne la déplie : ce que fait le plugin, ce qui l'empêche d'être activé, le cas échéant, le lien **Documentation du plugin**, qui ouvre son guide dans le navigateur, puis son icône et des images de ce qu'il ajoute à l'interface.

- Cocher un plugin coche aussi ceux dont il a besoin ; en décocher un décoche ceux qui en ont besoin. Ses réglages sont gardés.
- Un plugin qui range ses données dans la base s'installe à la validation, après une sauvegarde de la base ; la barre d'état dit quand c'est fait, ou pourquoi non.
- L'interface charge ou retire le plugin aussitôt. Ce qu'il ajoute à ses menus et aux onglets déjà ouverts attend son prochain lancement.
- Le service de diffusion redémarre à la validation, une fois les plugins installés, et `Machin demo` relance la sienne. Sans eux, la diffusion garde ses anciens plugins, et la fenêtre de chaque plugin le rappelle jusqu'à ce qu'elle soit relancée.
- L'indexation et l'intranet prennent le changement à leur prochain démarrage.

Ce que fait chacun est dans [Les plugins](README.md#les-plugins).

## Fiches

Dans une fiche, le bouton **Enregistrer**, en gras, devient actif dès qu'il y a une modification à enregistrer.

## Textes saisis

Les noms, l'artiste, le titre et les métadonnées sont nettoyés à l'enregistrement, pour ne pas gêner la page publique, les flux et les afficheurs : les tabulations, retours à la ligne et espaces spéciales deviennent une espace simple, les espaces en trop disparaissent, et les caractères invisibles sont retirés. Les accents, les écritures non latines et les emoji restent tels quels. Les chemins de fichiers et les adresses de streams sont gardés tels quels.
