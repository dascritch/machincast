"""Les tests de la mesure de perplexité (https://github.com/dascritch/machincast/issues/1274).

Ils se lancent à part des scénarios de MachinCast, qui demandent PostgreSQL, Qt et GStreamer :

	python -m pytest --noconftest harness/tests

Le modèle de langage n'est jamais téléchargé par la suite : les tests injectent une doublure du scoreur.
"""

import json
import math

from harness.perplexity import (
	FileReport,
	Segment,
	perplexity,
	render_csv,
	render_json,
	render_markdown,
	score_source,
	segments,
	windows,
)


def test_perplexity_is_the_exponential_of_the_mean_loss() -> None:
	# Chacun des quatre tokens a une probabilité de 1/4 : la perte moyenne est ln(4), la perplexité 4.
	assert math.isclose(perplexity(math.log(0.25) * 4, 4), 4.0)


def test_perplexity_of_certain_tokens_is_one() -> None:
	assert math.isclose(perplexity(0.0, 10), 1.0)


def test_windows_cover_a_long_text_once() -> None:
	assert list(windows(1000, 400, 400)) == [(0, 400), (400, 800), (800, 1000)]


def test_windows_overlap_to_give_context() -> None:
	assert list(windows(1000, 400, 300)) == [(0, 400), (300, 700), (600, 1000)]


def test_windows_of_a_short_text_is_a_single_window() -> None:
	assert list(windows(100, 400, 400)) == [(0, 100)]


def test_segments_split_a_module_into_functions() -> None:
	code = "def first():\n\treturn 1\n\n\ndef second():\n\treturn 2\n"
	found = segments(code)
	names = [segment.name for segment in found]
	assert "<module>" in names
	assert "first" in names
	assert "second" in names


def test_segments_qualify_methods_by_their_class() -> None:
	code = "class Engine:\n\tdef play(self):\n\t\tpass\n"
	found = segments(code)
	names = [segment.name for segment in found]
	assert "Engine.play" in names


def test_a_function_segment_holds_its_source_lines() -> None:
	code = "def first():\n\treturn 1\n\n\ndef second():\n\treturn 2\n"
	found = segments(code)
	first = [segment for segment in found if segment.name == "first"][0]
	assert "return 1" in first.text
	assert "return 2" not in first.text


def test_score_source_uses_the_scorer_on_each_segment() -> None:
	def scorer(text: str) -> tuple[int, float]:
		return (30, -30.0)

	report = score_source("src/x.py", "def f():\n\tpass\n", scorer)
	scored = [segment for segment in report.segments if segment.perplexity is not None]
	assert len(scored) > 0
	for segment in scored:
		assert segment.perplexity is not None
		assert math.isclose(segment.perplexity, math.e)


def test_a_too_short_segment_is_not_scored() -> None:
	def scorer(text: str) -> tuple[int, float]:
		return (1, 0.0)

	report = score_source("src/x.py", "def f():\n\tpass\n", scorer)
	scored = [segment for segment in report.segments if segment.perplexity is not None and segment.name != "<module>"]
	assert scored == []


def test_render_json_writes_the_segments() -> None:
	report = FileReport(
		path="src/x.py", segments=[Segment(name="f", line=1, lines=3, text="", tokens=10, perplexity=4.0)]
	)
	data = json.loads(render_json([report]))
	assert data[0]["path"] == "src/x.py"
	assert data[0]["segments"][0]["perplexity"] == 4.0


def test_render_markdown_sorts_by_decreasing_perplexity() -> None:
	report = FileReport(
		path="src/x.py",
		segments=[
			Segment(name="low", line=1, lines=3, text="", tokens=10, perplexity=2.0),
			Segment(name="high", line=5, lines=3, text="", tokens=10, perplexity=40.0),
		],
	)
	text = render_markdown([report])
	assert text.index("high") < text.index("low")


