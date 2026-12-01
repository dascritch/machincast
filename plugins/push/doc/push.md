# Pousser les informations de l'antenne

Nos partenaires affichent ce que diffuse la radio : le prestataire du RDS sur les postes FM et DAB+, un site, une application.
Le plugin « Push » leur envoie, à chaque changement d'événement ou de titre, un petit document, XML, JSON ou texte, que l'on écrit soi-même ([#123](https://github.com/dascritch/machincast/issues/123)).

## Créer un canal

Menu **Plugins**, **Push**. Un canal est une destination : son adresse, et la forme de son document.

1. **Nouveau canal…**, puis son nom : lettres, chiffres, `_` et `-`, par exemple `rds_fm`.
2. Régler :
	- **Actif** : Machin player envoie à chaque changement ; décoché, le canal ne part plus, mais s'essaie encore ;
	- **Adresse** : celle que donne le partenaire, `https://…` ;
	- **Méthode**, `POST` ou `PUT`, **Type de contenu**, par exemple `application/xml`, et **Encodage**, `utf-8` ou `iso-8859-15` pour un équipement ancien ;
	- **Authentification** : aucune, **Identifiant et mot de passe**, **Jeton**, ou **En-têtes libres**, un par ligne, `X-Api-Key: …` ;
	- **Tentatives** et **Attente entre les tentatives** : 3 tentatives, à 10 secondes l'une de l'autre, par défaut ;
	- **Template** : le document à envoyer (ci-dessous).
3. **Enregistrer**. Machin player prend le canal à son prochain envoi.

Le mot de passe, le jeton et la valeur des en-têtes sont enregistrés chiffrés, et ne sont jamais réaffichés : un champ laissé vide garde ce qui est enregistré.
Sans la clé des secrets, que `./install.sh` écrit dans `machincast.toml`, la fenêtre refuse de les enregistrer, et le dit.

## Déposer sur un site, par l'implant PHP

Sans adresse d'envoi chez le partenaire, le plugin dépose lui-même les fichiers sur un site web, par un petit script PHP à y placer, l'implant ([#665](https://github.com/dascritch/machincast/issues/665)) : le partenaire, ou un appareil, n'a plus qu'à lire le fichier, par exemple `https://radio.example/direct/onair.xml`.

1. Créer le canal, puis choisir **Mode d'envoi** : **Implant PHP**.
2. **Fichier déposé** : le nom du fichier sur le site, 4 à 16 lettres, chiffres ou `_`, avec l'extension `xml`, `json`, `html`, `svg`, `csv`, `jpg` ou `ics`, par exemple `onair.xml`.
3. **Générer l'implant PHP…**, puis choisir où l'écrire sur le poste : le script `implant_machincast_XXXX.php` y est écrit, et le canal enregistré avec sa clé.
4. Copier ce script sur le serveur web, dans le répertoire où le fichier doit aller : il n'écrit que là, et seulement des fichiers aux noms permis. Il demande PHP 7.2 au moins, avec sodium, présent par défaut.
5. **Adresse** : celle du script sur le serveur, `https://radio.example/direct/implant_machincast_XXXX.php`, puis **Enregistrer**, et **Tester l'envoi**.

Le script ne reconnaît que ce canal : MachinCast signe chaque envoi d'une clé que lui seul garde, chiffrée en base, et y joint un jeton de 8 caractères ; le script refuse tout le reste, une autre méthode que POST, un autre jeton, une signature fausse ou de plus de 5 minutes, un nom de fichier non permis.
Générer de nouveau l'implant change la clé et le jeton : l'ancien script n'accepte plus rien, et le nouveau le remplace sur le serveur.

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
| `now`, `channel` | L'heure de l'envoi, le nom du canal. |

Un rang inconnu, ou un champ vide, s'écrit vide.

| Filtre | Ce qu'il fait |
| --- | --- |
| `xml` | Échappe le texte pour XML et HTML : `Tom & Jerry` devient `Tom &amp; Jerry`. |
| `json` | Écrit le texte en chaîne JSON, guillemets compris : `{"title": {{ title(0).name \| json }}}`. |
| `charset("iso-8859-15")` | Réduit le texte à ce jeu de caractères : chaque caractère qu'il n'a pas devient `?`. |
| `hour`, `iso`, `date` | Une heure, `07:00`, en ISO 8601, ou le jour, `2026-12-01`. |

Les filtres de Jinja2 servent aussi : `default("…")`, `upper`, `truncate(64)`…

## Essayer

- **Tester le fichier** montre le document, rendu sur une antenne d'exemple, dans l'aperçu ; une faute dans le template y est dite, avec sa ligne.
- **Tester l'envoi** envoie ce document d'exemple au partenaire, et dit sa réponse, « Envoyé : HTTP 200 ».
- **Refaire l'envoi** envoie le document de l'antenne du moment.

Ces essais ne font qu'une tentative, et marchent aussi avec un canal décoché, et sans le service de diffusion.

## À l'antenne

À chaque changement d'événement ou de titre, Machin player rend le template de chaque canal actif, et l'envoie : un document identique au dernier envoyé ne repart pas, par exemple le nom d'une émission qui ne change pas d'un titre à l'autre.
Chaque canal envoie de son côté : un partenaire lent ou injoignable ne retarde ni l'antenne, ni les autres.
Un envoi qui échoue après toutes ses tentatives est un incident, `push failed`, dans l'onglet des incidents, une fois par heure au plus pour un même canal, tant qu'il échoue.
