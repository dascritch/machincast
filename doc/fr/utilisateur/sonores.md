# Sonores, banques et feeds

[Guide de l'antenne](README.md) › Sonores, banques et feeds

- [Ajouter un sonore](#ajouter-un-sonore)
- [États d'un sonore](#états-dun-sonore)
- [Vérification d'un fichier](#vérification-dun-fichier)
- [Tags et métadonnées](#tags-et-métadonnées)
- [Fiche d'un sonore](#fiche-dun-sonore)
- [Pré-écoute](#pré-écoute)
	- [Frise d'un fichier](#frise-dun-fichier)
- [Fiche d'une banque](#fiche-dune-banque)
- [Alimenter une banque par ses répertoires](#alimenter-une-banque-par-ses-répertoires)
- [Indexation depuis l'interface](#indexation-depuis-linterface)
	- [Statut des indexations](#statut-des-indexations)
- [Feeds](#feeds)

## Ajouter un sonore

La liste des **Sonores** (**Affichage → Ouvrir l'onglet Sonores**) ajoute des fichiers et des streams.

![La liste des sonores : artiste, titre, type, état, durée et emplacement de chacun](../captures/liste-sonores.png)

**Fichiers** : **➕ Ajouter des fichiers…** ouvre le sélecteur de fichiers du poste, où plusieurs fichiers se choisissent à la fois ; on peut aussi **déposer des fichiers** sur la liste, glissés depuis le navigateur de fichiers.

**Sur l'ordinateur de l'antenne**, le service de diffusion lit les sonores sous son propre compte ([#381](https://github.com/dascritch/machincast/issues/381)). Il ne lit jamais votre répertoire personnel : vos documents y restent privés. Déposez les sonores dans **/home/machincast** ; un fichier ou un répertoire de votre répertoire personnel est refusé, et l'interface le dit, sauf s'il est déjà ouvert au service, comme un répertoire partagé `/home/musiques` que l'administrateur lui a ouvert. Ailleurs, quand il ne peut pas lire ce que vous ajoutez, l'interface le dit, et propose **Les lui faire lire** : il en reçoit la lecture, sans que rien d'autre ne change sur vos fichiers. Sans cela, ces sonores ne passeraient pas à l'antenne. **Maintenance → Donner les droits de lecture des fichiers sonores au service de diffusion…** le fait pour toutes les banques à la fois ([Commandes](../administration/commandes.md#lecture-par-le-service-de-diffusion--machin-grant-read)).

- Un fichier est **référencé là où il se trouve, sans copie**, et n'est jamais modifié. Il peut donc être synchronisé depuis un autre ordinateur, et changer de contenu sous le même nom : une émission pré-enregistrée, la rediffusion d'un direct. Même avec <kbd>Maj</kbd> enfoncée, un dépôt n'est jamais un déplacement.
- Il entre à l'état `aperçu`, puis il est **vérifié aussitôt**, en arrière-plan : l'interface reste utilisable. La barre d'état annonce l'ajout, « 2 fichiers ajoutés, en cours de vérification. », puis le résultat, « Vérification terminée : Les Gaufres – Café à minuit, actif ; faux.mp3, erroné. ». Le sonore prend alors sa durée, son artiste et son titre, lus dans ses tags.
- Un fichier déjà en base n'est pas ajouté une seconde fois. Les dossiers et les fichiers qui ne sont pas sonores sont ignorés ; la barre d'état le dit. Les formats reconnus : `.mp3`, `.m4a`, `.aac`, `.ogg`, `.flac`, `.wav`. L'AIFF (`.aiff`, `.aif`) n'est pas pris en charge, à cause d'un défaut de GStreamer qui en bloque parfois la lecture ([#284](https://github.com/dascritch/machincast/issues/284)) : le convertir en FLAC ou en WAV.

Seuls les fichiers ajoutés depuis la liste des sonores sont vérifiés aussitôt : un fichier déposé sur une banque, une séquence ou un événement attend la prochaine [indexation](#indexation-depuis-linterface).

**Stream** : **Nouveau stream** ouvre une [fiche de sonore](#fiche-dun-sonore) vide. L'adresse du flux, ou un feed, est obligatoire. Le stream entre à l'état `actif`.

## États d'un sonore

| État | Sens | Jouable | Comment il en sort |
| --- | --- | --- | --- |
| `aperçu` | Fichier nouvellement trouvé, pas encore vérifié. | non | À sa première vérification réussie, il devient `actif`. |
| `actif` | Sonore en service. | oui, dans sa période de diffusion et sous son maximum de lectures | — |
| `désactivé` | Retiré de l'antenne par l'équipe, dans sa fiche ou la liste. | non | Par l'interface seulement. |
| `expiré` | Maximum de lectures atteint, ou période de diffusion terminée ([Expiration des sonores](antenne.md#expiration-des-sonores)). | non | Par l'interface seulement. |
| `erroné` | Fichier `endommagé` ou `illisible`. | non | Tout seul, quand une vérification trouve le fichier redevenu sain. |
| `non supporté` | Fichier qui n'est pas du son, quelle que soit son extension. | non | Tout seul, quand le fichier est remplacé par un vrai son. L'interface peut aussi le passer `actif` ou `désactivé`. |
| `introuvable` | Fichier `introuvable` : effacé, déplacé, ou sur un disque débranché. | non | Tout seul, quand une vérification retrouve le fichier sain ([#563](https://github.com/dascritch/machincast/issues/563)). L'interface peut aussi le passer `actif` ou `désactivé`. Un fichier déplacé dans le répertoire d'une banque revient comme un nouveau sonore. |

La vérification ne change jamais un sonore `désactivé` ou `expiré` : elle signale seulement un problème de son fichier. Elle ne supprime jamais un sonore.

Un répertoire de banque absent, comme un disque ou un partage réseau pas encore monté, ne fait pas passer ses sonores `introuvable` : la vérification les laisse tels quels, et le dit dans son journal. Ils sont vérifiés de nouveau dès que le répertoire revient.

## Vérification d'un fichier

Chaque vérification d'un fichier donne l'un de ces verdicts :

| Verdict | Signification |
| --- | --- |
| `sain` | Le fichier se lit entièrement. Sa durée est enregistrée. |
| `endommagé` | Le fichier se lit, mais des données manquent : son coupé, fichier tronqué. |
| `non supporté` | Le fichier n'est pas du son, quelle que soit son extension : un texte ou une image renommés en `.mp3`, par exemple. |
| `illisible` | Le fichier est vide, cassé, ou rien n'a pu en être lu. |
| `introuvable` | Aucun fichier à l'emplacement enregistré : il a été effacé ou déplacé. |

Le sonore suit le verdict : `sain` le rend `actif`, `endommagé` ou `illisible` le rend `erroné`, `non supporté` le rend `non supporté`, `introuvable` le rend `introuvable`.

## Tags et métadonnées

Quand un fichier est sain, ses tags remplissent sa fiche :

| Champ de la fiche | Nom technique | Tag lu |
| --- | --- | --- |
| Artiste | `artist` | artiste |
| Titre | `title` | titre |
| Année | `year` | année de sortie |
| Album | `album` | album |
| Artiste de l'album | `album_artist` | artiste de l'album |
| Genre | `genre` | genre |
| Compositeur | `composer` | compositeur |
| Label | `label` | organisation ou éditeur |
| Piste | `track` | numéro de piste |

Les champs suivent les tags du fichier : un tag retiré vide le champ à la vérification suivante. **Un champ modifié à la main dans la fiche n'est plus jamais écrasé** par les tags.

## Fiche d'un sonore

La fiche d'un sonore s'ouvre dans un onglet nommé « Sonore : » suivi de son titre, du nom de son fichier, ou de l'adresse d'un stream.

![La fiche du sonore « Café à minuit » : son état, ses métadonnées dépliées, et ses derniers passages à l'antenne](../captures/fiche-sonore.png)

**Frise** ([#223](https://github.com/dascritch/machincast/issues/223)) : en haut de la fiche d'un fichier, sur toute sa largeur, la [frise](#frise-dun-fichier) montre le fichier tel que l'antenne le jouera. Elle suit aussitôt ce qu'on change dans la fiche, avant même d'enregistrer : crossfades, silences détectés et **Toujours jouer sans les silences en début et en fin**.

**Encarts** : pour garder l'essentiel en vue, **Métadonnées**, **Diffusion**, **Enchainement**, **Relations** et **Fichier** s'ouvrent repliés, leur titre précédé de « ▸ ». Un clic sur le titre les déplie (« ▾ »). Les encarts dépliés sont retenus : la fiche de sonore suivante les montre dépliés de même, même après avoir relancé l'interface.

- **Sonore** : le type, l'emplacement du fichier et sa durée, qui ne se modifient pas, et l'**état** : `actif` ou `désactivé` ; un sonore `expiré`, `erroné` ou `introuvable` peut revenir à `actif`. La liste montre tous les états, ceux qu'on ne peut pas choisir grisés. Un sonore en `aperçu` attend sa vérification. Le bouton **Dossier…** ouvre le dossier du fichier dans le navigateur de fichiers du poste.
- **Métadonnées** : artiste, titre et les autres champs des [tags](#tags-et-métadonnées).
- **Diffusion** :
  - **Artiste et titre** : `Masqués` ou `Affichés` sur la page publique, sauf si l'événement, la séquence ou la banque en décide ([Page publique et masquage](antenne.md#page-publique-et-masquage)) ;
  - **Diffusion à partir du**, **Diffusion jusqu'au** : la période de diffusion, chacune à cocher ; un sonore `actif` dont la diffusion n'a pas commencé le dit en infobulle de son état (« Pas encore diffusé : commence le … »), et reste `actif` : il est joué dès sa date ;
  - **Maximum de lectures** : `illimité` à 0 ([Expiration des sonores](antenne.md#expiration-des-sonores)).
- **Enchainement** :
  - pour un fichier, **Toujours jouer sans les silences en début et en fin**, et le **début** et la **fin détectés**, en secondes, mesurés par l'audit complet et corrigibles à la main ([Silences au début et à la fin](antenne.md#silences-au-début-et-à-la-fin)). Saisis à la main, ils s'appellent **Début** et **Fin** ([#330](https://github.com/dascritch/machincast/issues/330)). Cochés, ils ont chacun un curseur sur la frise, un grand crochet rouge, « [ » pour le début et « ] » pour la fin : le glisser à la souris règle sa case, comme une saisie. Le début ne passe jamais après la fin, ni à la saisie, ni avec les curseurs ; et l'enregistrement refuse un début et une fin qui ne laissent plus de son.
    L'encart nomme aussi les banques qui jouent le sonore sans ses silences détectés, même sa case décochée ([#672](https://github.com/dascritch/machincast/issues/672)) ; seules les banques ont ce réglage ;
  - **Crossfade de début** et **Crossfade de fin**, à cocher, chacun réglé d'un curseur de 0 à la durée maximale des [préférences](prise-en-main.md#préférences), 10 secondes par défaut, sa valeur écrite à droite : décochés, ils viennent de la banque ou des préférences ([Enchaînements](antenne.md#enchaînements)) ; 0 seconde est un crossfade paramétré.
  - **Seuil de crête propre** ([#823](https://github.com/dascritch/machincast/issues/823)), à cocher, en dB de -100 à 0 : au-delà de ce niveau de crête, la dynamique compte comme un pic : le fade-in finit avant le premier, le fade-out commence après le dernier ; décoché, le seuil vient des paramètres du service (`crossfades.peak_limit`, −10 dB par défaut).
  - **Le fade-in, au début détecté** et **Le fade-out, à la fin détectée** ([#823](https://github.com/dascritch/machincast/issues/823)) : « commence », « est en cours » ou « se termine » ; par défaut, « Selon les réglages globaux » suit les paramètres du service. La frise de la fiche les suit aussitôt.
  - **Point propre du fade-in** et **Point propre du fade-out** ([#937](https://github.com/dascritch/machincast/issues/937)), à cocher, en secondes, depuis le début du fichier pour le fade-in et depuis sa fin pour le fade-out : l'instant autour duquel le fondu se place, selon sa position ; décoché, c'est le début ou la fin détectés. Sur la frise de la fiche, la fin du fade-in et le début du fade-out ont chacun un curseur, comme dans la [pré-écoute](#frise-dun-fichier) : le glisser règle et coche le point de son fondu. Quand un curseur de fade se superpose au début ou à la fin joués, la souris prend celui du fade, moins destructif.
- **Stream** : l'**adresse directe** ou un **feed**, et l'**événement de secours** ([Streams](antenne.md#streams)). **Tester le flux** se connecte à l'adresse saisie et dit, par exemple, `Le flux répond : du son arrive, en MPEG-1 Layer 3 (MP3) à 128 kbit/s.` : le type du flux et son débit ([#223](https://github.com/dascritch/machincast/issues/223)), ou pourquoi il ne répond pas. Rien n'est joué à l'antenne.
- **Relations** : les séquences, banques et événements qui citent le sonore ; un double-clic ouvre leur fiche. Une banque dont le sonore sort des durées y a l'icône d'avertissement, avec une infobulle qui dit pourquoi. Un **clic droit** sur une relation propose de retirer le sonore de cette séquence, de cette banque ou de cet événement ([#331](https://github.com/dascritch/machincast/issues/331)) : la relation disparaît de la fiche, et **Enregistrer** retire le sonore de leur liste, partout où il y figure ; **Annuler** la rétablit. Le fichier reste où il est. Si la banque indexe le répertoire du fichier, la fiche prévient d'abord que la prochaine indexation l'y remettra, comme dans la [fiche de la banque](#fiche-dune-banque).
- **Fichier** : le type réel du fichier, son encodage moyen, sa taille, ses dates et sa dernière vérification complète.
- **Derniers passages** : les 50 derniers passages du sonore à l'antenne, avec les alertes et incidents notés pendant chacun.

**Saisi à la main** : chaque champ modifié est noté comme saisi à la main, et la fiche en donne la liste : les tags ne l'écraseront plus.

**Boutons** : **Pré-écoute…** fait écouter le sonore ([Pré-écoute](#pré-écoute)). **Vérification complète** vérifie le fichier en entier et mesure ses silences, sans attendre la prochaine indexation, puis propose de **Rafraîchir** la fiche pour voir le résultat. Un fichier déjà vérifié ainsi, qui n'a pas changé depuis, n'est pas relu : la barre d'état dit `Déjà audité au seuil de -40 dB, fichier inchangé`. Elle peut se lancer même pendant une indexation. Le temps qu'elle tourne, le bouton devient **Vérification…**, la dernière vérification complète dit `en cours…`, et l'artiste, le titre, la durée, le début et la fin détectés, qu'elle va mettre à jour, le disent dans leur infobulle ([#388](https://github.com/dascritch/machincast/issues/388)).

**Ce que la fiche propose**, au-dessus de ses boutons :

- un fichier **jamais vérifié en entier** le dit : ses silences ne sont pas mesurés, et **Vérification complète** le fait tout de suite ;
- des valeurs lues dans le fichier, **saisies à la main** (artiste, titre, métadonnées, durée, début et fin détectés), sont nommées, avec le bouton **Revenir aux valeurs du fichier…** : après confirmation, elles ne sont plus marquées saisies à la main, et la vérification complète relit le fichier pour les remplacer, même s'il avait déjà été vérifié. Le bouton attend que la fiche soit enregistrée ou annulée.

## Pré-écoute

La **fenêtre de pré-écoute** fait écouter un sonore, ou l'antenne, sur le casque de la régie, **jamais sur l'antenne**. Le bouton **Pré-écoute…** d'une fiche de sonore, ou **Affichage → Pré-écoute…**, l'ouvre. Le **clic droit** sur la ligne d'un sonore propose aussi **Pré-écoute…**, en tête du menu ([#226](https://github.com/dascritch/machincast/issues/226)) : dans l'airplay de l'onglet Antenne, la liste des sonores, les éléments d'une séquence ou d'un événement, et les sonores d'une banque. Il pré-écoute le sonore de la ligne cliquée, même au milieu d'une sélection ; une ligne qui ne désigne pas de sonore enregistré (une banque, un fichier déposé pas encore enregistré, un sonore supprimé depuis son passage) ne le propose pas. Un clic sur le [VU-mètre de l'onglet Antenne](prise-en-main.md#vu-mètre-de-lantenne) y charge l'antenne ; **Diffusion → Pré-écoute de l'antenne** la charge et la lance aussitôt ([#245](https://github.com/dascritch/machincast/issues/245)).

Si la carte son de la pré-écoute est **Sortie factice**, dans les [préférences](prise-en-main.md#préférences), page **Audio**, la pré-écoute est désactivée : ses boutons et ses entrées de menu sont grisés, et leur infobulle le rappelle ([#339](https://github.com/dascritch/machincast/issues/339)).

![La fenêtre de pré-écoute, à l'arrêt, chargée sur l'antenne, avec sa sortie : le casque de la régie](../captures/preecoute.png)

- **Lecteur** ([#732](https://github.com/dascritch/machincast/issues/732)) : **Lecture**, au triangle vert, lance la lecture ; pendant la lecture, **Arrêt** prend sa place. Pour un fichier, **Arrêt** est une pause : **Lecture** reprend là où il s'est arrêté, et **↺ Recommencer**, à côté, repart du début. Un stream, l'antenne ou une entrée audio, en direct, n'a pas de pause : **Arrêt** coupe, **Lecture** reprend au présent. Le temps s'affiche en chiffres d'afficheur, comme l'heure de l'onglet Antenne.
- **VU-mètre** : comme celui de l'onglet Antenne, couché : le niveau moyen de chaque canal, et sa crête par-dessus, plus claire, dont un repère garde le maximum 2 secondes ([#796](https://github.com/dascritch/machincast/issues/796)).
- **Informations** : le format, le débit et l'échantillonnage sur une même ligne, et pour un stream la **mémoire tampon**, la même jauge que dans l'onglet Antenne, « 1,2 s sur 7 s » : le son déjà reçu d'avance, sur la mémoire tampon de son feed ; une jauge qui ne reste pas pleine dit un flux qui risque de couper ([#803](https://github.com/dascritch/machincast/issues/803)).
- **Connexion ratée** : la pré-écoute d'un stream dit l'adresse et pourquoi : le code HTTP et son message, « HTTP 404 Not Found », « HTTP 401 Unauthorized », ou, après quelques secondes de recherche, « nom de serveur introuvable », « connexion refusée », « pas de réponse ».
- **Sortie** : le périphérique de pré-écoute ; celui de l'antenne est grisé, et ne peut pas être choisi.
- **Paramètres fins de lecture** ([#823](https://github.com/dascritch/machincast/issues/823)) : sous la frise d'un fichier, un tableau replié que le bouton **▸ Paramètres fins de lecture**, à gauche de **Écouter comme à l'antenne**, déplie. Juste au-dessus du tableau, la case **Toujours jouer sans les silences en début et en fin** est celle de la fiche du sonore ; la pré-écoute comme à l'antenne retire aussi les silences si elle est cochée sur une banque qui contient le sonore. La fiche du sonore, si elle est ouverte, se met à jour à la fermeture de la pré-écoute ou quand vous revenez sur la fenêtre principale. Les colonnes du tableau sont le **début** (fade-in) et la **fin** (fade-out), ses lignes :

![Les paramètres fins de lecture, dépliés sous la frise : le tableau des fondus, la case des silences et les grands crochets rouges des bornes jouées](../captures/preecoute-reglages.png)

  - **Lecture** : le début et la fin détectés, ceux de l'indexeur sauf s'ils sont saisis à la main ; **Valeurs auto** oublie la saisie, et lance la vérification complète du sonore pour les relire. Pendant ce recalcul ([#939](https://github.com/dascritch/machincast/issues/939)), le tableau est grisé, une pastille « Un instant, recalculs en cours » s'affiche au-dessus et les curseurs de la frise ne se prennent plus ; à la fin de l'audit, seules les valeurs de la ligne Lecture ont changé.
  - **Fade** : chaque cellule a deux cases, « Fade-in » ou « Fade-out », et « Auto ». Fade coché, le sonore a un crossfade ; décoché, il n'en a pas (0 seconde), et les cellules dessous sont grisées, la case Auto avec elles.
    Auto coché, le crossfade n'est pas réglé à la main, c'est celui de la banque ou des paramètres du service, et le point, la position et la durée de la colonne sont grisés ; décoché, c'est la durée du curseur de la dernière ligne.
  - **Point de fade** : l'instant autour duquel le fondu se place, depuis le début du fichier pour le fade-in, depuis sa fin pour le fade-out ; par défaut le silence détecté, **Valeurs auto** y revient.
  - **Position du fade** : le fondu se place avant, autour ou après ce point (« commence », « est en cours », « se termine »), comme dans la fiche du sonore ; **Valeurs défaut** suit les paramètres du service.
  - **Durées de fade** : un curseur de 0 à 10 secondes, aucun fade n'étant plus long en radio ; **Valeurs défaut** revient au fade auto.
  La frise change aussitôt, sans rien enregistrer, et montre quatre curseurs qui se glissent à la souris : le début et la fin joués, des crochets rouges « [ » et « ] », règlent la ligne Lecture, la fin du fade-in et le début du fade-out règlent le point de leur côté. Il n'y a pas de bouton « Enregistrer » : les réglages changés s'enregistrent dans le sonore quand la souris quitte le tableau, quand on passe à un autre sonore et quand on ferme la fenêtre, et l'écoute comme à l'antenne les suit aussitôt. **Revenir aux précédents réglages** remet ceux de l'ouverture de la fenêtre. Un stream n'a pas ces réglages.

Il n'y a qu'une fenêtre de pré-écoute : pré-écouter un autre sonore le met à la place du précédent. La fermer arrête la pré-écoute. C'est une fenêtre à part ([#325](https://github.com/dascritch/machincast/issues/325)) : elle a sa propre entrée dans la barre des tâches du bureau, et ne reste pas au-dessus de l'interface quand on revient à celle-ci. Elle se ferme avec l'interface.

**Casque qui ne répond plus.** Au retour d'un écran verrouillé ou mis en veille, le son du poste peut s'interrompre un moment : la pré-écoute s'arrête alors, et dit pourquoi (« Lecture impossible : … »). L'interface reste utilisable ; relancer la lecture une fois le son revenu ([#259](https://github.com/dascritch/machincast/issues/259)). L'économiseur d'écran et le verrouillage de la session peuvent pourtant rester actifs : seule une pré-écoute en cours est à relancer, et la diffusion n'est pas touchée ([#346](https://github.com/dascritch/machincast/issues/346), [Préparer le poste d'antenne](../../../INSTALL.fr.md#préparer-le-poste-dantenne)).

**Lecture qui ne démarre pas** ([#504](https://github.com/dascritch/machincast/issues/504)) : il arrive, rarement, que la lecture d'un fichier reste à `0:00` sans démarrer. Au bout de 2 secondes, la pré-écoute la relance d'elle-même, deux fois au plus, sans rien demander, en gardant la pause et la position choisie sur la frise. Si elle ne démarre toujours pas, elle s'arrête et dit pourquoi (« Lecture impossible : aucun son 2 s après son lancement, après 2 relances »). Chaque relance est notée au journal de l'interface.

### Frise d'un fichier

Un fichier a une **frise** ([#224](https://github.com/dascritch/machincast/issues/224)), qui s'étend sur toute sa durée. Un stream, ou l'antenne, n'en a pas.

![La pré-écoute d'un fichier, en pause : sa forme d'onde, ses silences hachurés aux deux bouts, ses fondus d'entrée et de sortie, et la partie jouée à l'antenne](../captures/preecoute-fichier.png)

- **Forme d'onde** : elle se dessine dès l'ouverture, au fil du décodage du fichier, sans faire attendre la fenêtre. En clair, les **crêtes** du signal ; par-dessus, plus foncé, son **niveau moyen** ([#223](https://github.com/dascritch/machincast/issues/223)) : un passage fort mais peu dense a des crêtes hautes et un niveau moyen bas.
- **Silences** au début et à la fin, tels que la dernière vérification complète les a mesurés ([Silences au début et à la fin](antenne.md#silences-au-début-et-à-la-fin)) : **hachures serrées** s'ils sont retirés à l'antenne, **hachures pâles** s'ils y sont joués. Un fichier jamais vérifié le dit, sous la frise : « silences jamais mesurés ».
- **Fondus** : le crossfade de début monte, celui de fin descend, placés autour des silences retirés selon les [positions des fondus](antenne.md#silences-au-début-et-à-la-fin) ([#234](https://github.com/dascritch/machincast/issues/234)) ; l'infobulle dit la position (« se termine au début détecté »). Un fondu qui déborde du fichier part, ou s'arrête, en cours de route. Un crossfade non renseigné dans la fiche est celui des préférences, marqué « (défaut) » dans l'infobulle.
- **Tête de lecture** : un clic sur la frise y place la lecture, comme un glissement une fois relâché. Les flèches du clavier la déplacent d'une seconde. L'infobulle nomme ce qui est sous la souris.

Sous la frise :

- **Joué à l'antenne** : où commence et où finit ce qui passera à l'antenne, et sa durée ;
- **Début joué** lance la lecture au début de cette partie ; **Fin jouée**, 5 secondes avant le fondu de sortie, pour entendre arriver l'enchaînement ;
- **Écouter comme à l'antenne**, cochée à l'ouverture de la fenêtre ([#823](https://github.com/dascritch/machincast/issues/823)), ne joue que cette partie, avec ses fondus ; décochée, la pré-écoute joue tout le fichier à plein volume. Le bouton **Paramètres fins de lecture** est juste à sa gauche.

La frise suit les réglages fins de lecture avant même de les enregistrer, mais pas ceux de la fiche : enregistrer la fiche avant de pré-écouter un réglage. Elle ne connaît pas la banque par laquelle passera le sonore : une banque qui impose ses crossfades n'y apparaît pas. Une banque qui retire les silences, si elle contient le sonore, les retire dans la pré-écoute comme à l'antenne. Sur l'onglet Antenne, la même frise montre le sonore en cours et le prochain, tels que l'antenne les joue, règles de leur banque comprises ([Antenne](prise-en-main.md#antenne)).

## Fiche d'une banque

La fiche d'une banque s'ouvre dans un onglet nommé « Banque : » suivi de son nom ; **Nouvelle banque** ouvre une fiche vide.

![La fiche de la banque « Musique rotation lourde » : son mode aléatoire, ses crossfades, son répertoire indexé et ses sonores](../captures/fiche-banque.png)

| Champ | Rôle |
| --- | --- |
| Nom interne | Obligatoire, et propre à la banque. |
| Nom public | Facultatif. Affiché sur la page publique à la place de l'artiste et du titre masqués, si l'événement et la séquence n'en ont pas. |
| Mode | `Ordre descendant du tableau des sonores` : les sonores passent dans l'ordre de la liste, de haut en bas. `Ordre ascendant du tableau des sonores` ([#535](https://github.com/dascritch/machincast/issues/535)) : de bas en haut. `A→Z du nom de fichier` et `Z→A du nom de fichier` : dans l'ordre du nom des fichiers, ou dans l'ordre inverse ([#454](https://github.com/dascritch/machincast/issues/454)). `Aléatoire` : au hasard ([Quel sonore une banque fournit](antenne.md#quel-sonore-une-banque-fournit)). |
| Artiste et titre | `Masqué par le nom public de la banque` ou `Affichés` sur la page publique, sauf si l'événement ou la séquence en décide ; `Hérité du sonore` laisse décider le sonore. |
| Ne pas répéter | La banque ne passe jamais deux fois de suite. |
| Détection de silence | Cochée, les sonores joués par la banque le sont sans leurs silences ([Silences au début et à la fin](antenne.md#silences-au-début-et-à-la-fin)). |
| Durée minimale, durée maximale des sonores | Facultatives : pour ne pas confondre un mix, une chanson et une publicité. Un sonore qui en sort est marqué dans cette fiche seulement, avec une infobulle (« 3:20 : plus court que le minimum de la banque, 3:30. »), et la prochaine indexation l'en retire, même ajouté à la main. Un nouveau fichier qui en sort n'y entre jamais. |
| Crossfade de début, crossfade de fin | Pour les sonores joués par la banque : `Garder ceux des sonores` ; `Appliquer si le sonore n'en a pas` ; `Imposer à tous les sonores`. |
| Fade-in près d'une crête, fade-out près d'une crête | Facultatifs ([#823](https://github.com/dascritch/machincast/issues/823)) : pour les sonores joués par la banque, `Forcer` garde le crossfade sans tenir compte des pics, `Interdire` le supprime, `Selon les réglages du sonore et globaux` (par défaut) laisse décider le seuil de crête du sonore, ou celui des paramètres du service (`crossfades.peak_limit`, −10 dB par défaut). |

**Répertoires indexés** : les fichiers de ces répertoires, et de leurs sous-répertoires, rejoignent la banque à chaque indexation ([Alimenter une banque par ses répertoires](#alimenter-une-banque-par-ses-répertoires)). **➕ Ajouter un répertoire…** ouvre le sélecteur de répertoires ; on peut aussi y déposer des dossiers. **➖ Retirer le répertoire** retire celui qui est choisi. Rien n'est indexé à l'enregistrement : les fichiers d'un nouveau répertoire arrivent à la prochaine indexation.

**Sonores** : chaque sonore, avec sa durée, son état et son emplacement. Une grande banque ne montre d'abord que ses 1 000 premiers sonores, dans son ordre ; arriver au bas de la liste charge les suivants ([#383](https://github.com/dascritch/machincast/issues/383)). Tant que tous ne sont pas montrés, le titre de la liste le dit : « Sonores : 1000 montrés sur 30000, la suite se charge en descendant ». Ce nombre se règle dans les [préférences](prise-en-main.md#préférences), page **Interface**. L'avertissement en haut de la fiche compte aussi les sonores pas encore montrés ; **➕ Ajouter des sonores…** et le dépôt de fichiers chargent d'abord toute la banque, puisqu'ils ajoutent en fin de liste. Enregistrer une fiche dont on n'a pas touché aux sonores ne les réécrit pas.

**Banque sans sonore actif** ([#328](https://github.com/dascritch/machincast/issues/328)) : la fiche le dit en haut, sur un liseré orange : la banque ne fournit rien, et l'élément qui l'appelle passe à son élément suivant. De même pour une banque qui a des sonores erronés ou non supportés, que la diffusion ne joue pas. Ce n'est qu'un avertissement : la banque s'enregistre. L'avertissement suit les sonores ajoutés, retirés, activés ou désactivés, avant même l'enregistrement.

- **Ordre** : dans l'ordre du tableau, descendant ou ascendant, un sonore se déplace par glisser-déposer, ou avec **↥ Monter** et **↧ Descendre**, qui déplacent ensemble tous les sonores choisis. En mode aléatoire, l'ordre ne compte pas.
- **Filtrer…**, au-dessus des sonores ([#393](https://github.com/dascritch/machincast/issues/393)) : ne montre que les sonores dont une colonne contient le texte tapé, sans tenir compte des majuscules ni des accents, emplacement compris ; le titre du groupe dit alors « Sonores : 1 affichés sur 4 ». Le filtre cherche dans tous les sonores de la banque, même ceux pas encore chargés. Tant qu'il est rempli, l'ordre ne se change pas : **Monter**, **Descendre** et le glisser-déposer attendent qu'il soit vidé.
- **Trier**, en mode aléatoire seulement : un clic sur le titre d'une colonne trie les sonores selon elle, pour les parcourir ; la durée se trie dans l'ordre des durées. Dans l'ordre du tableau, descendant ou ascendant, qui est celui de la diffusion, les titres ne trient pas, et passer du mode aléatoire à l'ordre du tableau rend aux sonores leur ordre d'avant le tri : un tri n'est jamais enregistré comme ordre de la banque.
- **➕ Ajouter des sonores…** ouvre la liste des sonores en base ; **déposer des fichiers** les ajoute en fin de liste, comme nouveaux sonores `aperçu` s'ils ne sont pas encore en base.
- **➖ Retirer le sonore** retire le sonore choisi de la banque. Si son fichier est dans l'un des répertoires de la banque, un avertissement rappelle que **la prochaine indexation l'y remettra** : **➖ Retirer quand même**, **Ouvrir le dossier** du fichier pour l'en déplacer, ou **Annuler**. Le sonore reste en base.
- **Plusieurs sonores** se choisissent avec <kbd>Ctrl</kbd> ou <kbd>Maj</kbd> ; le clic droit propose **Pré-écoute…** du sonore cliqué, puis **Activer** et **Désactiver**, enregistrés avec le reste de la fiche, puis **Copier** et **Coller**.
- **Copier et coller** ([#129](https://github.com/dascritch/machincast/issues/129)) : <kbd>Ctrl</kbd>+<kbd>C</kbd>, ou **Copier** au clic droit, copie les sonores choisis ; <kbd>Ctrl</kbd>+<kbd>V</kbd>, ou **Coller**, les ajoute à une autre banque, ou à la liste de lecture d'un événement ou d'une séquence, et colle de même ce qui a été copié de ces listes ou de la [recherche](prise-en-main.md#rechercher). Dans l'ordre du tableau, les sonores collés vont après le sonore choisi ; sinon, en fin de liste. Une banque ne contient que des sonores, chacun une fois : une banque ou une séquence copiée est laissée de côté, un sonore déjà dans la banque n'est pas collé une seconde fois, et la fiche le dit. Rien n'est en base avant **Enregistrer**.
- **Couper et tout sélectionner** ([#528](https://github.com/dascritch/machincast/issues/528)) : <kbd>Ctrl</kbd>+<kbd>X</kbd>, ou **Couper** au clic droit, copie les lignes choisies puis les retire, prêtes à être collées ailleurs ; **Tout sélectionner**, au clic droit ou par <kbd>Ctrl</kbd>+<kbd>A</kbd>, choisit toutes les lignes. Le menu **Tableau** propose les mêmes actions.
- **Ouvrir un sonore** : un double-clic ouvre sa fiche dans un autre onglet.

## Alimenter une banque par ses répertoires

Alimenter une banque se limite à déposer des fichiers dans l'un de ses répertoires, puis à lancer une [indexation](#indexation-depuis-linterface) :

- **Sous-répertoires** : ils sont tous parcourus. Les fichiers cachés, dont le nom commence par un point, sont ignorés, comme ceux qui ne sont pas sonores (pochettes, textes…).
- **Nouveau fichier** : il devient un sonore `aperçu`, ajouté **en fin de liste** de la banque, puis vérifié dans la même indexation.
- **Fichier déjà connu** : il n'est jamais enregistré deux fois, même trouvé par plusieurs banques ; il rejoint chaque banque dont il n'est pas encore membre.
- **Sonore retiré à la main** : tant que son fichier reste dans l'un des répertoires de la banque, l'indexation suivante l'y **remet**. Pour l'en retirer durablement, déplacer le fichier hors de ses répertoires.
- **Durées de la banque** : un nouveau fichier n'entre dans la banque que s'il respecte sa durée minimale et sa durée maximale ; sinon, l'indexation n'en dit rien. Chaque indexation retire de la banque les sonores qui en sortent, même ajoutés à la main. Le sonore reste en base, dans ses autres banques et listes.
- **Fichier déplacé** : à son nouvel emplacement, c'est un nouveau sonore ; l'ancien passe `supprimé`.

## Indexation depuis l'interface

L'**indexation** enregistre les fichiers déposés dans les répertoires des banques, et vérifie les sonores. Le menu **Maintenance** la lance :

- **Indexation rapide** : les nouveaux fichiers des banques sont enregistrés et vérifiés, ceux qui ont changé sont revérifiés, et la présence des autres est contrôlée. À lancer après avoir déposé des fichiers ; sur l'ordinateur de l'antenne, elle passe aussi d'elle-même toutes les heures, et l'audit complet chaque jour ([#455](https://github.com/dascritch/machincast/issues/455), [Tâches](prise-en-main.md#préférences)).
- **Audit complet** : tous les fichiers sont vérifiés en entier, et leurs silences mesurés. Plus long, il repère aussi un fichier abîmé sans que sa date ni sa taille aient changé. À lancer après la première indexation, puis de temps en temps ; changer le seuil de silence dans les préférences le lance tout seul.

Pour ne vérifier que quelques sonores en entier, sans tout auditer, le clic droit dans les listes Sonores ou Banques propose **Demander un audit complet** : la prochaine indexation, même rapide, s'en charge ([Agir sur plusieurs sonores ou banques](listes.md#agir-sur-plusieurs-sonores-ou-banques)).

L'indexation tourne dans sa propre fenêtre, qui montre ligne par ligne chaque sonore vérifié, les anomalies, puis le bilan : « Indexation rapide terminée : 2 nouveaux sonores, 0 rattachement, 0 retrait ; 2 sonores vérifiés ; 0 erroné, 0 non supporté, 0 supprimé, 0 rétabli, 2 sortis d'aperçu. ». L'interface reste utilisable, et peut même être fermée. Une indexation rapide et un audit complet peuvent tourner en même temps, mais pas deux du même genre : l'entrée du menu reste grisée tant que la sienne tourne. Un sonore dont la vérification plante ou dure plus de 10 minutes est signalé en **incident** dans la fenêtre, laissé tel quel, et l'indexation passe au suivant. Fermer sa fenêtre pendant l'indexation propose de l'arrêter après le fichier en cours : le travail fait est gardé. À la fin, **Affichage → Rafraîchir les onglets** (<kbd>F5</kbd>) montre ses changements.

### Statut des indexations

**Maintenance → Statut des indexations…** ouvre une fenêtre qui dit où en sont les indexations ([#392](https://github.com/dascritch/machincast/issues/392)) :

| Ligne | Ce qu'elle compte |
| --- | --- |
| Répertoires à scanner | Les répertoires des banques que l'indexation n'a pas encore parcourus depuis son dernier démarrage. Un répertoire qui alimente plusieurs banques compte une fois. |
| Répertoires scannés | Ceux qu'elle a parcourus jusqu'au bout depuis son dernier démarrage. |
| Sonores détectés | Tous les sonores fichiers qui ne sont pas supprimés. |
| Sonores à l'indexation sommaire | Ceux qui ont été vérifiés (type et décodage), sans audit complet. |
| Sonores à l'indexation complète | Ceux qui ont eu un audit complet, silences mesurés. |

Sous les nombres, deux camemberts : les répertoires, scannés ou à scanner ; les sonores, à l'audit complet, à l'indexation sommaire, ou pas encore indexés. La fenêtre se met à jour toutes les deux secondes : laissée ouverte pendant une indexation, elle en suit l'avancée. Son bas dit depuis quel démarrage de l'indexation les répertoires comptent comme scannés.

## Feeds

Un **feed** est une adresse de flux réutilisable, souvent en ligne par intermittence, comme le studio mobile de la radio : plusieurs streams peuvent le suivre. **Affichage → Ouvrir l'onglet Feeds** en donne la liste ; **Nouveau feed** ouvre une fiche vide.

- **Nom** et **Adresse** : obligatoires. Une nouvelle adresse vaut aussitôt pour tous les streams qui suivent le feed.
- **Mémoire tampon**, de 2 à 10 secondes, 2 par défaut ([#351](https://github.com/dascritch/machincast/issues/351)) : le stream attend qu'elle soit pleine pour jouer. Courte, il démarre vite, mais elle risque d'être insuffisante si le réseau est irrégulier, et le flux coupe ; longue, il tient mieux, mais met plus de temps à démarrer, et à redémarrer après une coupure. Elle vaut au prochain démarrage des streams du feed. Pour prendre l'antenne sans blanc, le stream se charge, muet, 30 secondes avant son heure : sa mémoire tampon est déjà pleine quand il commence. Seuls le premier démarrage de la diffusion et la reprise après une coupure attendent qu'elle se remplisse. À l'antenne, l'onglet Antenne montre son remplissage sous l'adresse du stream.
- **Authentification** ([#804](https://github.com/dascritch/machincast/issues/804)) : pour un flux privé, **Compte et mot de passe**, ou **En-tête HTTP à jeton**, le nom de l'en-tête (Authorization par défaut) et sa valeur, comme `Bearer` suivi du jeton. Le secret est chiffré en base avec la clé de `machincast.toml` ; laissé vide, marqué « inchangé », il garde celui enregistré. L'œil à côté le révèle : si le service de diffusion est installé, une fenêtre explique d'abord qu'il faut taper le mot de passe de sa session, celui qui ouvre le poste, pas celui du flux. La diffusion et la pré-écoute s'authentifient ainsi.
- **Adresses de secours** ([#805](https://github.com/dascritch/machincast/issues/805)) : d'autres adresses du même flux, essayées dans l'ordre quand l'adresse du feed ne donne aucun son, par exemple un relais. **+** en ajoute une, **−** retire celle choisie, les flèches changent l'ordre, et un double-clic change une adresse. La diffusion reste sur la première qui donne du son, et le journal note chaque adresse laissée ; la pré-écoute dit l'adresse de secours qu'elle joue.
- **Pré-écoute…** ([#803](https://github.com/dascritch/machincast/issues/803)) : ouvre la [pré-écoute](#pré-écoute) sur le flux tel que la fiche le règle, même pas encore enregistré, avec sa mémoire tampon : sa jauge montre si elle se remplit, et une connexion ratée dit pourquoi. Elle remplace **Tester le flux**.
- **Streams qui le suivent** : un double-clic ouvre leur fiche.
- **Clic droit sur un feed**, dans la liste : **Pré-écoute…** de son stream, et la coupure de l'antenne par lui ([Interrompre l'antenne](antenne.md#interrompre-lantenne), [#323](https://github.com/dascritch/machincast/issues/323)).
- **❌ Supprimer…** : un feed qu'un stream suit ne se supprime pas ; la fiche nomme ces streams, qui doivent d'abord choisir une autre adresse.

**Feed d'une entrée audio** ([#623](https://github.com/dascritch/machincast/issues/623)) : chaque entrée audio des **Paramètres du service**, page **Audio** ([Préférences](prise-en-main.md#préférences)), a son feed, et un stream qui le suit, à son nom, créés à l'enregistrement. Ce stream s'insère dans un événement, ou coupe l'antenne, comme un autre : il fait entendre l'entrée, un studio par exemple, jusqu'à la fin de son événement. Son adresse, `input:` suivi du périphérique de l'entrée, ne se saisit pas dans une fiche : sa fiche montre l'**entrée audio** à la place de l'adresse, sans mémoire tampon ni test ; son nom se change dans les Paramètres du service, et renomme le feed. Une entrée retirée des paramètres garde son feed, et sa fiche le signale. Une entrée que le poste ne voit pas, débranchée par exemple, est un flux tombé : l'événement de secours du stream joue.