def test_render_csv_has_one_line_per_segment() -> None:
	report = FileReport(
		path="src/x.py", segments=[Segment(name="f", line=1, lines=3, text="", tokens=10, perplexity=4.0)]
	)
	lines = render_csv([report]).strip().splitlines()
	assert len(lines) == 2
	assert "src/x.py" in lines[1]


def test_find_pr_returns_the_number_of_the_open_pr() -> None:
	from harness.perplexity import find_pr

	def run(args: list[str]) -> str:
		return '[{"number": 1275}]'

	assert find_pr(run, "dascritch/machincast", "dev/1274-perplexity") == 1275


def test_find_pr_is_none_without_an_open_pr() -> None:
	from harness.perplexity import find_pr

	def run(args: list[str]) -> str:
		return "[]"

	assert find_pr(run, "dascritch/machincast", "dev/sans-pr") is None


def test_publish_without_a_pr_posts_nothing() -> None:
	from harness.perplexity import PublishResult, publish

	calls: list[list[str]] = []

	def run(args: list[str]) -> str:
		calls.append(args)
		return "[]"

	result = publish(run, "dascritch/machincast", "dev/sans-pr", "# rapport")
	assert result == PublishResult.NO_PR
	for args in calls:
		assert "comments" not in " ".join(args)


def test_publish_posts_a_comment_on_the_pr() -> None:
	from harness.perplexity import PublishResult, publish

	posts: list[list[str]] = []

	def run(args: list[str]) -> str:
		if args[0] == "pr":
			return '[{"number": 1275}]'
		if "--method" in args and "POST" in args:
			posts.append(args)
			return "{}"
		return "[]"

	result = publish(run, "dascritch/machincast", "dev/1274-perplexity", "# rapport\n<!-- perplexity-du-code -->")
	assert result == PublishResult.POSTED
	assert len(posts) == 1


def test_publish_updates_an_existing_comment() -> None:
	from harness.perplexity import PublishResult, publish

	patches: list[list[str]] = []

	def run(args: list[str]) -> str:
		if args[0] == "pr":
			return '[{"number": 1275}]'
		if "--method" in args and "PATCH" in args:
			patches.append(args)
			return "{}"
		return '[{"id": 42, "body": "ancien\\n<!-- perplexity-du-code -->"}]'

	result = publish(run, "dascritch/machincast", "dev/1274-perplexity", "# rapport\n<!-- perplexity-du-code -->")
	assert result == PublishResult.UPDATED
	assert len(patches) == 1


def test_fit_comment_keeps_a_small_report_unchanged() -> None:
	from harness.perplexity import fit_comment

	report = "<!-- perplexity-du-code -->\n# Titre\n\n| 4.0 | 10 | a | b | 1 |\n"
	assert fit_comment(report) == report


def test_fit_comment_truncates_a_long_report_and_says_where_the_full_file_is() -> None:
	from harness.perplexity import fit_comment

	header = "<!-- perplexity-du-code -->\n# Titre\n\n| p | t | f | s | l |\n| --- | --- | --- | --- | --- |\n"
	rows = "".join(f"| {i}.0 | 10 | `f{i}` | `s` | 1 |\n" for i in range(2000))
	report = header + rows
	fitted = fit_comment(report)
	assert len(fitted) < len(report)
	assert len(fitted) <= 65000
	assert "perplexity.md" in fitted
	assert "| 0.0 |" in fitted
	assert "| 1999.0 |" not in fitted


def test_a_segment_below_twenty_four_tokens_is_not_scored() -> None:
	def scorer(text: str) -> tuple[int, float]:
		return (10, -10.0)

	from harness.perplexity import score_source

	report = score_source("src/x.py", "def f():\n\treturn 1\n", scorer)
	scored = [segment for segment in report.segments if segment.perplexity is not None and segment.name != "<module>"]
	assert scored == []


def test_render_markdown_leads_with_the_files_table() -> None:
	module = Segment(name="<module>", line=1, lines=10, text="", tokens=100, perplexity=8.0)
	function = Segment(name="f", line=2, lines=3, text="", tokens=30, perplexity=40.0)
	report = FileReport(path="src/x.py", segments=[module, function])
	text = render_markdown([report])
	assert "## Fichiers" in text
	assert "## Fonctions" in text
	assert text.index("## Fichiers") < text.index("## Fonctions")


