# Pousser les informations de l'antenne

Nos partenaires affichent ce que diffuse la radio : le prestataire du RDS sur les postes FM et DAB+, un site, une application.
Le plugin « Push » leur envoie, à chaque changement d'événement ou de titre, les documents que l'on écrit soi-même, XML, JSON, HTML ou texte, et des fichiers du poste, comme l'image de l'émission en cours.
Il publie aussi la grille des émissions, en calendrier ou en tableau HTML, à chaque changement de la grille, et prévient par e-mail, par Signal ou dans Slack d'un [incident à l'antenne](#être-prévenu-dun-incident), ou en envoie le [bilan chaque jour](#recevoir-le-bilan-du-jour).

Menu **Plugins**, **Push**.
L'onglet **Alertes** suffit pour [être prévenu d'un incident](#être-prévenu-dun-incident).
Les deux autres portent deux notions, à régler dans cet ordre ; dans chacun, le formulaire n'apparaît qu'une fois une destination ou une publication créée, ou choisie dans la liste :

- une **destination** dit où et comment envoyer : une adresse chez un partenaire, par exemple ;
- une **publication** dit quoi envoyer, et quand : ses documents, son déclencheur, et les destinations qui les reçoivent.

Une même destination sert à plusieurs publications : une seule adresse reçoit le document de l'antenne, et le calendrier de la grille.

## Créer une destination

Onglet **Destinations**.

1. **➕ Nouvelle destination…**, puis le nom qu'on lui donne pour s'y retrouver, par exemple « site web » ou « RDS FM » ; il se change ensuite dans le champ **Nom**.
2. Régler :
	- **Mode d'envoi** : **HTTP**, vers l'adresse d'un partenaire, ou un mode qu'[un autre plugin ajoute](#ajouter-un-mode-denvoi) ;
	- **Adresse** : celle que donne le partenaire, `https://…` ; `{filename}` y devient le nom du fichier de chaque document, `https://rds.example/push/{filename}`, car chaque document part dans sa propre demande ;
	- **Méthode**, `POST` ou `PUT` ;
	- **Authentification** : aucune, **Identifiant et mot de passe**, **Jeton**, ou **En-têtes libres**, un par ligne, `X-Api-Key: …` ;
	- **Tentatives** et **Attente entre les tentatives** : 3 tentatives, à 10 secondes l'une de l'autre, par défaut.
3. **Tester la destination** envoie un petit document d'essai, `machincast_test.json`, et dit dans une fenêtre si la communication passe, avant même de créer une publication.
	L'envoi part du service de diffusion, comme les vrais : l'essai vaut pour eux, et demande que la diffusion tourne.
4. **Enregistrer**.

L'onglet ne montre que les champs utiles : l'identifiant et le mot de passe pour **Identifiant et mot de passe**, le jeton pour **Jeton**, les en-têtes pour **En-têtes libres**.
Le mot de passe, le jeton et la valeur des en-têtes sont enregistrés chiffrés, et ne sont jamais réaffichés : un champ laissé vide garde ce qui est enregistré.
Sans la clé des secrets, que l'installation de MachinCast crée, la fenêtre refuse de les enregistrer, et le dit.

## Changer une destination

Une destination enregistrée vaut aussitôt, sans rien redémarrer :

- un envoi qui attendait sa tentative suivante part à la nouvelle adresse, par le nouveau mode d'envoi et avec les nouveaux secrets ;
- au prochain changement de titre ou d'événement, tous les documents de ses publications repartent vers elle, même ceux qui n'ont pas changé : l'adresse nouvelle les reçoit tout de suite ;
- une destination supprimée, par **❌ Supprimer**, ne reçoit plus rien, même un envoi qui attendait ; la question posée avant de la supprimer dit les publications qui lui envoient leurs documents.

Une destination qui échoue n'accumule pas d'envois : ceux d'une publication qui attendent sont remplacés par les plus récents.

## Ajouter un mode d'envoi

Un autre plugin peut ajouter un mode d'envoi au choix **Mode d'envoi**, avec ses propres champs.
Les uns déposent les documents, chacun sous son nom, à la place du précédent :

- [Implant PHP pour Push](../../php_implant/doc/implant-php.md) : sur un site, par un petit script PHP ;
- [Répertoire pour Push](../../push_filesystem/doc/repertoire.md) : dans un répertoire du poste, ou d'un partage NFS qui y est monté ; sans répertoire, un essai, dans `/tmp` ;
- [SFTP pour Push](../../push_sftp/doc/sftp.md) : sur un serveur, par SFTP ;
- [Partage Windows pour Push](../../push_samba/doc/samba.md) : sur un partage Windows ou Samba, comme celui d'un NAS ;
- [Stockage S3 pour Push](../../push_s3/doc/s3.md) : dans un espace de stockage S3, celui d'Amazon ou d'un autre hébergeur.

Les autres en font un [message](#envoyer-un-message) :

- [E-mail pour Push](../../push_email/doc/e-mail.md) : par e-mail ;
- [Bluesky pour Push](../../push_bluesky/doc/bluesky.md) : sur Bluesky ;
- [Mastodon pour Push](../../push_mastodon/doc/mastodon.md) : sur Mastodon ;
- [Signal pour Push](../../push_signal/doc/signal.md) : par Signal, à des personnes ou à un groupe ;
- [Slack pour Push](../../push_slack/doc/slack.md) : dans un canal Slack.

Si le plugin d'un mode n'est pas activé, ses destinations gardent leurs réglages et leurs secrets, mais n'envoient plus rien.
L'incident `push failed` et le menu **Plugins** le disent : « le plugin du mode d'envoi « implant » n'est pas activé ».
L'activer dans les **Paramètres du service…**, onglet « Plugins », suffit pour qu'elles repartent au redémarrage de la diffusion.

## Envoyer un message

Un e-mail ou une publication sur un réseau social se lit une fois : l'envoyer deux fois se verrait.
Une destination de cette sorte ne reçoit donc que ce qui change :

- un message part quand le contenu de sa publication change, avec tous ses documents, même si un seul a changé ;
- **rien ne part au démarrage de la diffusion**, ni pour une publication ou une destination toute neuve : le premier message est celui du changement suivant ;
- une destination modifiée ne fait rien renvoyer ;
- un message qui n'a pas pu partir, après ses tentatives, est abandonné : plus tard, il serait faux.

Une publication d'[incidents](#être-prévenu-dun-incident) suit d'autres règles : elle n'oublie rien.

Ses documents le composent :

| Document | Dans le message |
| --- | --- |
| `.txt` | Le texte. Plusieurs se suivent, séparés d'une ligne vide. |
| `subject.txt` | L'objet, pour un e-mail ; un autre mode l'ignore. |
| `.jpg`, `.jpeg`, `.png`, `.webp` | Une image. |
| `.txt` du même nom qu'une image, `affiche.txt` pour `affiche.jpg` | La description de l'image, pour qui ne la voit pas ; elle n'est pas dans le texte. |

Le modèle **Émission à l'antenne, en message** donne un premier texte, « 📻 La matinale, 07:00 → 09:00 ».
Un template qui ne rend rien ne publie rien : `{% if event(0).name != "Nuit" %}…{% endif %}` n'annonce pas « Nuit ».

⚠ `title(0)` change à chaque morceau : sur un réseau social, préférer `event(0)`, l'émission.

## Être prévenu d'un incident

MachinCast peut écrire à la direction d'antenne dès qu'un incident est noté : un blanc, un plantage, une lecture bloquée, un envoi refusé.
Tout se règle dans l'onglet **Alertes**, le premier de la fenêtre.

![L'onglet Alertes : trois contacts, et quand les prévenir](../illustrations/screen-alerts.png)

1. **➕ Nouveau contact**, puis son canal : e-mail, Signal ou Slack, selon les plugins activés, [E-mail pour Push](../../push_email/doc/e-mail.md), [Signal pour Push](../../push_signal/doc/signal.md) ou [Slack pour Push](../../push_slack/doc/slack.md).
	Lui donner un nom, comme « Astreinte » : l'onglet **Destinations** s'ouvre, pour son adresse.
2. **Enregistrer** ramène aux alertes, où cocher quand le prévenir :
	- **Début** : dès qu'un incident est noté ;
	- **Fin** : quand tout est rentré dans l'ordre, ce qui évite un déplacement pour rien ;
	- **Bilan quotidien** : chaque jour, ce qui s'est passé depuis la veille.
3. **Tester le contact** lui envoie un petit message d'essai.

Une coche est enregistrée aussitôt.
Un réseau social n'est pas proposé : un incident n'a pas à être public.

À l'usage :

- le premier message part 10 à 20 secondes après l'incident, avec ceux qui l'ont suivi aussitôt ;
- seuls les incidents partent, pas les alertes ni les informations de l'onglet des incidents, ni la [fin d'un incident](#la-fin-dun-incident), qui a sa coche ;
- **rien n'est perdu** : un message refusé, ou la diffusion redémarrée, et ses incidents partent avec les suivants, sans jamais répéter ceux qui sont arrivés ;
- un contact tout juste coché ne reçoit pas les incidents d'avant, et un incident de plus d'un jour ne part plus ;
- les messages partent même quand Machin player est arrêté, tant que le service des envois tourne.
	Un poste éteint, ou sans réseau, ne peut prévenir personne : l'incident part à son retour.

### La fin d'un incident

Deux incidents ont une fin : un blanc entendu à l'antenne, quand le son revient, et un flux tombé, quand il reprend.
Le message en donne la durée.
Un plantage ou un fichier illisible n'en ont pas : rien ne part.

### Changer le texte ou l'en-tête

Une colonne est une publication, que la première coche crée dans l'onglet **Publications** : `alerte`, `fin` et `bilan`.
Leurs documents se modifient comme les autres : `subject.txt` est l'objet de l'e-mail, l'autre le texte du message.
**Au plus un envoi toutes les** y règle l'intervalle entre deux messages, 5 minutes par défaut : les incidents d'entre-temps partent ensemble, dans le suivant.

Pour un texte différent selon le contact, créer une autre publication, au déclencheur **À chaque incident** ou **À la fin d'un incident**.
Les modèles de **➕ Ajouter un document…** donnent l'objet et le texte.

⚠ Un incident peut citer un emplacement de fichier ou une adresse : ne pas cocher une destination publique, comme Mastodon ou Bluesky.

| Balise | Ce qu'elle donne |
| --- | --- |
| `incidents()` | Les incidents à dire, à parcourir : `{% for incident in incidents() %}…{% endfor %}` ; `{{ incidents() \| length }}`, leur nombre. |
| `incident.at` | Quand il a été noté, à écrire avec un filtre : `hour`, `short_date`… |
| `incident.kind`, `incident.message` | Sa nature et son texte, comme dans l'onglet des incidents. |
| `incident.level` | « incident » ou « alerte » ; la fin d'un blanc est une « info ». |

## Recevoir le bilan du jour

Chaque jour, MachinCast peut envoyer la liste des incidents, avec leur fin, et des alertes des dernières 24 heures : cocher **Bilan quotidien** dans l'onglet **Alertes**.

Dans sa publication, `bilan`, **Envoyer aussi un jour sans incident ni alerte** est décochée par défaut : cochée, le message dit « rien à signaler », et son absence dit que quelque chose ne va pas.

Le bilan part à l'heure de la tâche quotidienne, 10:00 par défaut, réglée dans **Fichier → Paramètres du service…** ; elle vaut au redémarrage de la diffusion.
Le poste éteint à cette heure, il part à son retour ; refusé par la destination, il repart 5 minutes plus tard.
Le premier bilan d'une publication toute neuve part à la prochaine heure, pas tout de suite.
Il a les mêmes balises qu'un [incident](#être-prévenu-dun-incident).

## Créer une publication

Onglet **Publications**.

1. **➕ Nouvelle publication…**, puis son nom, par exemple `emission`. Elle commence avec un document d'exemple, `onair.xml`.
2. **Déclencheur** : **À chaque changement d'événement ou de titre**, pour l'antenne, **À chaque changement de la grille, et chaque heure**, pour la [grille](#publier-la-grille-dans-un-agenda), **À chaque incident** ([être prévenu d'un incident](#être-prévenu-dun-incident)), ou **Chaque jour, le bilan des incidents** ([recevoir le bilan du jour](#recevoir-le-bilan-du-jour)).
3. **Destinations** : cocher celles qui la reçoivent.
4. **Documents** : **➕ Ajouter un document…**, un **Document vide** ou un modèle à adapter (**Antenne, en XML**, **Grille, en iCalendar**, **Grille, en HTML**), son nom de fichier, puis, le document choisi dans la liste :
	- **Le template donne** : **Le document**, rendu tel quel, ou **Le chemin d'un fichier du poste, envoyé tel quel**, par exemple l'image de l'émission en cours, `/srv/images/{{ event(0).internal_name }}.jpg` ;
	- **Type de contenu**, par exemple `application/xml`, `application/json`, `text/html; charset=utf-8` ou `image/jpeg` ;
	- **Encodage**, le jeu de caractères du document, `UTF-8` par défaut : `UTF-8 avec BOM`, `UCS-2`, `UCS-2 avec BOM`, `UTF-16`, `UTF-16 avec BOM`, `ISO-8859-15` pour un équipement ancien, `ISO-8859-1` et `Windows-1252` (gardés pour les publications déjà réglées avec eux), `US-ASCII` (7 bits) ou `MS-DOS CP437`.
		Un caractère que le jeu n'a pas devient `?`, ou `�` (U+FFFD, le caractère de remplacement d'Unicode) en UCS-2, qui sait l'écrire.
		Les jeux à deux octets s'écrivent dans l'ordre des octets du réseau (gros-boutiste) ; le BOM est la marque `U+FEFF` mise au début.
		L'UCS-2 ne connaît que les caractères du plan de base : un emoji y devient `�`, alors que l'UTF-16 l'écrit en paire de substitution ;
	- **Échappement**, ce que fait le filtre `xml` du template : **Minimal**, par défaut, n'échappe que `&`, `<`, `>` et `"` ; **Aucun** laisse le texte tel quel ; **Étendu** échappe aussi `'` et écrit chaque caractère hors de l'ASCII en entité numérique (le tiret cadratin devient `&#8211;`), pour un document dont le jeu de caractères ne les contient pas ;
	- **Template** (ci-dessous).
5. **Enregistrer**. MachinCast prend la publication à son prochain envoi.

Pour une même publication, on peut ainsi pousser, à chaque émission, un XML, un JSON, un HTML et l'image de l'émission.
Un nom de fichier que le mode d'envoi d'une destination cochée refuserait est refusé à l'enregistrement.
**❌ Supprimer**, sous la liste des publications, supprime après confirmation la publication choisie, ses documents et leurs templates.

## Écrire le template

Le template est un document Jinja2, dans la fenêtre, ou dans l'éditeur de texte du poste par **Éditer dans un éditeur externe** : chaque enregistrement du fichier revient dans la fenêtre.

```xml
<?xml version="1.0" encoding="UTF-8"?>
<onair>
	<event>{{ event(0).name | xml }}</event>
	<from>{{ event(0).start | hour }}</from>
	<title>{{ title(0).name | xml }}</title>
	<next>{{ title(-1).name | xml }}</next>
</onair>
```

| Balise | Ce qu'elle donne |
| --- | --- |
| `event(0).name` | Le nom public de l'événement en cours, sinon son nom interne. |
| `event(-1).name`, `event(1).name` | Celui de l'événement suivant, du précédent ; `event(2)`, celui d'avant. |
| `event(0).start`, `event(0).end` | Le début et la fin de l'événement, à écrire avec un filtre : `hour`, `iso` ou `date`. |
| `title(0).name` | Le titre en cours, comme la page publique l'affiche : « Artiste – Titre », ou le nom public qui le masque. |
| `title(-1).name`, `title(-2).name`… | Le prochain sonore, et ceux qui le suivent, que MachinCast a prévus. |
| `title(1).name`, `title(2).name`… | Les titres passés. |
| `title(0).artist`, `title(0).title` | L'artiste et le titre seuls, vides quand ils sont masqués. |
| `title(0).start`, `title(0).end`, `title(0).duration` | Le début, la fin prévue, la durée en secondes. |
| `now`, `channel` | L'heure de l'envoi, le nom de la publication. |

Un rang inconnu, ou un champ vide, s'écrit vide.

| Filtre | Ce qu'il fait |
| --- | --- |
| `xml` | Échappe le texte pour XML et HTML, selon l'**Échappement** du document : `Tom & Jerry` devient `Tom &amp; Jerry`. |
| `json` | Écrit le texte en chaîne JSON, guillemets compris : `{"title": {{ title(0).name \| json }}}`. |
| `charset("iso-8859-15")` | Réduit le texte à ce jeu de caractères : chaque caractère qu'il n'a pas devient `?`. |
| `hour`, `iso`, `date` | Une heure, `07:00`, en ISO 8601, ou le jour, `2026-12-01`. |

Les filtres de Jinja2 servent aussi : `default("…")`, `upper`, `truncate(64)`…

## Publier la grille dans un agenda

La grille des émissions et des spéciaux se publie en calendrier, pour que les animateurs l'aient dans l'agenda de leur ordiphone, et en tableau, pour le site.

1. Une destination qui dépose les fichiers là où un agenda peut les lire : sur notre site, par l'[implant PHP](../../php_implant/doc/implant-php.md), par exemple.
2. **➕ Nouvelle publication…**, `grille`, au déclencheur **À chaque changement de la grille, et chaque heure**, cochée vers cette destination.
	**Grille publiée** règle jusqu'où va la grille, en jours à venir, du début du jour : 14 par défaut, de 1 à 92 ; elle part toujours du premier jour de la semaine en cours, lundi ou dimanche selon le réglage de la station, pour garder ce qui a déjà été diffusé ; un jour commence à l'heure réglée par la station, minuit ou 2 h, 4 h ou 6 h : à 4 h, à 2 h 30 un lundi, la semaine en cours est encore celle qui s'achève, et une émission du lundi à 2 h est dans la colonne du dimanche de la grille horaire : dans une semaine du lundi, un calendrier demandé le jeudi garde le lundi, le mardi et le mercredi. La grille horaire, `hour_grid()`, va jusqu'au dernier jour de la semaine du dernier jour publié.
	**Signaler les rediffusions**, décochée par défaut, fait écrire aux modèles « (rediffusion du 02/12/2026) » après le nom d'une rediffusion (plugin « Rediffusions ») ; décochée, une rediffusion est une session comme une autre, sous le nom de l'émission rediffusée.
3. **➕ Ajouter un document…**, **Grille, en iCalendar** : le document `grille.ics`, de type `text/calendar`.
	**Grille, en HTML** ajoute de même `grille.html`, un tableau à intégrer dans une page du site, chaque ligne à la couleur de son émission quand le plugin « Couleurs des émissions » est activé.
	**Grille, en grille horaire (HTML)** ajoute `grille_horaire.html`, la grille horaire de l'agenda de l'intranet, une page autonome, aux mêmes couleurs.
4. **Enregistrer**, puis **Refaire l'envoi** pour la première publication.

Le calendrier est alors à l'adresse du fichier, par exemple `https://radio.example/grille.ics`, à laquelle on s'abonne :

- sur un ordiphone, en ouvrant l'adresse, ou en l'ajoutant comme calendrier par abonnement (iPhone : **Réglages**, **Calendrier**, **Comptes**, **Ajouter un calendrier avec abonnement**) ;
- dans Nextcloud, **Agenda**, **Nouvel agenda**, **Nouvel abonnement à partir d'un lien** ;
- dans Google Agenda, **Autres agendas**, **+**, **À partir de l'URL**.

L'agenda relit l'adresse à son rythme, de quelques minutes à quelques heures selon l'application.
Chaque session garde son identifiant d'une publication à l'autre : une session décalée se déplace dans l'agenda, une session annulée en disparaît.

MachinCast publie la grille au démarrage de la diffusion, à chaque changement fait dans l'interface (un événement créé ou modifié, une session annulée ou décalée), et chaque heure, pour suivre les jours qui passent ; elle ne repart que si elle a changé.
Elle couvre les jours réglés à partir du jour même, les émissions et les spéciaux seuls, sans le fil musical.

| Balise | Ce qu'elle donne |
| --- | --- |
| `grid()` | Les émissions et les spéciaux de la grille, du premier jour de la semaine en cours, ce qui a déjà été diffusé compris, au dernier jour publié, à parcourir : `{% for show in grid() %}…{% endfor %}`. |
| `hour_grid()` | La grille en grille horaire, comme l'agenda de l'intranet : une page HTML autonome, aux couleurs des émissions, des semaines entières, du premier jour de la semaine au dernier, de la semaine en cours à celle du dernier jour publié : les jours déjà passés de la semaine en cours gardent leurs émissions, et la dernière semaine va jusqu'à son dernier jour ; `hour_grid("podcast")` écrit sous chaque nom la valeur de ce champ de métadonnées, et `hour_grid(details=True)` les heures et la priorité de chaque bloc, que l'infobulle donne toujours ; `hour_grid(link="site")` fait du bloc d'une émission un lien vers l'adresse que donne ce champ de métadonnées, quand c'en est une, `http://` ou `https://`, que l'auditeur suit à la souris comme au clavier : une autre valeur est ignorée, et dans un bloc qui est un lien, les métadonnées s'écrivent en texte. Le modèle **Grille, en grille horaire (HTML)** l'écrit dans `grille_horaire.html`, avec `link="site"`, à remplacer par le champ qui donne l'adresse de l'émission. |
| `show.name` | Le nom public de l'émission, sinon son nom interne ; `show.public_name`, `show.internal_name`. |
| `show.priority` | `show` pour une émission, `special` pour un spécial. |
| `show.start`, `show.end` | Le début et la fin de la session. |
| `show.uid` | L'identifiant de la session, pour un agenda. |
| `show.rerun` | Pour une rediffusion, quand la publication signale les rediffusions, le début de la session rejouée : `{% if show.rerun %} (rediffusion du {{ show.rerun \| short_date }}){% endif %}` ; vide sinon. |
| `show.colour`, `show.text_colour` | La couleur de l'émission, `#5b8def`, que donne le plugin « Couleurs des émissions », et le texte, noir ou blanc, le plus lisible dessus ; vides sans ce plugin. |
| `show.metadata.podcast` | Une métadonnée de l'émission, que donne le plugin « Métadonnées », par le nom interne du champ ; vide sans valeur ni plugin. De même `event(0).metadata.podcast` pour un événement de l'antenne. Une image donne le chemin de sa copie. L'antenne d'exemple de « Tester les documents » a les valeurs de la radio. |

| Filtre | Ce qu'il fait |
| --- | --- |
| `ics` | Échappe le texte pour iCalendar : `Paris, Dakar` devient `Paris\, Dakar`. |
| `ics_date` | Une heure iCalendar, en UTC : `20261201T060000Z`. |
| `short_date` | Le jour dans la langue de MachinCast : `02/12/2026` en français. |

Un document de type `text/calendar` a ses lignes finies et pliées comme l'attendent les agendas.

## Essayer

- **Tester les documents** rend les documents sur une antenne d'exemple, et montre dans l'aperçu celui qui est choisi ; une faute dans un template y est dite, avec le document et sa ligne.
- **Tester l'envoi** envoie ces documents d'exemple à chaque destination cochée, et dit chaque réponse, « “rds” : Envoyé : HTTP 200 ».
- **Refaire l'envoi** envoie les documents de l'antenne du moment, ou de la grille du moment pour une publication de la grille, ou les incidents du dernier jour pour une publication d'incidents ou un bilan.

Ces envois partent du service de diffusion, comme les vrais, avec son compte et ses droits.
S'il est arrêté, rien ne part, et la fenêtre le dit : « Machin cast ne tourne pas : lancer la diffusion ».

Ces essais ne font qu'une tentative, et marchent aussi avec une publication désactivée.

## À l'antenne

À chaque changement d'événement ou de titre, MachinCast rend les documents de chaque publication active, et envoie à chacune de ses destinations ceux qui ont changé depuis leur dernier envoi réussi : le document d'une émission qui ne change pas d'un titre à l'autre ne repart pas.
Chaque destination envoie de son côté : un partenaire lent ou injoignable ne retarde ni l'antenne, ni les autres.
Un envoi qui échoue après toutes ses tentatives est un incident, `push failed`, dans l'onglet des incidents, une fois par heure au plus pour une même destination, tant qu'elle échoue ; ses documents repartent au changement suivant.
MachinCast ne suit pas une adresse qui redirige, par exemple de `http://` vers `https://` : c'est un échec, « HTTP 301 → https://radio.example/onair.xml », qui donne l'adresse à saisir dans la destination.
Un document qui ne se rend pas, un template fautif ou un fichier du poste introuvable, est un incident de sa publication ; les autres documents partent quand même.
