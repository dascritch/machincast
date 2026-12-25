# MachinCast

Système automatisé de diffusion sonore pour radio, sous Linux : il fournit un fil antenne en dehors des émissions en direct, à partir de banques de sonores et d'événements horaires.

Spécification fonctionnelle : [doc/fr/spec.md](doc/fr/spec.md), le sommaire de ses pages. N'ouvrir que celle du sujet : « spec § 8.3 » est `doc/fr/spec/8-interface-graphique/8.3-*.md`, « § 4.7 » une section de `doc/fr/spec/4-*.md`.

## Stack

Python · PySide6 (Qt 6.10) · PostgreSQL via socket Unix (psycopg 3, auth peer) · GStreamer (PyGObject) · yoyo-migrations · pytest-bdd, pytest-qt, bats · ruff, mypy strict · cible Ubuntu 26.04 LTS.

## Commandes

```bash
# Prérequis système : uniquement ce que pip ne peut pas fournir (https://github.com/dascritch/machincast/issues/51)
# — compilation de PyGObject, GStreamer et ses plugins (plugins-bad : AAC et encodeurs des tests), libmagic (type
# des fichiers, https://github.com/dascritch/machincast/issues/121), PostgreSQL, autocomplétion bash, setfacl et
# WirePlumber (lecture et PipeWire du service de diffusion, https://github.com/dascritch/machincast/issues/381)
sudo apt install python3-venv python3-dev build-essential pkg-config libgirepository-2.0-dev libcairo2-dev \
	gir1.2-gstreamer-1.0 gstreamer1.0-plugins-base gstreamer1.0-plugins-good gstreamer1.0-plugins-bad \
	gstreamer1.0-alsa gstreamer1.0-pulseaudio gstreamer1.0-pipewire pipewire-bin libmagic1t64 postgresql bash-completion acl wireplumber
# Outils de développement du wrapper bash, desktop-file-validate pour le raccourci de l'interface, et PipeWire et
# WirePlumber pour les scénarios du verrou des sorties (https://github.com/dascritch/machincast/issues/345)
sudo apt install bats shellcheck desktop-file-utils pipewire wireplumber

# Installation d'un poste, relançable : ./install.sh (--simulation pour voir les commandes sans les exécuter,
# --dev pour ajouter bats, shellcheck, desktop-file-utils, pipewire, wireplumber et les dépendances de test)
# Installation de dev : venv isolé, jamais --system-site-packages (https://github.com/dascritch/machincast/issues/51)
python3 -m venv .venv && . .venv/bin/activate && pip install -c constraints.txt -e ".[dev]"   # procédure complète : INSTALL.md
cp machincast.exemple.toml machincast.toml   # puis l'adapter ; jamais versionné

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
ruff check . && ruff format --check . && mypy --strict src/
shellcheck -x install.sh bin/Machin bin/i18n.bash bash-completion/Machin tests/wrapper/*.bash tests/wrapper/*.bats

# Métriques et qualité du code (harnais, https://github.com/dascritch/machincast/issues/738)
python -m harness.metrics
python -m harness.quality
pytest --noconftest harness/tests

# Tests : configuration tests/configuration-test.toml, ou celle désignée par MACHINCAST_CONFIG_TEST
# (les scénarios de base de données sont ignorés si PostgreSQL est injoignable)
pytest
bats tests/wrapper

# Schéma de la base de test, à la main
yoyo apply --batch --database "postgresql+psycopg:///machincast_test?host=/var/run/postgresql" src/machincast/migrations/

# Wrapper : prend les binaires dans .venv, sans qu'il soit activé
bin/Machin --help
bin/Machin player --help

# Lancement avec une configuration précise, suivi des logs du service
bin/Machin player --config <fichier>
bin/Machin indexer --full-audit   # par défaut : indexation rapide, seuls les sonores en aperçu sont décodés
bin/Machin logs
bin/Machin maintenance-db   # sauvegarde (pg_dump), schéma et rôles, VACUUM ANALYZE de la base de production

# Autocomplétion dans le shell courant
source bash-completion/Machin
```

## Règles selon le contexte

Lire le bloc correspondant **avant** de modifier le code concerné :

