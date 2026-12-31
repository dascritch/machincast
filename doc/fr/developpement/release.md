# Publier une version

Chaque version publiée de MachinCast a son tag git, `v<version>`, sa release GitHub, avec son archive `.tar.gz`, et ses informations à jour pour l'équipe de l'antenne et l'administrateur du poste ([#208](https://github.com/dascritch/machincast/issues/208), [#41](https://github.com/dascritch/machincast/issues/41)). Les versions d'avant 1.0 se publient en pré-version (`prerelease`).

## Ce que voit l'équipe de l'antenne

- **Aide → Version** dit la version installée, et sa date de publication (`MachinCast 0.9.0, publiée le 2026-10-28, commit 1a2b3c4.`). Installée depuis le dépôt git, après le commit de la release, elle compte aussi les modifications qui ont suivi (`…, plus 3 modifications, la dernière le 2026-10-30 à 15:00, commit 5d6e7f8.`). Sous ce texte, les nouveautés de la version.
- **Aide → Documentation** ouvre le guide de l'antenne du tag de la release, quand le code installé est celui de la release ; celui de `main` sinon.
- **Les nouveautés** de la version installée s'ouvrent une fois, au premier lancement de l'interface qui la découvre, pour chaque compte (la version vue est retenue dans `~/.config/machincast/vues.ini`).

