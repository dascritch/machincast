# Règles — Messages et traductions

À lire avant d'ajouter ou de changer un texte montré, ou un message de log.

MachinCast parle la langue de la session ([#360](https://github.com/dascritch/machincast/issues/360)) : celle de `LANGUAGE`, `LC_ALL`, `LC_MESSAGES` puis `LANG`, la première renseignée ; l'anglais pour une langue sans catalogue.
Les trois binaires de service, `Machin_player`, `Machin_cast` et `Machin_webserver`, suivent `service.language` de la configuration ([#855](https://github.com/dascritch/machincast/issues/855)) : les textes traduits des modules se fixent à l'import, avant que la configuration soit lue, donc `cli.launch` les relance une fois avec `LANGUAGE` (`machincast.service_language.relaunch`, qui ne se relance jamais deux fois : le service relancé trouve la langue dans `LANGUAGE`) ; `Machin_interface` garde la langue de sa session.
Le code écrit ses messages en anglais, la langue source ; chaque autre langue a son catalogue gettext, [`src/machincast/locale/<langue>/LC_MESSAGES/machincast.po`](../../../src/machincast/locale/fr/LC_MESSAGES/machincast.po), versionné et lu tel quel par [`machincast.i18n`](../../../src/machincast/i18n.py) : il n'y a ni `.mo` ni `.qm` à compiler.

- **Python** : un message montré s'écrit `_("…")`, importé de `machincast.i18n`.
	Ses valeurs sont des champs nommés, remplis après la traduction : `_("{count} files read in {directory}").format(count=count, directory=directory)`, jamais une f-string, que le catalogue ne connaîtrait pas, ni une phrase assemblée de morceaux : une traduction doit pouvoir déplacer les champs et accorder les mots.
	Un nombre s'accorde par `counted("{count} file", "{count} files", count)` (ou `ngettext`) ; un même mot anglais aux traductions différentes se distingue par `pgettext("contexte", "…")` ; le nom d'un jour dans une phrase, par `grid.day_in_text`, sans majuscule en français et avec en anglais ([#1022](https://github.com/dascritch/machincast/issues/1022)) ; une date passe par `short_date` ou `date_and_hour`.
- **Log** : `kind` et `message` de la table `log` se gardent en anglais, marqués `N_("…")` (et `N_counted`) pour le catalogue ; l'interface, le journal et les exports les traduisent à l'affichage par `logged()`, qui reconnaît les gabarits du catalogue.
	Une date y est écrite en ISO 8601 (`2026-10-20 20:00`), un nombre décimal avec un point ; `logged()` les montre à la façon de la langue, `20/10/2026 à 20:00` et `10,5` en français.
	Un nom entre guillemets, `“{name}”`, est gardé tel quel.
	Une phrase stockée est un seul gabarit, jamais deux gabarits accolés par une espace.
- **Écrans** : les textes des `.ui` sont en anglais ; `pyside6-uic` les passe à `QCoreApplication.translate`, que `ScreenCatalog` ([`application.py`](../../../src/machincast/interface/application.py)) traduit par le même catalogue.
	Un texte qui ne se traduit pas (un symbole, un format) porte `notr="true"`.
- **Bash** : le wrapper et `install.sh` écrivent `t '…'` ou `tf 'format %s' "${valeur}"`, et `etape`, `info`, `echec` d'`install.sh` prennent un format de `printf` suivi de ses valeurs ([`bin/i18n.bash`](../../../bin/i18n.bash)).
	Le message est entre apostrophes, en un seul morceau, pour être relevé.
- **Ne se traduisent pas** : les noms du code, les clés et valeurs des formats échangés (configuration, socket d'état, CSV de l'airplay et de la simulation), les unités systemd et la règle polkit, écrites en anglais.
- **Catalogue** : après tout ajout ou changement de message (ses références ne donnent que le fichier, sans numéro de ligne : déplacer du code ne le change pas), `python -m machincast.catalog` relève les messages du code, des écrans et des scripts, met à jour chaque `.po` et le catalogue bash qui en découle (`machincast.bash`), sans perdre les traductions existantes ; on traduit ensuite les messages nouveaux, et ceux passés du singulier au pluriel ou l'inverse, laissés vides, dont l'outil donne le compte ([#1240](https://github.com/dascritch/machincast/issues/1240)).
	Le scénario [`language.feature`](../../../tests/features/language.feature) échoue tant qu'un catalogue n'est pas à jour, qu'un message n'y est pas traduit, ou qu'une traduction perd un champ de son message.
- **Tests** : les scénarios se jouent en français, la langue de leurs textes attendus, fixée par [`tests/__init__.py`](../../../tests/__init__.py) avant tout import de `machincast`, et par `tests/wrapper/aide_test.bash` pour bats ; `language.feature` vérifie l'anglais et le repli.
	Un message gardé en anglais dans le log se vérifie en anglais en base.
