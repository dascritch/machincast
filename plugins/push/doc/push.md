# Pousser les informations de l'antenne

Nos partenaires affichent ce que diffuse la radio : le prestataire du RDS sur les postes FM et DAB+, un site, une application.
Le plugin « Push » leur envoie, à chaque changement d'événement ou de titre, les documents que l'on écrit soi-même, XML, JSON, HTML ou texte, et des fichiers du poste, comme l'image de l'émission en cours ([#123](https://github.com/dascritch/machincast/issues/123)).
Il publie aussi la grille des émissions, en calendrier ou en tableau HTML, à chaque changement de la grille ([#303](https://github.com/dascritch/machincast/issues/303)).

Menu **Plugins**, **Push**. Deux onglets, deux notions, à régler dans cet ordre ; dans chacun, le formulaire n'apparaît qu'une fois une destination ou une publication créée, ou choisie dans la liste :

- une **destination** dit où et comment envoyer : une adresse chez un partenaire, ou un implant PHP posé sur notre site ;
- une **publication** dit quoi envoyer, et quand : ses documents, son déclencheur, et les destinations qui les reçoivent.

Une même destination sert à plusieurs publications : un seul implant reçoit le document de l'antenne, et le calendrier de la grille ([#303](https://github.com/dascritch/machincast/issues/303)).

## Créer une destination

Onglet **Destinations**.

1. **Nouvelle destination…**, puis le nom qu'on lui donne pour s'y retrouver, par exemple « site web » ou « RDS FM » ; il se change ensuite dans le champ **Nom**.
2. Régler :
	- **Mode d'envoi** : **HTTP**, vers l'adresse d'un partenaire, **Implant PHP** (ci-dessous), ou **Test local**, pour essayer sans rien envoyer : les documents sont écrits dans `/tmp/machincast-push-<compte>/<destination>`, un répertoire par compte, celui du service de diffusion (`machincast`) ou le sien pour les essais depuis la fenêtre ;
	- **Adresse** : celle que donne le partenaire, `https://…` ; `{filename}` y devient le nom du fichier de chaque document, `https://rds.example/push/{filename}`, car chaque document part dans sa propre demande ;
	- **Méthode**, `POST` ou `PUT` ;
	- **Authentification** : aucune, **Identifiant et mot de passe**, **Jeton**, ou **En-têtes libres**, un par ligne, `X-Api-Key: …` ;
	- **Tentatives** et **Attente entre les tentatives** : 3 tentatives, à 10 secondes l'une de l'autre, par défaut.
3. **Tester la destination** envoie un petit document d'essai, `machincast_test.json`, et dit dans une fenêtre si la communication passe, avant même de créer une publication.
4. **Enregistrer**.

L'onglet ne montre que les champs utiles : l'identifiant et le mot de passe pour **Identifiant et mot de passe**, le jeton pour **Jeton**, les en-têtes pour **En-têtes libres** ; en **Implant PHP**, ni méthode ni authentification, seulement l'adresse, les tentatives et **Générer l'implant PHP…**.
Le mot de passe, le jeton et la valeur des en-têtes sont enregistrés chiffrés, et ne sont jamais réaffichés : un champ laissé vide garde ce qui est enregistré.
Sans la clé des secrets, que `./install.sh` écrit dans `machincast.toml`, la fenêtre refuse de les enregistrer, et le dit.

## Déposer sur un site, par l'implant PHP

Sans adresse d'envoi chez le partenaire, le plugin dépose lui-même les fichiers sur un site web, par un petit script PHP à y placer, l'implant ([#665](https://github.com/dascritch/machincast/issues/665)) : le partenaire, ou un appareil, n'a plus qu'à lire les fichiers, par exemple `https://radio.example/direct/onair.xml`.

1. Créer la destination, puis choisir **Mode d'envoi** : **Implant PHP**.
2. **Générer l'implant PHP…**, puis choisir où l'écrire sur le poste : le script `implant_machincast_XXXX.php` y est écrit, et la destination enregistrée avec sa clé ; une fenêtre dit où il est écrit, ou pourquoi il ne l'est pas (aucune destination choisie, pas de clé des secrets, répertoire où l'on ne peut pas écrire).
3. Copier ce script sur le serveur web, dans le répertoire où les fichiers doivent aller : il n'écrit que là, et seulement des fichiers de 4 à 16 lettres, chiffres ou `_`, avec l'extension `xml`, `json`, `html`, `svg`, `csv`, `jpg` ou `ics`. Il demande PHP 7.2 au moins, avec sodium, présent par défaut.
4. **Adresse** : celle du script sur le serveur, nom du script compris, `https://radio.example/direct/implant_machincast_XXXX.php` ; **Copier le nom du script** le met dans le presse-papiers, à coller à la fin de l'adresse. Puis **Enregistrer**, et **Tester la destination**.
	Une réponse « HTTP 404 » vient le plus souvent d'une adresse qui s'arrête au répertoire, `https://radio.example/direct/` : la fenêtre le dit, avec le nom du script à y ajouter.

Tous les documents d'une publication partent dans un seul envoi à l'implant.
Le script ne reconnaît que sa destination : MachinCast signe chaque envoi d'une clé que lui seul garde, chiffrée en base, et y joint un jeton de 8 caractères ; le script refuse tout le reste, une autre méthode que POST, un autre jeton, une signature fausse ou de plus de 5 minutes, un nom de fichier non permis.
Générer de nouveau l'implant change la clé et le jeton : l'ancien script n'accepte plus rien, et le nouveau le remplace sur le serveur.

Une destination enregistrée vaut aussitôt, sans redémarrer Machin player ([#788](https://github.com/dascritch/machincast/issues/788)) :

- un envoi qui attendait sa tentative suivante part à la nouvelle adresse, avec la nouvelle clé : l'ancien script peut être retiré du serveur dès l'enregistrement, sans que le lecteur continue de l'appeler ;
- au prochain changement de titre ou d'événement, tous les documents de ses publications repartent vers elle, même ceux qui n'ont pas changé : le nouvel implant les reçoit tout de suite ;
- une destination supprimée ne reçoit plus rien, même un envoi qui attendait.

Une destination qui échoue n'accumule pas d'envois : ceux d'une publication qui attendent sont remplacés par les plus récents.

### Garder l'implant à jour

L'implant porte un numéro de version ([#781](https://github.com/dascritch/machincast/issues/781)), qui change quand son script change : une faille corrigée, une autre façon de signer les envois.
Après une mise à jour de MachinCast, une destination dont l'implant est plus ancien que celui du plugin le signale :

- le menu **Plugins** le dit à côté de l'entrée du plugin, avec l'icône d'avertissement : « push… — implant PHP à regénérer : site web » ;
- dans l'onglet **Destinations**, la note de l'implant dit sa version, celle du plugin, et ce qu'apportent les versions venues depuis ; le bouton devient **Regénérer l'implant PHP…**.

Regénérer l'implant, puis remplacer l'ancien script par le nouveau sur le serveur, en corrigeant l'**Adresse** avec le nouveau nom du script ; **Tester la destination** confirme : « Envoyé : HTTP 200, implant PHP version 2 ».
Si le serveur a gardé l'ancien script, le test le dit : « L'implant PHP posé sur le serveur est de la version 1, et le plugin en est à la version 2 : regénérez-le, puis remplacez-le sur le serveur web. »
L'implant ne donne sa version qu'à un envoi de MachinCast qu'il a reconnu ; un implant d'avant cette version ne la donne pas, et compte comme la version 1.

## Créer une publication

Onglet **Publications**.

1. **Nouvelle publication…**, puis son nom, par exemple `emission`. Elle commence avec un document d'exemple, `onair.xml`.
2. **Déclencheur** : **À chaque changement d'événement ou de titre**, pour l'antenne, ou **À chaque changement de la grille, et chaque heure**, pour la grille (ci-dessous).
3. **Destinations** : cocher celles qui la reçoivent.
4. **Documents** : **Ajouter un document…**, un **Document vide** ou un modèle à adapter (**Antenne, en XML**, **Grille, en iCalendar**, **Grille, en HTML**), son nom de fichier, puis, le document choisi dans la liste :
	- **Le template donne** : **Le document**, rendu tel quel, ou **Le chemin d'un fichier du poste, envoyé tel quel**, par exemple l'image de l'émission en cours, `/srv/images/{{ event(0).internal_name }}.jpg` ;
	- **Type de contenu**, par exemple `application/xml`, `application/json`, `text/html; charset=utf-8` ou `image/jpeg` ;
	- **Encodage**, le jeu de caractères du document, `UTF-8` par défaut : `UTF-8 avec BOM`, `UCS-2`, `UCS-2 avec BOM`, `UTF-16`, `UTF-16 avec BOM`, `ISO-8859-15` pour un équipement ancien, `ISO-8859-1` et `Windows-1252` (gardés pour les publications déjà réglées avec eux), `US-ASCII` (7 bits) ou `MS-DOS CP437`.
		Un caractère que le jeu n'a pas devient `?`, ou `�` (U+FFFD, le caractère de remplacement d'Unicode) en UCS-2, qui sait l'écrire.
		Les jeux à deux octets s'écrivent dans l'ordre des octets du réseau (gros-boutiste) ; le BOM est la marque `U+FEFF` mise au début.
		L'UCS-2 ne connaît que les caractères du plan de base : un emoji y devient `�`, alors que l'UTF-16 l'écrit en paire de substitution ;
	- **Échappement**, ce que fait le filtre `xml` du template : **Minimal**, par défaut, n'échappe que `&`, `<`, `>` et `"` ; **Aucun** laisse le texte tel quel ; **Étendu** échappe aussi `'` et écrit chaque caractère hors de l'ASCII en entité numérique (le tiret cadratin devient `&#8211;`), pour un document dont le jeu de caractères ne les contient pas ;
	- **Template** (ci-dessous).
5. **Enregistrer**. Machin player prend la publication à son prochain envoi.

Pour une même publication, on peut ainsi pousser, à chaque émission, un XML, un JSON, un HTML et l'image de l'émission.
Un nom de fichier que l'implant d'une destination cochée refuserait est refusé à l'enregistrement.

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
| `title(-1).name`, `title(-2).name`… | Le prochain sonore, et ceux qui le suivent, que Machin player a prévus. |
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

La grille des émissions et des spéciaux se publie en calendrier, pour que les animateurs l'aient dans l'agenda de leur ordiphone, et en tableau, pour le site ([#303](https://github.com/dascritch/machincast/issues/303)).

1. Une destination qui dépose les fichiers là où un agenda peut les lire : l'implant PHP de notre site, par exemple.
2. **Nouvelle publication…**, `grille`, au déclencheur **À chaque changement de la grille, et chaque heure**, cochée vers cette destination.
	**Grille publiée** règle jusqu'où va la grille, en jours à venir, du début du jour : 14 par défaut, de 1 à 92 ; elle part toujours du premier jour de la semaine en cours, lundi ou dimanche selon le réglage de la station ([#762](https://github.com/dascritch/machincast/issues/762)), pour garder ce qui a déjà été diffusé ; un jour commence à l'heure réglée par la station, minuit ou 2 h, 4 h ou 6 h ([#817](https://github.com/dascritch/machincast/issues/817)) : à 4 h, à 2 h 30 un lundi, la semaine en cours est encore celle qui s'achève, et une émission du lundi à 2 h est dans la colonne du dimanche de la grille horaire : dans une semaine du lundi, un calendrier demandé le jeudi garde le lundi, le mardi et le mercredi. La grille horaire, `hour_grid()`, va jusqu'au dernier jour de la semaine du dernier jour publié ([#760](https://github.com/dascritch/machincast/issues/760)).
	**Signaler les rediffusions**, décochée par défaut, fait écrire aux modèles « (rediffusion du 02/12/2026) » après le nom d'une rediffusion (plugin « Rediffusions », [#664](https://github.com/dascritch/machincast/issues/664)) ; décochée, une rediffusion est une session comme une autre, sous le nom de l'émission rediffusée.
3. **Ajouter un document…**, **Grille, en iCalendar** : le document `grille.ics`, de type `text/calendar`.
	**Grille, en HTML** ajoute de même `grille.html`, un tableau à intégrer dans une page du site, chaque ligne à la couleur de son émission quand le plugin « Couleurs des émissions » est activé.
	**Grille, en grille horaire (HTML)** ajoute `grille_horaire.html`, la grille horaire de l'agenda de l'intranet, une page autonome, aux mêmes couleurs ([#715](https://github.com/dascritch/machincast/issues/715)).
4. **Enregistrer**, puis **Refaire l'envoi** pour la première publication.

Le calendrier est alors à l'adresse du fichier, par exemple `https://radio.example/grille.ics`, à laquelle on s'abonne :

- sur un ordiphone, en ouvrant l'adresse, ou en l'ajoutant comme calendrier par abonnement (iPhone : **Réglages**, **Calendrier**, **Comptes**, **Ajouter un calendrier avec abonnement**) ;
- dans Nextcloud, **Agenda**, **Nouvel agenda**, **Nouvel abonnement à partir d'un lien** ;
- dans Google Agenda, **Autres agendas**, **+**, **À partir de l'URL**.

L'agenda relit l'adresse à son rythme, de quelques minutes à quelques heures selon l'application.
Chaque session garde son identifiant d'une publication à l'autre : une session décalée se déplace dans l'agenda, une session annulée en disparaît.

Machin player publie la grille à son démarrage, à chaque changement fait dans l'interface (un événement créé ou modifié, une session annulée ou décalée), et chaque heure, pour suivre les jours qui passent ; elle ne repart que si elle a changé.
Elle couvre les jours réglés à partir du jour même, les émissions et les spéciaux seuls, sans le fil musical.

| Balise | Ce qu'elle donne |
| --- | --- |
| `grid()` | Les émissions et les spéciaux de la grille, du premier jour de la semaine en cours, ce qui a déjà été diffusé compris, au dernier jour publié ([#760](https://github.com/dascritch/machincast/issues/760)), à parcourir : `{% for show in grid() %}…{% endfor %}`. |
| `hour_grid()` | La grille en grille horaire, comme l'agenda de l'intranet ([#715](https://github.com/dascritch/machincast/issues/715)) : une page HTML autonome, aux couleurs des émissions, des semaines entières, du premier jour de la semaine au dernier, de la semaine en cours à celle du dernier jour publié : les jours déjà passés de la semaine en cours gardent leurs émissions, et la dernière semaine va jusqu'à son dernier jour ([#760](https://github.com/dascritch/machincast/issues/760)) ; `hour_grid("podcast")` écrit sous chaque nom la valeur de ce champ de métadonnées, et `hour_grid(details=True)` les heures et la priorité de chaque bloc, que l'infobulle donne toujours ([#717](https://github.com/dascritch/machincast/issues/717)) ; `hour_grid(link="site")` fait du bloc d'une émission un lien vers l'adresse que donne ce champ de métadonnées, quand c'en est une, `http://` ou `https://`, que l'auditeur suit à la souris comme au clavier ([#761](https://github.com/dascritch/machincast/issues/761)) : une autre valeur est ignorée, et dans un bloc qui est un lien, les métadonnées s'écrivent en texte. Le modèle **Grille, en grille horaire (HTML)** l'écrit dans `grille_horaire.html`, avec `link="site"`, à remplacer par le champ qui donne l'adresse de l'émission. |
| `show.name` | Le nom public de l'émission, sinon son nom interne ; `show.public_name`, `show.internal_name`. |
| `show.priority` | `show` pour une émission, `special` pour un spécial. |
| `show.start`, `show.end` | Le début et la fin de la session. |
| `show.uid` | L'identifiant de la session, pour un agenda. |
| `show.rerun` | Pour une rediffusion, quand la publication signale les rediffusions, le début de la session rejouée : `{% if show.rerun %} (rediffusion du {{ show.rerun \| short_date }}){% endif %}` ; vide sinon. |
| `show.colour`, `show.text_colour` | La couleur de l'émission, `#5b8def`, que donne le plugin « Couleurs des émissions » ([#628](https://github.com/dascritch/machincast/issues/628)), et le texte, noir ou blanc, le plus lisible dessus ; vides sans ce plugin. |
| `show.metadata.podcast` | Une métadonnée de l'émission, que donne le plugin « Métadonnées » ([#649](https://github.com/dascritch/machincast/issues/649)), par le nom interne du champ ; vide sans valeur ni plugin. De même `event(0).metadata.podcast` pour un événement de l'antenne. Une image donne le chemin de sa copie. L'antenne d'exemple de « Tester les documents » a les valeurs de la radio. |

| Filtre | Ce qu'il fait |
| --- | --- |
| `ics` | Échappe le texte pour iCalendar : `Paris, Dakar` devient `Paris\, Dakar`. |
| `ics_date` | Une heure iCalendar, en UTC : `20261201T060000Z`. |
| `short_date` | Le jour dans la langue de MachinCast : `02/12/2026` en français. |

Un document de type `text/calendar` a ses lignes finies et pliées comme l'attendent les agendas.

## Essayer

- **Tester les documents** rend les documents sur une antenne d'exemple, et montre dans l'aperçu celui qui est choisi ; une faute dans un template y est dite, avec le document et sa ligne.
- **Tester l'envoi** envoie ces documents d'exemple à chaque destination cochée, et dit chaque réponse, « “rds” : Envoyé : HTTP 200 ».
- **Refaire l'envoi** envoie les documents de l'antenne du moment, ou de la grille du moment pour une publication de la grille.

Ces essais ne font qu'une tentative, et marchent aussi avec une publication désactivée, et sans le service de diffusion.

## À l'antenne

À chaque changement d'événement ou de titre, Machin player rend les documents de chaque publication active, et envoie à chacune de ses destinations ceux qui ont changé depuis leur dernier envoi réussi : le document d'une émission qui ne change pas d'un titre à l'autre ne repart pas.
Chaque destination envoie de son côté : un partenaire lent ou injoignable ne retarde ni l'antenne, ni les autres.
Un envoi qui échoue après toutes ses tentatives est un incident, `push failed`, dans l'onglet des incidents, une fois par heure au plus pour une même destination, tant qu'elle échoue ; ses documents repartent au changement suivant.
Un document qui ne se rend pas, un template fautif ou un fichier du poste introuvable, est un incident de sa publication ; les autres documents partent quand même.
