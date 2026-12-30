# Code metrics

The CI computes the metrics of each PR, compared with its base branch, and publishes them as a comment or in the summary of the job ([#738](https://github.com/dascritch/machincast/issues/738)).
They are **landmarks**, not a grading scale: the code of MachinCast starts from high figures, and the goal is to bring them down refactoring after refactoring.

## What is measured

The scope is `src/machincast/`, without `interface/ui/` (screens compiled by `pyside6-uic`) and without the tests.

| Measure | What it tells | Expected value | Wished direction |
| --- | --- | --- | --- |
| Volume of code read (tokens, `o200k_base`) | The reading cost of the code, without comments, docstrings or formatting | None | Less |
| Paths to test, worst function (cyclomatic complexity) | The number of test cases to cover the most branched function | ≤ 10 per function (McCabe) | Less |
| Weight of the methods, worst class (WMC) | The sum of the complexities of the methods of a class | ≤ 50 per class | Less |
| Reading difficulty (cognitive complexity) | The difficulty of understanding, which punishes nesting | None, it follows the cyclomatic one | Less |
| Cohesion, worst class (TCC) | The share of the pairs of methods that share an attribute | ≥ 0.5 (Bieman and Kang) | More |
| Lack of cohesion, worst class (LCOM*) | The same thing the other way round: 1 means several classes stuck together | ≤ 0.5 (Henderson-Sellers) | Less |
| Outgoing dependencies, worst class (fan-out) | The number of types a class depends on | ≤ 7 | Less |
| Total coupling, worst class (CBO) | The types the class depends on, plus those that depend on it | ≤ 14 (Chidamber and Kemerer) | Less |
| Distance from the ideal architecture (Martin's D) | The average D of the layers, weighted by their number of modules | ≤ 0.3 (Robert Martin) | Less |
| Links towards a more unstable layer | The links towards a layer more unstable than oneself | 0 | Less |
| State modifiable after construction | The attributes that can be reassigned after construction | None, a thermometer | To watch |
| Assignments, loops, lambdas | Style signals, without judgement | None, thermometers | To watch |

A value outside its expected value shows in **bold** in the comment, like a blood test.
These thresholds come from the literature and remain landmarks: none blocks a PR.

The comment also shows the **worst classes** (the most coupled, then the most complex) and the **layers**: Ca, Ce, I, A, D, and the layers each depends on.

## The layers

A layer is a subpackage of `machincast/`: `player`, `indexer`, `interface`, `shared`, `plugins`, `webserver`.
The modules placed directly in `machincast/` have no layer: they are shared tools.

- **Ca**: the modules of other layers that import this one.
- **Ce**: the modules of the layer that import another layer.
- **I** (instability) = Ce / (Ca + Ce), from 0 (stable) to 1 (unstable).
- **A** (abstractness): the share of abstract classes (`Protocol`, `ABC`, `@abstractmethod`).
- **D** (distance) = |A + I − 1|, from 0 (on the main sequence) to 1.

The comment puts in **bold** a layer whose D exceeds 0.3: it is stable and concrete, or unstable and abstract.

## Running it by hand

```bash
# Dependencies of the harness, with the versions of the repository
pip install -c constraints.txt tiktoken radon cognitive-complexity pytest ruff mypy

# The measures of the scope, and the detail per class in JSON
python -m harness.metrics
python -m harness.metrics --json rapport.json

# The PR comment, compared with the base branch
python -m harness.metrics_comment --base-ref origin/preprod --base-label preprod --output metriques.md

# The tests, the lint and the types of the harness
python -m pytest --noconftest harness/tests
ruff check harness && ruff format --check harness && mypy --strict harness
```

`--noconftest` avoids the fixtures of the scenarios, which need PostgreSQL, Qt and GStreamer.
The harness is part neither of `src/` nor of the scenarios: it reads the code, it does not serve it.

## The CI

`.github/workflows/metriques.yml` has three jobs:

- **Harness**: `ruff`, `mypy --strict` and the tests of the harness. It fails in case of a problem, so that a broken harness does not publish false figures.
- **Code metrics**: computes the comment, adds it to the summary of the job and publishes it as a PR comment, updating the existing comment.
  It is informative (`continue-on-error`): the figures never refuse a PR.
  A PR opened from a fork cannot write a comment, the token is read-only there: its measures stay in the summary of the job.
- **Code quality**: `ruff check` and `ruff format --check` on the whole repository, `mypy --strict` on `src/`, published in a second comment.
  A fault makes the job fail; for it to refuse the merge, it must be declared as a required check in the ruleset of the repository.
  The comment is published even on failure, to explain why.

The CI runs neither `pytest` nor `bats`: the suite of the scenarios, which needs PostgreSQL, Qt and GStreamer, stays in `bin/Machin dev-test`.

The quality comment is run by hand with `python -m harness.quality --output qualite.md`; the command exits in error as soon as a check finds a problem.

## Accepted limits

- The coupling reads the names, it does not resolve the types: an annotation written as a string is not read.
- `mypy` follows the imports: the screens compiled by `pyside6-uic` are typed despite their exclusion from the lint.
- The standard library and the third-party libraries of the project (`PySide6`, `gi`, `psycopg`, `yoyo`, `magic`, `tomlkit`) do not count in the coupling: they form the base.
- The tokens are not the exact split of every model, but the variations from one PR to the next are faithful.
- The reference figures are those of the CI, in Python 3.12: `ast.unparse` can change a few tokens from one version of Python to another.
- A metric is a thermometer: writing code to bring a figure down produces strange code.
