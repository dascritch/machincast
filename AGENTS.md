# MachinCast

Système automatisé de diffusion sonore pour radio, sous Linux : il fournit un fil antenne en dehors des émissions en direct, à partir de banques de sonores et d'événements horaires.

Python · PySide6 (Qt 6.10) · PostgreSQL via socket Unix (psycopg 3, auth peer) · GStreamer (PyGObject) · yoyo-migrations · pytest-bdd, pytest-qt, bats · ruff, mypy strict · cible Ubuntu 26.04 LTS.

## Commandes

Installer un poste, ses outils ou sa base de test : [poste de développement](doc/fr/developpement/poste.md).

# Base de test locale (PostgreSQL ≥ 16, authentification peer) : ./install.sh la prépare. Le compte n'a besoin
# d'aucun droit particulier (ni CREATEDB, ni CREATEROLE) : propriétaire de la base, il endosse les quatre rôles
# sans en hériter les droits. Les tests ne créent jamais de compte et n'attribuent jamais de rôle. À la main :
sudo -u postgres createuser "$(id -un)"
sudo -u postgres createdb --owner="$(id -un)" machincast_test
sudo -u postgres psql -c "CREATE ROLE machincast_player NOLOGIN" -c "CREATE ROLE machincast_indexer NOLOGIN" \
	-c "CREATE ROLE machincast_interface NOLOGIN" -c "CREATE ROLE machincast_webserver NOLOGIN"
sudo -u postgres psql -c "GRANT machincast_player, machincast_indexer, machincast_interface, machincast_webserver TO \"$(id -un)\" WITH INHERIT FALSE, SET TRUE"

# Toutes les vérifications ci-dessous d'un coup, avec un bilan par outil (venv non activé) : bin/Machin dev-test
# Pour un ticket : bin/Machin dev-test --scenarios <fonctionnalités…> [wrapper] ; la suite complète, tous les 10
# tickets et à chaque release candidate, de preprod vers qualif (doc/fr/regles/tests.md#quels-tests-lancer)
# Seulement les tests échoués de la dernière vérification, gardés dans tests-echoues.txt : bin/Machin dev-test --failed
# Avec la couverture, sous-processus compris : bin/Machin dev-test --coverage [--scenarios <fonctionnalités…>]
# Sous-shell dans le dépôt, venv activé : bin/Machin dev
# Captures d'écran du guide de l'antenne, sur la base de test : bin/Machin dev-screenshots (doc/fr/developpement/poste.md)

# Qualité
```bash
bin/Machin dev                                                # sous-shell dans le dépôt, venv activé
bin/Machin dev-test --scenarios <fonctionnalités…> [wrapper]  # toutes les vérifications d'un ticket, bilan à la fin
pytest -q --tb=short tests/<famille>/test_<sujet>.py          # un module ; un plugin, à part : plugins/<nom>/tests
bats tests/wrapper                                            # wrapper, install.sh, autocomplétion
ruff check . && ruff format --check . && mypy --strict src/
shellcheck -x install.sh bin/Machin bin/i18n.bash bash-completion/Machin tests/wrapper/*.bash tests/wrapper/*.bats
python -m machincast.catalog                                  # après tout message ajouté ou changé, puis le traduire
```

La PR d'un ticket ne lance jamais la suite complète ([quels tests lancer](doc/fr/regles/tests.md#quels-tests-lancer)), et une longue sortie va dans un fichier, dont on ne lit que la fin et les échecs ([sortie des tests](doc/fr/regles/tests.md#sortie-des-tests)).

## Règles selon le contexte

Lire le bloc correspondant **avant** de modifier le code concerné, et lui seul :

