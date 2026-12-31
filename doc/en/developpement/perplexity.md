# Code perplexity

[Development guide](README.md) › Code perplexity

Perplexity measures how predictable the code is to a language model ([#1274](https://github.com/dascritch/machincast/issues/1274)).
It complements the [code metrics](metriques.md), which count tokens and complexity without judging style.

## What it says

For each token, the model gives the probability of that token knowing the ones before it. Perplexity is the exponential of the mean loss:

```
perplexity = exp( −1/n × Σ ln P(tokenᵢ | previous tokens) )
```

- **A low score** marks very predictable code: idiomatic, repetitive, or close to the model's training corpora.
- **A high score** marks code that surprises the model: rare identifiers, business vocabulary, dense algorithm.

A high score invites reading the zone again: surprising code demands more attention from the reader, human or agent. A low score guarantees nothing: mediocre boilerplate is very predictable. Scores are followed over time at constant model; two different models give incomparable scales.

## Running the measurement

The model (`torch` and `transformers`, several hundred MB) is installed separately, in a dedicated venv: it belongs neither to the project dependencies nor to the harness ones.

```bash
python3 -m venv ~/.venvs/perplexity
~/.venvs/perplexity/bin/pip install torch transformers

# The Markdown report on standard output, sorted by decreasing perplexity
~/.venvs/perplexity/bin/python -m harness.perplexity src/machincast/player

# A JSON file, to follow over time
~/.venvs/perplexity/bin/python -m harness.perplexity src/ plugins/ --format json --output perplexity.json

# Another model
~/.venvs/perplexity/bin/python -m harness.perplexity src/ --model Qwen/Qwen2.5-Coder-1.5B
```

The default model is `Qwen/Qwen2.5-Coder-0.5B`, downloaded at the first launch. Choose the model in its base version, without instruction: perplexity is measured on raw text. The tool is generic: any path of Python files or directories works, including outside the repository.

## Publishing the report as a PR comment

```bash
~/.venvs/perplexity/bin/python -m harness.perplexity src/ --publish
```

The `--publish` option writes the Markdown report in `perplexity.md`, at the root of the working copy — git ignores it, it never enters a commit — then looks for the open PR of the current branch on the upstream repository.
If the PR exists, the report is published there as a comment; an already published report is updated, spotted by its tag `<!-- perplexity-du-code -->`, instead of piling up comments.
Without an open PR, nothing is sent: the command only says where the local report is.

The comment is limited to 65000 characters by GitHub: a longer report is truncated, with a note pointing to the complete local file.
`--republish` republishes the last report without redoing the calculations, the model is neither loaded nor downloaded:

```bash
python3 -m harness.perplexity --republish
```

## Crossing with cyclomatic complexity

```bash
python3 -m harness.perplexity --addComplexity
```

The `--addComplexity` option reads `perplexity.md` back — without redoing the calculations, the model is not loaded — and writes `perplexity+complexity.md` at the root of the working copy, ignored by git: each line puts perplexity in front of the cyclomatic complexity measured by radon, the reference measurement of the [harness](metriques.md).
The central column reads according to the line: the cyclomatic complexity of a function, the WMC of a class (the sum of the cyclomatic complexities of its methods), the cyclomatic total of a module.
A surprising **and** complex function is read first; a surprising and simple function is only a style deviation.
The option requires `radon` and `cognitive-complexity`, already declared in the development dependencies of the project.

## What the report gives

The report splits each file with `ast`: the whole module (`<module>`), then each class, function and method, qualified by its parents (`Engine.play`).

The report gives two tables: **Files**, the score of the whole module, which is the honest figure of a file, then **Functions**, the detail per class, function and method to spot the zone to read again.

| Column | What it says |
| --- | --- |
| perplexity | The score, already a per-token ratio: the exponential of the mean loss per token, decreasing sort |
| tokens | The size on which the mean bears, to weight it mentally |
| fichier, segment, ligne | Where to read |

Segments of less than 24 tokens are not scored: on a handful of tokens, two or three surprising tokens — a `...` at the end of a line, a rare identifier — make the whole mean, and the score is only style noise.

## Assumed limits

- Files longer than the model's window are split into independent windows: a window does not receive the context of the previous one, which overestimates the perplexity of long files. The gap is the same for all, at constant model.
- Each function is scored in isolation, without the context of its file: a method that uses the conventions of the module surprises more than it would in context.
- The tokenizer splits long identifiers differently, frequent in business code: a project with a rich vocabulary has a higher base perplexity than boilerplate.
- A metric is a thermometer: writing code to lower the figure produces strange code.
