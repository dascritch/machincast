# Les métadonnées des émissions

Le plugin « Métadonnées » donne à chaque émission, et à la radio, des liens, des textes, des adresses e-mail et des images : le podcast, la page Facebook, le partenaire, le logo… ([#649](https://github.com/dascritch/machincast/issues/649)).
Le plugin « Push » les envoie aux partenaires de la station, et le plugin « Calendrier » les exporte dans le planning.

## Régler les champs

Menu **Plugins**, **Métadonnées**.

1. **➕ Ajouter un champ**, puis écrire son **nom interne** : des lettres minuscules sans accent, des chiffres et `_`, en commençant par une lettre, `podcast`, `facebook`, `sponsor`, `logo`.
	C'est sous ce nom que les modèles du push l'écrivent, `{{ event(0).metadata.podcast }}`.
2. Choisir son **type** : **Lien**, qui commence par `http://` ou `https://` ; **Texte** ; **Image** ; ou **Adresse e-mail**.
3. Écrire la **valeur de la radio**, ou, pour une image, **Choisir l'image…**.
4. Cocher **Valeur de la radio si manquante** pour qu'une émission sans valeur prenne celle de la radio, comme le logo de la station pour une émission qui n'a pas le sien.
5. **Répertoire des documents**, **Choisir…** : le répertoire où les images sont copiées.
6. **Enregistrer**.

**➖ Retirer le champ** retire aussi sa valeur de toutes les émissions qui en avaient une, à l'enregistrement : renommer un champ, c'est en retirer un et en ajouter un autre.

## Donner ses métadonnées à une émission

1. Ouvrir la fiche de l'émission, ou du spécial : l'encadré **Métadonnées** est sous **Secours d'un stream tombé**, une ligne par champ.
	Un fil musical, un secours ou un imprévu n'en a pas.
2. Écrire chaque valeur ; pour une image, **Choisir l'image…**.
	Un champ qui prend la valeur de la radio la montre, grisée, tant que l'émission n'a pas la sienne.
3. Enregistrer.
	Un lien ou une adresse e-mail mal écrits sont refusés, et la fiche dit pourquoi.

Une image choisie est **copiée** dans le répertoire des documents, sous le nom du champ et de l'émission, `logo-12.png`, ou de la radio, `logo-radio.png` : l'image d'origine n'est jamais touchée.
La copie s'inscrit à la liste des fichiers créés par MachinCast ; une copie remplacée par une image d'une autre extension est effacée.
Sans répertoire des documents, une image est refusée.

## Dans les publications

- Push ([plugins/push/doc/push.md](../../push/doc/push.md)) : `event(0).metadata.podcast` pour l'événement en cours, `show.metadata.podcast` pour une session de la grille.
	Un champ sans valeur est vide ; une image donne le chemin de sa copie, qu'un document « lu d'un fichier du poste » envoie tel quel : `{{ event(0).metadata.logo }}`.
- Calendrier ([plugins/calendar/doc/calendrier.md](../../calendar/doc/calendrier.md)) : cocher, dans **Métadonnées à montrer**, les champs à exporter.