| Contexte | À lire |
| --- | --- |
| Toute modification (tickets, branches, commits, PR) | [développement](doc/fr/regles/developpement.md) |
| Écrire du Python ou du bash, ajouter une dépendance | [code](doc/fr/regles/code.md) |
| Un texte montré, un message de log | [messages](doc/fr/regles/messages.md) |
| Créer, changer, déplacer ou effacer un fichier | [fichiers](doc/fr/regles/fichiers.md) |
| Une page de documentation | [documentation](doc/fr/regles/documentation.md) |
| Écrire ou lancer des tests | [tests](doc/fr/regles/tests.md) |
| Toute modification de `src/` ou de `plugins/` (base de données, dépendances, couches) | [architecture](doc/fr/regles/architecture.md) |
| Schéma, requêtes, droits | [base de données](doc/fr/regles/base-de-donnees.md) |
| `Machin_player` | [binaire lecture](doc/fr/regles/binaire-lecture.md) |
| `Machin_indexer` | [indexation](doc/fr/regles/indexation.md) |
| `Machin_interface` | [interface](doc/fr/regles/interface.md) |
| Wrapper `Machin`, configuration, `install.sh` | [wrapper](doc/fr/regles/wrapper.md) |
| Plugins | [plugins](doc/fr/developpement/plugins.md) |
| Métriques de code et harnais | [métriques](doc/fr/developpement/metriques.md) |
| Comportement attendu, « spec § 8.3 » | [le sommaire de la spécification](doc/fr/spec.md), puis la seule page du sujet : `doc/fr/spec/8-interface-graphique/8.3-*.md` ; « § 4.7 » est une section de `doc/fr/spec/4-*.md` |

**À ne pas ouvrir pour écrire du code.** Si le ticket met une de ces pages à jour, chercher le passage et ne lire que lui :

- la documentation pour les humains : `INSTALL*.md`, `RELEASE*.md`, `doc/fr/utilisateur/` (dont `prise-en-main.md`), `doc/fr/administration/` (dont `commandes.md`) ;
- les fichiers générés ou immenses : `src/machincast/locale/`, `src/machincast/interface/ui/*.py` ;
- l'anglais, `doc/en/` et `*.en.md` : il traduit le français, qui est la source. Il ne s'ouvre que pour traduire, à la préparation d'une release ou pour une page nouvelle.

## Impératifs

- TDD avec scénarios BDD : pas de fonctionnalité sans test, vu d'abord en échec.
- Un commit par fonctionnalité, lié à un ticket GitHub Issues. Sans ticket, proposer une user story et attendre.
- Un ticket part de `preprod`, une correction de la qualification de `qualif`, et y revient par une PR ; sa branche, `dev/<n>-<sujet>`, se pousse sur le dépôt amont, jamais sur un fork. Aucun commit direct sur `preprod`, `qualif` ou `main` ([branches](doc/fr/regles/developpement.md#branches)).
- Une correction d'une PR ouverte est un nouveau commit, jamais un amend. Une branche se remet à jour par `git rebase`, puis `git push --force-with-lease` ([corrections](doc/fr/regles/developpement.md#corrections-dune-pr-ouverte)).
- **Architecture** : seuls les adaptateurs et les points d'entrée touchent la base ; le code métier reçoit un port, jamais une `connection`, et ses dépendances sont injectées. Un écart déjà présent ne vaut pas exemple ([règles](doc/fr/regles/architecture.md)).
- Indentation par **tabulations** ([style](doc/fr/regles/code.md#style-de-code)).
- **Jamais la base de production pendant les tests** : un binaire se lance avec `--config`, sans quoi il l'ouvre ([base de test](doc/fr/regles/tests.md#base-de-test)).
- **Un fichier sonore n'est jamais supprimé, renommé, déplacé, remplacé ni écrit** par MachinCast, un répertoire de banque non plus ([fichiers sonores](doc/fr/regles/fichiers.md#fichiers-sonores), avec la seule exception).
- **MachinCast ne modifie, ne remplace ni n'efface que les fichiers de sa liste**, `fichiers-machincast.txt` ([fichiers écrits](doc/fr/regles/fichiers.md#fichiers-écrits-par-machincast)).
- **Les droits d'un répertoire personnel ou du système** (`~`, `/etc`, `/usr`, `/media`, `/mnt`…) **ne changent jamais** ([droits](doc/fr/regles/fichiers.md#droits)).
- Un ticket n'est terminé qu'avec sa documentation pour les humains, chaque page au sommaire de son guide ([definition of done](doc/fr/regles/developpement.md#definition-of-done)).
