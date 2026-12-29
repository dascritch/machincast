# Les tableurs LibreOffice et Excel

Avec le plugin « Tableurs LibreOffice et Excel », un export s'ouvre d'un double-clic dans le tableur, sans régler l'import d'un CSV : ni séparateur, ni encodage, ni format de date.

## Exporter

Le plugin ajoute deux formats, **Tableur LibreOffice** (`.ods`) et **Tableur Excel** (`.xlsx`), à la liste des formats de la fenêtre d'enregistrement :

| Où | Ce que contient le classeur |
| --- | --- |
| **Exporter ce tableau…**, au clic droit dans un tableau, ou **Exporter des lignes…** du menu « Tableau » | Le tableau tel qu'il est affiché : les colonnes montrées, dans leur ordre, et les lignes que garde le filtre. |
| **Exporter…** de l'onglet Airplay | Les passages de la période, avec le texte public et l'emplacement. |
| **Exporter…** de l'onglet Simulation | Les passages simulés, tels que le tableau les montre. |
| **Exporter…** du planning, au format **CSV, pour un tableur**, avec le plugin « Calendrier » | Une session par ligne. |

Le nom du fichier reçoit l'extension du format s'il ne l'a pas.
Comme les autres exports, il ne remplace jamais un fichier sonore, ni un fichier que MachinCast n'a pas créé.

## Ce que contient le classeur

- Les titres sont en gras, et restent affichés quand on descend dans la feuille.
- Les colonnes des autres plugins y sont, comme le « Genre » des couleurs des émissions.
- Avec le plugin « Couleurs des émissions », chaque émission garde sa couleur : dans l'onglet Airplay, la simulation et le planning.
- Dans l'export de l'onglet Airplay, le début, la fin et la durée sont de vraies dates et de vraies durées : le tableur les trie, et les additionne.
	Dans les autres, ce sont des textes, écrits comme à l'écran.
- Un texte reste un texte : un titre comme « =1+1 » n'est jamais calculé, et un numéro garde ses zéros.

## L'activer

Cocher « Tableurs LibreOffice et Excel » dans l'onglet « Plugins » des « Paramètres du service… », valider, puis relancer l'interface.
Il n'a pas de réglage, et n'installe rien d'autre.

## À savoir

- Un très grand tableau prend quelques secondes à s'écrire, pendant lesquelles l'interface attend : environ 5 secondes pour 100 000 lignes de dix colonnes.
- Un tableur ne lit pas plus de 1 048 576 lignes : au-delà, exporter en CSV, ou réduire la période.
