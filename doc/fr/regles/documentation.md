# Règles — Documentation

À lire avant d'écrire ou de changer une page de documentation.

## Quel guide, pour quel public

La documentation pour les humains va dans le guide de son public ([#128](https://github.com/dascritch/machincast/issues/128)), mise à jour dans le commit du ticket, distincte de la spécification et de ces règles :

- **Équipe de l'antenne** : le [guide de l'antenne](../utilisateur/README.md), `doc/fr/utilisateur` : le métier de l'antenne et l'interface graphique, en mots simples, sans commande à taper, ni détail technique (clé de configuration, socket, chemin de fichier produit), ni ticket ou PR ([#975](https://github.com/dascritch/machincast/issues/975)).
	Le guide d'un plugin, `plugins/<nom>/doc`, suit la même règle ; ses détails techniques vont dans son `README.md`.
	Un scénario de [`documentation.feature`](../../../tests/features/documentation.feature) le vérifie.
	Un écran nouveau ou changé a sa capture, refaite par `Machin dev-screenshots` ([Poste de développement](../developpement/poste.md#captures-décran-du-guide-de-lantenne)) et relue avant d'être livrée.
- **Administrateur du poste** : [`INSTALL.md`](../../../INSTALL.fr.md) pour l'installation, et le [guide d'administration](../administration/README.md), `doc/fr/administration`, pour les commandes, leurs options et codes de sortie, la configuration, les fichiers produits, les messages et les droits.
- **Développeur** : le [guide du développement](../developpement/README.md), `doc/fr/developpement`, la spécification et ces règles.

Une même fonction peut paraître dans deux guides, chacun pour son public : l'onglet Simulation dans le guide de l'antenne, `Machin player --simulation` dans le guide d'administration.
Les scénarios de [`guide.feature`](../../../tests/features/guide.feature) échouent quand une option d'un programme manque au guide d'administration, ou un état d'un sonore, un verdict de vérification ou une clé de métadonnées au guide de l'antenne ([#74](https://github.com/dascritch/machincast/issues/74)) ; ceux de [`screenshots.feature`](../../../tests/features/screenshots.feature), quand une capture manque, ou n'est pas citée.

Une page publique — les deux guides, les documents de premier niveau, les pages des plugins — ne parle pas des plugins virtuels : qu'un plugin ait du code ou non ne concerne que les développeurs ([#1309](https://github.com/dascritch/machincast/issues/1309)).
Un scénario de [`documentation.feature`](../../../tests/features/documentation.feature) le vérifie.

Avant la version 1, un guide décrit MachinCast tel qu'il est, et rien d'une ancienne version : ni ancien nom, ni ancien comportement, ni ancien plan des pages ([#1082](https://github.com/dascritch/machincast/issues/1082)).
Ce qui change d'une version à l'autre va dans `RELEASE.fr.md` et dans les nouveautés de l'interface.
Ce qu'`install.sh` fait à un poste existant reste documenté.

## Langues

La documentation française est la source, celle qu'un ticket met à jour ([#352](https://github.com/dascritch/machincast/issues/352), [#355](https://github.com/dascritch/machincast/issues/355)).
Les documents de premier niveau (`README.md`, `INSTALL.md`, `TROUBLESHOOTING.md`, `CONTRIBUTING.md`, `RELEASE.md`) sont en anglais, chacun avec sa source française, `*.fr.md` ; chacun mène à l'autre par un lien en tête.
`doc/` a un répertoire par langue : `doc/fr/`, la source, et `doc/en/`, sa traduction.
`doc/en/` traduit toutes les pages de `doc/fr/`, sous les mêmes noms ([#764](https://github.com/dascritch/machincast/issues/764)) : le [guide de l'antenne](../utilisateur/README.md), le [guide d'administration](../administration/README.md), la spécification, l'architecture, ces règles et le guide du développement ; leurs captures d'écran sont celles de `doc/en/captures`, en anglais ([#766](https://github.com/dascritch/machincast/issues/766)), et leurs autres images restent celles de `doc/fr/`.
Un plugin a de même son `README.en.md`, et un `<guide>.en.md` à côté de chaque guide de son répertoire `doc/`.
Un document anglais mène aux pages anglaises, jamais aux pages françaises.
Un ticket ne met à jour que les sources françaises ; la traduction anglaise, des documents de premier niveau, de `doc/en/` comme des plugins, ne se refait qu'à la préparation d'une release ([Publier une version](../developpement/release.md)).
Un scénario de [`documentation.feature`](../../../tests/features/documentation.feature) vérifie les deux versions de chaque document de premier niveau, de chaque page de `doc/` et de chaque page d'un plugin, et leurs liens.
`doc/` n'a que des répertoires de langue ; un fichier commun à toutes les langues, comme la bannière du README (`doc/banner.jpg`), reste à sa racine ([#461](https://github.com/dascritch/machincast/issues/461)).

## Spécification, page par page

[`doc/fr/spec.md`](../spec.md) est le sommaire de la spécification ([#987](https://github.com/dascritch/machincast/issues/987)), et `doc/fr/spec/` a une page par chapitre.
Les chapitres 8, l'interface graphique, et 14, les plugins, ont une page par sous-section, que liste le `README.md` de leur répertoire.
N'ouvrir que la page du sujet : le numéro d'un renvoi, « § 8.3 », commence le nom de sa page, `8.3-ecran-sonore.md` ; « § 4.7 » est une section de la page du chapitre 4.
Une sous-section nouvelle de ces deux chapitres, comme celle d'un nouveau plugin, est une page nouvelle, ajoutée à ce `README.md` ; sa version anglaise l'accompagne aussitôt, sous le même nom, puisque `doc/en/` a les mêmes pages que `doc/fr/`.
Une page ne dépasse pas 64 Ko : au-delà, elle se découpe par sous-section.
Un scénario de [`documentation.feature`](../../../tests/features/documentation.feature) le vérifie.

## Une phrase par ligne

La spécification, `doc/fr/spec.md` et `doc/fr/spec/`, et ces règles, `doc/fr/regles/*.md`, s'écrivent une phrase par ligne, pour qu'un diff ne montre que la phrase changée ([#445](https://github.com/dascritch/machincast/issues/445)).
La suite d'un élément de liste s'indente d'une tabulation de plus que son tiret ; un saut de ligne simple ne change pas le rendu.
Un titre, une ligne de tableau et un bloc de code restent d'un seul tenant.
Un scénario de [`documentation.feature`](../../../tests/features/documentation.feature) le vérifie (`tests.markdown.sentence_ends`, qui ne coupe ni dans le code, ni dans un lien, des parenthèses ou des guillemets, ni après une abréviation ou un numéro), et qu'aucune ligne ne dépasse 2 000 caractères.
