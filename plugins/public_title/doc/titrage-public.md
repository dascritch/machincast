# Le titrage public

Le plugin « Titrage public » offre, sur les fiches, le choix du masquage de l'artiste et du titre et le nom public qui les remplace.

- Les fiches : [Fiche d'un événement](../../../doc/fr/utilisateur/aide/fiche-evenement.md), [Fiche d'une séquence](../../../doc/fr/utilisateur/aide/fiche-sequence.md), [Fiche d'une banque](../../../doc/fr/utilisateur/aide/fiche-banque.md), [Fiche d'un sonore](../../../doc/fr/utilisateur/aide/fiche-sonore.md), qui n'a que **Artiste et titre**.
- Qui décide, et ce que lisent les auditeurs : [Page publique et masquage](../../../doc/fr/utilisateur/antenne.md#page-publique-et-masquage).

## Mettre en forme l'artiste et le titre

Le nom public d'une banque, d'une séquence ou d'un événement est :

- un **texte fixe**, comme `La Matinale` : les auditeurs le lisent à la place d'un artiste et d'un titre masqués ;
- un **format**, qui cite `{artiste}` ou `{titre}` : il met en forme l'artiste et le titre affichés.

| Nom public | Ce que lisent les auditeurs |
| --- | --- |
| `♪ {artiste} - {titre} - Ma Radio` | ♪ Les Gaufres Électriques - Café de Minuit - Ma Radio |
| `{titre}, par {artiste}` | Café de Minuit, par Les Gaufres Électriques |
| `La Matinale : {titre}` | La Matinale : Café de Minuit |

L'icône d'aide, à droite du champ **Nom public**, donne ces exemples ; **Utiliser** en reprend un dans le champ.
L'**aperçu**, sous le champ **Artiste et titre**, montre ce que lirait un auditeur pour un sonore fictif, à chaque frappe.

- **Plusieurs formats** : le premier qui convient sert, celui de l'événement, puis de la séquence, puis de la banque.
- **Un sonore sans artiste ou sans titre** : un format ne sert que si le sonore a tout ce qu'il cite.
- **Masqués** : un format ne sert jamais, il montrerait ce qui est masqué.
- **Dans une grille** publiée ou le calendrier, une émission dont le nom public est un format garde son nom interne.
- **Dans un stream aux titres en ISO-8859-1**, un caractère comme `♪` devient `?`.

## Activer

Sans le plugin, ces champs sont masqués ; ce qui y a été saisi reste appliqué.
Pour l'activer, cochez « Titrage public » dans l'onglet « Plugins » des « Paramètres du service… », puis relancez l'interface.
