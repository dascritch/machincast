# Agent de code

[Guide du développement](README.md) › Agent de code

Cette page s'adresse à qui développe MachinCast avec un agent de code, Claude Code en premier lieu ([#991](https://github.com/dascritch/machincast/issues/991)). Elle dit ce que le dépôt lui donne, ce qui reste sur chaque poste, et comment l'entretenir. Le poste s'installe d'abord par `./install.sh --dev` ([Poste de développement](poste.md)).

## Ce que le dépôt donne à l'agent

| Fichier | Ce qu'il contient |
| --- | --- |
| [`AGENTS.md`](../../../AGENTS.md) | Les commandes du quotidien, la règle à lire selon le code modifié, ce qui ne s'ouvre pas, et les impératifs. L'agent le charge à chaque session : 6 Ko au plus. |
| [`CLAUDE.md`](../../../CLAUDE.md) | Une ligne, `@AGENTS.md`, par laquelle Claude Code le charge. `.cursorrules` et `.github/copilot-instructions.md` y envoient Cursor et Copilot. |
| [`.claude/settings.json`](../../../.claude/settings.json) | [Le contrôle après chaque modification](#le-contrôle-après-chaque-modification). |
| [`doc/fr/regles`](../regles/developpement.md) | Le texte des règles, une page par sujet. L'agent n'ouvre que celle du code qu'il modifie. |
| [`doc/fr/spec.md`](../spec.md) | Le sommaire de la spécification, qui a une page par chapitre ou par écran. |

Une consigne nouvelle s'écrit dans la règle de son sujet. `AGENTS.md` n'en reçoit qu'une ligne et un lien, et seulement si l'oublier coûte cher : au-delà de 6 Ko, un scénario échoue.

### Le contrôle après chaque modification

Après chaque fichier qu'il modifie dans `src/machincast/player/`, `src/machincast/plugins/` ou `plugins/`, Claude Code lance `harness/hook.py` ([#1155](https://github.com/dascritch/machincast/issues/1155)). Il y joue les [règles d'architecture](../regles/architecture.md#où-sont-les-écarts) que tout le dépôt suit déjà, sur ce seul fichier, en un dixième de seconde. Si l'une est enfreinte, l'agent reçoit le fichier, la ligne et la règle, et corrige avant de continuer :

```
Règles d'architecture enfreintes, doc/fr/regles/architecture.md :
src/machincast/player/rundown.py:1163 : lit plugins.active() (règle 9, Machin player reçoit les points des plugins de son point d'entrée)
```

Le contrôle ne fait que lire. Il demande le `python3` du poste, sans venv. Il ne joue donc pas les règles qui suivent les imports d'un module à l'autre, qui demandent `grimp` ; la CI les joue. Claude Code demande une fois d'approuver le dépôt avant de le lancer ; `/hooks` le montre. Un autre agent de code ne lit pas ce réglage : la CI joue les mêmes règles à chaque PR.

## Ce qui reste sur chaque poste

| Fichier | Ce qu'il contient |
| --- | --- |
| `.claude/settings.local.json` | Les réglages de Claude Code pour ce dépôt, dont les autorisations déjà données. |
| `CLAUDE.local.md` | Des consignes personnelles pour ce dépôt, chargées avec celles d'`AGENTS.md`. |
| `.claude/worktrees/` | Les copies de travail des [sessions en parallèle](#travailler-en-parallèle). |
| `.code-review-graph/` | Le [graphe du code](#code-review-graph-facultatif), s'il est installé : environ 90 Mo. |
| `~/.claude/` et `~/.claude.json` | La configuration de Claude Code pour le compte : réglages, serveurs MCP, et la mémoire que Claude écrit lui-même sur chaque projet. |

Git ignore les quatre premiers. `.claude/settings.json` est au contraire dans le dépôt, le même pour tous les postes : le changer passe par un ticket, comme ajouter un `.mcp.json`, que le dépôt n'a pas.

## Mesurer le contexte

Ce que l'agent charge avant la première question se lit dans une session neuve, ouverte à la racine du dépôt :

```
/context
```

La commande donne la part de chaque catégorie et les fichiers de consignes chargés ; en plein écran, `/context all` les détaille.

- **Les consignes et la mémoire** : `AGENTS.md`, le même pour tous, puis ce qui est propre au poste, `CLAUDE.local.md`, `~/.claude/CLAUDE.md` et la mémoire de Claude. `/memory` les ouvre.
- **Les serveurs MCP** : leurs outils, voir ci-dessous.

La mesure se refait après un changement d'`AGENTS.md` ou l'ajout d'un serveur MCP. Elle se note dans le ticket avec la version de Claude Code, `claude --version`.

## Serveurs MCP

MachinCast n'en demande aucun. Chaque serveur ajoute au contexte au moins le nom de ses outils, même s'il ne sert pas : `/mcp` liste ceux de la session, et permet d'en éteindre un pour ce dépôt seulement.

### code-review-graph, facultatif

[code-review-graph](https://github.com/tirth8205/code-review-graph) construit un graphe du code : qui appelle quoi, quels tests couvrent quoi. L'agent l'interroge au lieu d'ouvrir les fichiers un par un. Il sert pour relire une PR ou refactoriser ; un petit ticket s'en passe. Tout se calcule sur le poste.

```bash
sudo apt install pipx
pipx ensurepath                      # puis ouvrir un nouveau terminal
pipx install code-review-graph
cd <répertoire de MachinCast>
code-review-graph build              # une demi-minute
claude mcp add code-review-graph -- code-review-graph serve
claude mcp list                      # code-review-graph : « Connected »
```

`claude mcp add` inscrit le serveur dans `~/.claude.json`, pour ce dépôt et ce compte. **Ne pas lancer `code-review-graph install`**, que propose sa documentation : cette commande ajoute une quarantaine de lignes à `CLAUDE.md`, donc à chaque session de toute l'équipe, et écrit `.mcp.json`, `.claude/settings.json` et des hooks git.

Le graphe ne suit pas le code tout seul. Depuis la racine du dépôt :

```bash
code-review-graph status             # le commit du graphe
code-review-graph update             # après un git pull ou un changement de branche : les fichiers changés
code-review-graph build              # après une mise à jour de l'outil : tout reconstruire
```

Pour s'en défaire : `claude mcp remove code-review-graph`, `pipx uninstall code-review-graph`, puis effacer `.code-review-graph/`.

## Travailler en parallèle

Deux sessions qui modifient le même répertoire se gênent. Un *worktree* de git donne à chacune sa copie de travail et sa branche. Le créer par git, et non par `claude --worktree`, qui partirait de `main` : un ticket part de `preprod` ([Branches](../regles/developpement.md#branches)).

```bash
git fetch
git worktree add .claude/worktrees/123 -b dev/123-sujet origin/preprod
cd .claude/worktrees/123
python3 -m venv .venv
.venv/bin/pip install --constraint constraints.txt --editable ".[dev]"
claude
```

- **Un `.venv` par worktree** : celui du dépôt lancerait les tests sur le code du dépôt, et non sur celui du worktree, MachinCast y étant installé en mode éditable.
- **Une suite de tests à la fois** : tous les worktrees partagent la base de test, que les scénarios vident. Pour en lancer deux, donner sa base à l'un, par `MACHINCAST_CONFIG_TEST` ([Poste de développement](poste.md)).

Pour relire une PR, `claude --worktree <adresse de la PR>` ouvre une session sur son code.

### Retirer les worktrees terminés

Un worktree se retire quand sa PR est fermée ou fusionnée, depuis la racine du dépôt :

```bash
git fetch --prune
git worktree list
gh pr view dev/123-sujet --json state     # MERGED ou CLOSED ; ou regarder la PR sur GitHub
git worktree remove .claude/worktrees/123
git branch -D dev/123-sujet
```

`git worktree remove` efface aussi le `.venv` et les autres fichiers ignorés. Elle refuse s'il reste des modifications ou des fichiers nouveaux : les enregistrer ou les jeter d'abord. Si git dit le worktree verrouillé (*locked*) par une session terminée, `git worktree unlock .claude/worktrees/123` le libère. `git worktree prune` oublie ceux dont le répertoire a été effacé à la main.