| Contexte | Règles |
| --- | --- |
| Toute modification (tickets, commits, style, tabulations) | [doc/fr/regles/developpement.md](doc/fr/regles/developpement.md) |
| Écrire ou lancer des tests | [doc/fr/regles/tests.md](doc/fr/regles/tests.md) |
| Toute modification de `src/` ou de `plugins/` (base de données, dépendances, couches) | [doc/fr/regles/architecture.md](doc/fr/regles/architecture.md) |
| Schéma, requêtes, droits | [doc/fr/regles/base-de-donnees.md](doc/fr/regles/base-de-donnees.md) |
| `Machin_player` | [doc/fr/regles/binaire-lecture.md](doc/fr/regles/binaire-lecture.md) |
| `Machin_indexer` | [doc/fr/regles/indexation.md](doc/fr/regles/indexation.md) |
| `Machin_interface` | [doc/fr/regles/interface.md](doc/fr/regles/interface.md) |
| Wrapper `Machin`, configuration, `install.sh` | [doc/fr/regles/wrapper.md](doc/fr/regles/wrapper.md) |
| Plugins | [doc/fr/developpement/plugins.md](doc/fr/developpement/plugins.md) |
| Métriques de code et harnais | [doc/fr/developpement/metriques.md](doc/fr/developpement/metriques.md) |

## Impératifs

- TDD avec scénarios BDD : pas de fonctionnalité sans test.
- **Architecture ([doc/fr/regles/architecture.md](doc/fr/regles/architecture.md), [#738](https://github.com/dascritch/machincast/issues/738)) : seuls les adaptateurs et les points d'entrée (`__main__.py`) touchent la base ; le code métier reçoit un port, jamais une `connection` ; aucune connexion optionnelle (`if connection is not None`) ; les dépendances sont injectées, et `plugins.active()` ne se lit que dans les points d'entrée.** Un changement n'ajoute aucun écart à ces règles, même si le code voisin en a : l'existant ne vaut pas exemple.
- Un commit par fonctionnalité, lié à un ticket GitHub Issues. Sans ticket, proposer une user story et attendre.
- Un ticket part de `preprod` et y revient par une PR, sans la suite complète ; une release candidate passe de `preprod` à `qualif` avec la suite complète, la documentation à jour, traduite et ses captures refaites, tourne une semaine, puis passe de `qualif` à `main` ; une correction de la qualification part de `qualif` (branche `fix/<n>-<sujet>`) et y revient, puis revient sur `preprod` ; les PR entre branches protégées se mergent par un commit de fusion, jamais par rebase ([#480](https://github.com/dascritch/machincast/issues/480), [Branches](doc/fr/regles/developpement.md#branches)).
- Une correction d'une PR ouverte est un nouveau commit, jamais un amend ([#131](https://github.com/dascritch/machincast/issues/131)). Une branche se remet à jour avec sa branche de base (`preprod` pour un ticket) par `git rebase`, jamais par un commit de fusion, puis `git push --force-with-lease` ; voir [doc/fr/regles/developpement.md](doc/fr/regles/developpement.md#corrections-dune-pr-ouverte).
- **Une branche de ticket est toujours poussée sur le dépôt amont (`upstream`, `https://github.com/dascritch/machincast.git`), jamais sur un fork personnel.** La PR est ouverte depuis `upstream` vers `upstream/preprod`. Pousser sur un fork rend la PR cross-repo : les jobs CI (métriques, qualité) ne publient pas leurs commentaires sur la PR, et les checks de fusion sont dégradés.
- Indentation par **tabulations**.
- Ne jamais toucher à la base de production pendant les tests.
- **Un fichier sonore n'est jamais supprimé, renommé, déplacé, remplacé ni écrit par MachinCast**, quels que soient les changements de son entrée dans `sonores` ([#96](https://github.com/dascritch/machincast/issues/96)). Un répertoire de banque non plus : supprimer un sonore ou une banque ne supprime que son entrée en base ([#33](https://github.com/dascritch/machincast/issues/33)). Seule exception : le déplacement hors d'un répertoire personnel, accepté explicitement à `install.sh --service` ([#381](https://github.com/dascritch/machincast/issues/381)). Voir [doc/fr/regles/developpement.md](doc/fr/regles/developpement.md#fichiers-sonores).
- **MachinCast ne modifie, ne remplace ni n'efface que les fichiers de sa liste**, `fichiers-machincast.txt`, à côté de la configuration, où il inscrit ceux qu'il crée ; jamais un autre fichier ([#652](https://github.com/dascritch/machincast/issues/652), `machincast.created_files`, voir [doc/fr/regles/developpement.md](doc/fr/regles/developpement.md#fichiers-sonores)).
- **Les droits d'un répertoire personnel (`~`) ou d'une arborescence du système (`/etc`, `/usr`, `/media`, `/mnt`…) ne changent jamais** ([#381](https://github.com/dascritch/machincast/issues/381), `machincast.access.sensitive_tree`).
- Un ticket n'est terminé que si ses fonctions et actions externes sont documentées pour les humains : voir la [definition of done](doc/fr/regles/developpement.md#definition-of-done).
- **Toute page ajoutée ou modifiée dans un dossier de documentation (`doc/fr/<guide>/`) doit figurer dans son sommaire `doc/fr/<guide>/README.md`** ([#74](https://github.com/dascritch/machincast/issues/74), [tests.md](doc/fr/regles/tests.md)).
