# Règles — Développement

À lire avant toute modification, de code comme de documentation.
Les autres règles ont chacune leur page, à n'ouvrir que pour le travail concerné ([#994](https://github.com/dascritch/machincast/issues/994)) : [le code](code.md), [les messages et leurs traductions](messages.md), [les fichiers](fichiers.md), [la documentation](documentation.md), puis celles de chaque partie du programme, que liste [`AGENTS.md`](../../../AGENTS.md).

## Cycle de travail

1. Chaque fonctionnalité part d'un ticket GitHub Issues, sur une branche tirée de `preprod` ([Branches](#branches)).
2. Si aucun ticket n'existe, **ne pas le créer seul** : proposer un titre et une description au format user story, puis attendre que le ticket soit créé ensemble.

	```
	En tant que <rôle>,
	je veux que <comportement>,
	afin que <bénéfice>.
	```

3. Écrire d'abord le scénario BDD (voir [tests.md](tests.md)), le voir échouer, puis implémenter (TDD).
4. Une fonctionnalité = un test associé + un commit lié au ticket, puis un commit par correction ([Corrections d'une PR ouverte](#corrections-dune-pr-ouverte)).
5. Mettre à jour la documentation Markdown dans `/doc` dans le même commit.
6. Vérifier la [definition of done](#definition-of-done) avant de demander la relecture.

## Branches

Trois branches protégées, sans commit direct ([#480](https://github.com/dascritch/machincast/issues/480)) :

| Branche | Ce qu'elle porte | Ce qui y entre |
| --- | --- | --- |
| `preprod` | Les tickets terminés, en attente de la prochaine release. | Les PR des branches de ticket. |
| `qualif` | La release candidate, qui tourne une semaine à l'antenne. | Une PR de `preprod` vers `qualif`, par release ; les PR des corrections de la qualification. |
| `main` | La dernière version publiée, taguée. | Une PR de `qualif` vers `main`, après la semaine de qualification. |

- **Un ticket** part de `preprod`, sur une branche `dev/<numéro>-<sujet>`, et y revient par une PR.
	Sa PR ne lance que les scénarios du ticket, jamais la suite complète ([Quels tests lancer](tests.md#quels-tests-lancer)).
- **Une branche se pousse toujours sur le dépôt amont**, `https://github.com/dascritch/machincast.git`, jamais sur un fork personnel, et sa PR s'ouvre depuis ce dépôt vers sa branche de base.
	Depuis un fork, la PR vient d'un autre dépôt : les jobs de la CI (métriques, qualité) n'y publient pas leurs commentaires, et les vérifications avant le merge sont dégradées.
- **Une release candidate** passe de `preprod` à `qualif` par une PR, qui s'accompagne de la suite complète, de la documentation à jour, de sa traduction anglaise et de ses captures d'écran refaites ([Publier une version](../developpement/release.md)).
- **La qualification** dure une semaine : la release candidate tourne à l'antenne depuis `qualif`.
	Un défaut trouvé pendant cette semaine se corrige par un ticket dont la branche part de `qualif` et y revient : la release candidate n'embarque aucune nouvelle fonctionnalité de `preprod`.
	Sa branche s'appelle `fix/<numéro>-<sujet>`, et sa PR, vers `qualif`, ne lance que les scénarios du ticket, comme celle d'un ticket vers `preprod` ([#491](https://github.com/dascritch/machincast/issues/491)).
	La release candidate étant déjà traduite, sa documentation se met à jour en français **et** en anglais, `doc/en` et les documents de premier niveau compris, et le ticket s'ajoute à la section de la version dans `RELEASE.fr.md` et `RELEASE.md`.
	La correction revient ensuite sur `preprod` par une PR de `qualif` vers `preprod`, et la semaine reprend.
	Puis une PR de `qualif` vers `main` la livre, et elle est taguée sur `main`.
- **Entre branches protégées**, les PR de `preprod` vers `qualif`, de `qualif` vers `main` et de `qualif` vers `preprod` se mergent par un commit de fusion, « Create a merge commit » sur GitHub, jamais par « Rebase and merge » : les commits gardent leurs identifiants d'une branche à l'autre, et une correction de la qualification revient sur `preprod` sans ramener en double ceux de la release ([#491](https://github.com/dascritch/machincast/issues/491)).
	Les PR d'un ticket, vers `preprod` ou vers `qualif`, peuvent se merger comme avant.

## Definition of done

Un ticket n'est terminé que si :

- ses scénarios BDD ont été écrits d'abord, vus en échec, puis réussis ;
- `bin/Machin dev-test --scenarios` passe, avec les fonctionnalités du ticket et celles qui utilisent ses modules, plus `wrapper` si le wrapper, `install.sh` ou la configuration change ; la PR dit lesquelles ont tourné ([Quels tests lancer](tests.md#quels-tests-lancer), [#408](https://github.com/dascritch/machincast/issues/408)).
	La suite complète revient au ticket « Tests, revue de code et performances », tous les 10 tickets fermés, et à la PR de chaque release candidate, de `preprod` vers `qualif` ([Branches](#branches)) ;
- ses fonctions et ses actions externes sont documentées pour les humains ([#71](https://github.com/dascritch/machincast/issues/71)) : tout ce qu'un utilisateur ou un administrateur voit ou déclenche, c'est-à-dire les commandes, options et codes de retour, les clés de configuration, les fichiers produits, les messages affichés et les effets sur le système (base, journal, sortie audio, fichiers sonores) ; toute page ajoutée ou modifiée figure dans le sommaire `README.md` de son guide ([#74](https://github.com/dascritch/machincast/issues/74)), et [documentation.md](documentation.md) dit dans quel guide ;
- la spécification et les règles de développement sont à jour ; une règle nouvelle s'écrit dans la page de son sujet, et [`AGENTS.md`](../../../AGENTS.md), qu'un agent de code charge à chaque session, n'en garde qu'une ligne et un lien, si l'oublier coûte cher ([#988](https://github.com/dascritch/machincast/issues/988)).

Le modèle de description de PR ([`.github/pull_request_template.md`](../../../.github/pull_request_template.md)) reprend ces points en cases à cocher, dont « documentation humaine à jour », cochées avant la demande de relecture.
Un scénario de [`documentation.feature`](../../../tests/features/documentation.feature) vérifie que cette section, le renvoi de `AGENTS.md` et la case du modèle de PR existent.

## Références aux tickets et aux PR

Toute référence à un ticket ou à une PR est un lien, jamais un numéro nu :

- en Markdown : `[#51](https://github.com/dascritch/machincast/issues/51)` ou `[PR #56](https://github.com/dascritch/machincast/pull/56)` ;
- dans un commentaire de code, une docstring ou un message : l'URL complète, par exemple `https://github.com/dascritch/machincast/issues/51`.

Le [guide de l'antenne](documentation.md#quel-guide-pour-quel-public) et les guides des plugins n'en citent aucun.
Un scénario ([`tests/features/references.feature`](../../../tests/features/references.feature)) refuse les références nues, partout, migrations comprises.

## Messages de commit

Format Conventional Commits.
Sous la première ligne, après une ligne vide : l'URL du ticket, puis à la ligne suivante le titre du ticket.

```
feat(lecture): bascule immédiate sur un événement prioritaire

https://github.com/dascritch/machincast/issues/123
Bascule sur un événement de priorité supérieure
```

Portées usuelles : `interface`, `lecture`, `indexation`, `intranet`, `prepare`, `plugins` ou le nom du plugin, `wrapper`, `install`, `db`, `doc`, `tests`.

## Corrections d'une PR ouverte

Une correction d'une PR ouverte, demandée en relecture ou trouvée ensuite, est un **nouveau commit** ([#131](https://github.com/dascritch/machincast/issues/131)).
Le relecteur voit ainsi ce qui a changé depuis sa dernière relecture.

- Jamais de `git commit --amend` : un commit déjà poussé n'est jamais modifié.
- Pour remettre la branche d'une PR à jour avec sa branche de base, `preprod` pour un ticket, `qualif` pour une correction de la qualification (par exemple après la fusion d'une autre PR qui touche les mêmes fichiers), `git rebase` sur elle, jamais un commit de fusion : chaque commit est rejoué tel quel, et un conflit se résout dans le commit qui le provoque.
	La branche se pousse alors avec `git push --force-with-lease`, jamais `--force`, qui écraserait un commit poussé entre-temps.
- Le message suit le format ci-dessus, lié au même ticket, avec le type qui convient : `fix` pour un défaut, `refactor`, `test` ou `docs` pour le reste.
	Par exemple :

```
fix(interface): le dépôt d'un fichier sonore n'est accepté que comme une copie

https://github.com/dascritch/machincast/issues/31
Écran de détails d'une banque
```