def test_the_files_table_sorts_modules_by_decreasing_perplexity() -> None:
	low = FileReport(
		path="src/low.py", segments=[Segment(name="<module>", line=1, lines=10, text="", tokens=100, perplexity=8.0)]
	)
	high = FileReport(
		path="src/high.py", segments=[Segment(name="<module>", line=1, lines=10, text="", tokens=100, perplexity=30.0)]
	)
	text = render_markdown([low, high])
	assert text.index("high.py") < text.index("low.py")


def test_parse_rows_reads_the_functions_table() -> None:
	from harness.perplexity import parse_rows

	markdown = "# T\n\n| perplexité | tokens | fichier | segment | ligne |\n| --- | --- | --- | --- | --- |\n| 42.7 | 37 | `src/x.py` | `C.f` | 50 |\n| 12.5 | 443 | `src/x.py` | `<module>` | 1 |\n"
	rows = parse_rows(markdown)
	assert len(rows) == 2
	assert rows[0].path == "src/x.py"
	assert rows[0].segment == "C.f"
	assert rows[0].line == 50
	assert rows[0].tokens == 37
	assert rows[0].perplexity == 42.7


def test_parse_rows_reads_the_files_table_of_the_new_format() -> None:
	from harness.perplexity import parse_rows

	markdown = "## Fichiers\n\n| perplexité | tokens | fichier |\n| --- | --- | --- |\n| 12.5 | 443 | `src/x.py` |\n"
	rows = parse_rows(markdown)
	assert len(rows) == 1
	assert rows[0].segment == "<module>"


def test_complexity_of_a_source_gives_cyclomatic_by_function() -> None:
	from harness.perplexity import complexities_of

	code = "def simple():\n\treturn 1\n\n\ndef branched(x):\n\tif x:\n\t\treturn 1\n\treturn 2\n"
	complexities = complexities_of("x.py", code)
	assert complexities.functions["simple"] == 1
	assert complexities.functions["branched"] == 2


def test_complexity_of_a_class_sums_the_cyclomatic_of_its_methods() -> None:
	from harness.perplexity import complexities_of

	code = "class C:\n\tdef a(self, x):\n\t\tif x:\n\t\t\treturn 1\n\t\treturn 2\n\n\tdef b(self, x):\n\t\tif x:\n\t\t\treturn 1\n\t\treturn 2\n"
	complexities = complexities_of("x.py", code)
	assert complexities.wmc["C"] == 4


def test_complexity_total_of_the_module_sums_everything() -> None:
	from harness.perplexity import complexities_of

	code = "def branched(x):\n\tif x:\n\t\treturn 1\n\treturn 2\n\n\ndef simple():\n\treturn 1\n"
	complexities = complexities_of("x.py", code)
	assert complexities.total == 3


def test_render_crossed_adds_the_complexity_column() -> None:
	from harness.perplexity import ReportRow, complexities_of, render_crossed

	row = ReportRow(path="x.py", segment="branched", line=1, tokens=30, perplexity=12.5)
	code = "def branched(x):\n\tif x:\n\t\treturn 1\n\treturn 2\n"
	rendered = render_crossed([row], {"x.py": complexities_of("x.py", code)})
	assert "CC" in rendered
	assert "| 12.5 | 30 | 2 |" in rendered


def test_render_crossed_marks_the_wmc_of_a_class() -> None:
	from harness.perplexity import ReportRow, complexities_of, render_crossed

	row = ReportRow(path="x.py", segment="C", line=1, tokens=30, perplexity=12.5)
	code = "class C:\n\tdef a(self, x):\n\t\tif x:\n\t\t\treturn 1\n\t\treturn 2\n"
	rendered = render_crossed([row], {"x.py": complexities_of("x.py", code)})
	assert "WMC" in rendered
	assert "1" in rendered