Tout vient du tag `v<version>` et des fichiers des nouveautés, un par langue ([#369](https://github.com/dascritch/machincast/issues/369)) : `src/machincast/interface/news.fr.md` en français, `src/machincast/interface/news.md` en anglais (`machincast.interface.version`). L'interface montre celui de la langue de la session, `news.<langue>.md`, et `news.md` pour une langue qui n'a pas le sien.

## Le chemin d'une version

Une version passe par trois branches protégées ([Branches](../regles/developpement.md#branches), [#480](https://github.com/dascritch/machincast/issues/480)) :

1. **`preprod`** reçoit les tickets, puis le commit « Version <version> » ([Préparer la version](#préparer-la-version)).
2. **`qualif`** reçoit la release candidate, par une PR de `preprod` vers `qualif`. Cette PR s'accompagne de la suite complète, de la documentation à jour, de sa traduction anglaise et de ses captures d'écran refaites : les étapes 6 à 9 ci-dessous. La release candidate tourne ensuite une semaine à l'antenne. Un défaut trouvé pendant cette semaine se corrige par un ticket dont la branche, `fix/<numéro>-<sujet>`, part de `qualif` et y revient par une PR : la release candidate n'embarque ainsi aucune nouvelle fonctionnalité de `preprod`. La correction met à jour la documentation dans les deux langues, puisque la traduction est déjà faite, et ajoute son ticket aux notes de la version ([Branches](../regles/developpement.md#branches)). La correction revient ensuite sur `preprod` par une PR de `qualif` vers `preprod`, et la semaine reprend.
3. **`main`** reçoit la version qualifiée, par une PR de `qualif` vers `main`, puis elle est taguée et publiée ([Publier](#publier)).

Les PR entre ces branches se mergent par un commit de fusion, « Create a merge commit », jamais par « Rebase and merge », pour que les commits gardent leurs identifiants d'une branche à l'autre ([Branches](../regles/developpement.md#branches)).

## Préparer la version

Sur une branche `release/<version>`, tirée de `preprod`, en un seul commit, « Version <version> », lié aux tickets de la release, puis une PR vers `preprod` :

1. **Le numéro**, dans `pyproject.toml`. Avant 1.0 : `0.<mineure>.<correctif>`. Et **`constraints.txt`**, les versions exactes des dépendances ([#438](https://github.com/dascritch/machincast/issues/438)) : dans un venv neuf, `pip install --editable ".[dev]"` sans contrainte, la suite complète, puis `pip freeze --exclude-editable | sort -f` en gardant l'en-tête du fichier. PySide6 reste à la version de Qt de Kubuntu, que `pyproject.toml` fixe ([#728](https://github.com/dascritch/machincast/issues/728)) : la comparer à `apt-cache policy libqt6core6t64`. Le scénario « Chaque dépendance déclarée a sa version exacte dans constraints.txt » refuse une dépendance de `pyproject.toml` qui n'y serait pas.
2. **Les tickets résolus** depuis la release précédente (ou depuis le début du dépôt, pour la première) :

   ```bash
   gh api --paginate "repos/dascritch/machincast/issues?state=closed&since=<date de la release précédente>T00:00:00Z" \
   	--jq '.[] | select(.pull_request == null) | "\(.number)\t\(.closed_at)\t\(.user.login)\t\(.title)"'
   ```

   Garder ceux fermés depuis la release précédente comme résolus, pas ceux fermés comme doublons ou abandonnés (`state_reason` : `not_planned`). Les personnes qui ont ouvert un ticket ou l'ont commenté se lisent par `.user.login` et par les commentaires de chaque ticket.
3. **`RELEASE.fr.md`**, à la racine, puis sa traduction anglaise, `RELEASE.md` : une nouvelle section en tête, avant celle de la version précédente, titrée `## <version> — <AAAA-MM-JJ>`. Les tickets résolus y sont classés par sujet (antenne, programmation, sonores et indexation, interface, installation et administration…), chacun avec son lien. Elle se termine par les remerciements à tous ceux qui ont signalé un problème, demandé une amélioration ou fait un retour. **Pour la première release, avant 1.0**, ne parler que des fonctionnalités créées : ni le design, ni les améliorations du code ou de la documentation.
4. **Les nouveautés de l'interface**, `src/machincast/interface/news.fr.md`, puis sa traduction anglaise, `src/machincast/interface/news.md`, comme `RELEASE.fr.md` et `RELEASE.md` : la même section, `## <version> — <AAAA-MM-JJ>`, en tête, en quelques lignes pour l'équipe de l'antenne : ce qui change pour elle, sans numéro de ticket ni vocabulaire technique. Une langue qui a son catalogue de traduction peut avoir ses nouveautés, `news.<langue>.md` ; sans elles, sa session montre celles en anglais.
5. **`README.fr.md`** : la ligne `**Version <version>**, publiée le <AAAA-MM-JJ>`, avec le lien vers `RELEASE.fr.md` ; et `README.md`, la ligne `**Version <version>**, released on <AAAA-MM-JJ>`, avec le lien vers `RELEASE.md`.
6. **Le guide de l'antenne**, `doc/fr/utilisateur`, relu d'un bout à l'autre ([#128](https://github.com/dascritch/machincast/issues/128)) : chaque fonctionnalité de la version y est, sans rien de technique.
7. **Ses captures d'écran**, refaites en français et en anglais par `Machin dev-screenshots`, dans le style de KDE ([Captures d'écran du guide de l'antenne](poste.md#captures-décran-du-guide-de-lantenne)), puis relues. Elles ne se refont qu'à la préparation d'une release, sauf si le responsable du projet le demande expressément.
8. **La traduction anglaise** ([#352](https://github.com/dascritch/machincast/issues/352)) : les documents de premier niveau (`README.md`, `INSTALL.md`, `TROUBLESHOOTING.md`, `CONTRIBUTING.md`, `RELEASE.md`) reprennent ce qui a changé dans leur source française, `*.fr.md`, depuis la release précédente, `doc/en/` est retraduit de `doc/fr/`, toutes ses pages ([#764](https://github.com/dascritch/machincast/issues/764), [Langues](../regles/documentation.md#langues)), page pour page, et chaque plugin, son README et ses guides, de leur version française à leur `*.en.md` : un scénario de `documentation.feature` le vérifie. C'est le seul moment où la documentation se retraduit.
9. **Les vérifications**, dans le ticket « Tests, revue de code et performances » ouvert pour cette demande de release ([Quels tests lancer](../regles/tests.md#quels-tests-lancer)) : `Machin dev-test` complet, puis les scénarios `@release`, qui ne tournent pas avec `pytest` : `.venv/bin/pytest -m release` ([Scénarios à lancer avant une version](../../../TROUBLESHOOTING.fr.md#scénarios-à-lancer-avant-une-version)). Les relancer aussi après toute mise à jour de GStreamer ou de libsoup. Puis [la mesure des blocages de GStreamer, processeur saturé](poste.md#mesurer-les-blocages-de-gstreamer), son bilan recopié dans le ticket.

Le scénario « Les informations des versions publiées concordent », dans `tests/features/documentation.feature`, vérifie que les nouveautés, en anglais et en français, `RELEASE.md`, `README.md` et `pyproject.toml` donnent la même version, à la même date.

## Publier

Une fois la semaine de qualification passée, et la PR de `qualif` vers `main` mergée :

```bash
git checkout main && git pull
git tag -a v<version> -m "MachinCast <version>"
git push origin v<version>
git archive --format=tar.gz --prefix=machincast-<version>/ --output=machincast-<version>.tar.gz v<version>
```

Puis créer la release GitHub du tag, intitulée `MachinCast <version>`, en pré-version avant 1.0, avec la section de `RELEASE.md` pour notes et l'archive en pièce jointe.

## Site public

Le tag publie aussi le site public, sur GitHub Pages ([#969](https://github.com/dascritch/machincast/issues/969)) : le workflow `.github/workflows/pages.yml` construit la documentation des utilisateurs avec [Zensical](https://zensical.org/) (`zensical.toml`, [#977](https://github.com/dascritch/machincast/issues/977)), l'ajoute à la branche `gh-pages` sous le numéro de la version avec `mike`, et en fait la version par défaut (`latest`).
Les versions précédentes restent publiées, dans le sélecteur de version du site.
Le site est pour l'équipe de l'antenne et l'administrateur du poste : il a leurs deux guides, et pas les pages pour les développeurs (ce guide, les règles, la spécification, l'architecture), qui se lisent dans un clone du dépôt ([#1036](https://github.com/dascritch/machincast/issues/1036), `FOR_DEVELOPERS` de `harness/site_links.py`).
Avant la construction, `python -m harness.site_links` prépare dans `_doc/` une copie des pages publiées et de l'habillage du site (`pages/assets/`), et dans `_zensical.toml` la configuration avec son menu.
Les liens qui sortent de ces pages y renvoient au dépôt, au tag de la version, et le menu se déduit des pages : une page ajoutée y entre d'elle-même, à la place que lui donne le sommaire de son guide.
Une page ne porte que la partie du menu qui la concerne (`navigation.prune`, [#1036](https://github.com/dascritch/machincast/issues/1036)) : les autres sections y sont un lien vers leur première page. Le menu complet doublait le poids des pages.
Le site s'affiche en thème clair, sombre, ou celui du système du lecteur ; ses couleurs sont dans `pages/assets/site.css`.

- Avant la première publication, un administrateur du dépôt choisit dans « Settings », « Pages », « Deploy from a branch », la branche `gh-pages` : la branche est créée par le premier tag, ou par le premier lancement à la main.
- Pour ajouter une version publiée avant le site, par exemple `v0.9.3`, lancer à la main le workflow « Site public » avec ce tag : il publie sa documentation, sans changer la version courante.
- Pour publier la documentation de `preprod` depuis un clone, sans attendre un tag, sous le nom `preprod` : `PAGES_REF=preprod python -m harness.site_links`, puis `mike deploy --config-file _zensical.toml --push preprod`. Elle ne suit pas les fusions : la republier quand elle doit changer.
- Pour annoncer une version avant sa sortie, la même documentation se publie sous son numéro, avec un titre qui le dit : `mike deploy --config-file _zensical.toml --push --title "0.9.5 (en préparation)" 0.9.5`. À sa sortie, son tag la remplace, titre compris.
- Pour retirer une version : `mike delete --config-file _zensical.toml --push <version>` depuis un clone, une fois la documentation préparée.
- Les diagrammes s'écrivent en blocs ```` ```mermaid ```` : `zensical.toml` les déclare à `pymdownx.superfences`, et le site les dessine ([#973](https://github.com/dascritch/machincast/issues/973)).
- Construction locale : `pip install -r pages/requirements.txt`, puis `python -m harness.site_links && zensical serve --config-file _zensical.toml`, à relancer après un changement dans `doc/`.
- La CI construit le site à chaque PR, avec `--strict` : un lien ou une ancre qui ne mène nulle part la fait échouer.
