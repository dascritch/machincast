"""Les tests du commentaire de qualité (https://github.com/dascritch/machincast/issues/738)."""

import pytest
from harness import quality


def test_ruff_check_errors_are_counted() -> None:
	assert quality._problems("ruff-check", "Found 3 errors.", 1) == 3


def test_a_clean_ruff_check_has_no_problem() -> None:
	assert quality._problems("ruff-check", "All checks passed!", 0) == 0


def test_ruff_format_counts_the_files_to_reformat() -> None:
	output = "2 files would be reformatted, 10 files already formatted"
	assert quality._problems("ruff-format", output, 1) == 2


def test_mypy_counts_its_errors() -> None:
	assert quality._problems("mypy", "Found 2 errors in 2 files (checked 206 source files)", 1) == 2


def test_a_clean_mypy_run_has_no_problem() -> None:
	assert quality._problems("mypy", "Success: no issues found in 206 source files", 0) == 0


@pytest.mark.parametrize("added", [0, 3])
def test_architecture_counts_the_gaps_above_its_baseline(added: int) -> None:
	output = f"règle 1, seuls les adaptateurs : 40 écarts\nÉcarts de plus que la référence : {added}"
	assert quality._problems("architecture", output, min(added, 1)) == added


def test_an_unexpected_failure_counts_as_one_problem() -> None:
	assert quality._problems("mypy", "mypy: command not found", 127) == 1


def test_problems_make_the_quality_check_fail() -> None:
	clean = quality.Report("Ruff", ("ruff",), "All checks passed!", 0, 0)
	broken = quality.Report("Mypy", ("mypy",), "Found 2 errors", 2, 1)
	assert quality.has_problems([clean]) is False
	assert quality.has_problems([clean, broken]) is True


def test_the_quality_comment_lists_each_tool() -> None:
	reports = [
		quality.Report("Ruff", ("ruff", "check", "src"), "All checks passed!", 0, 0),
		quality.Report("Mypy", ("mypy", "src/"), "Found 2 errors in 1 file", 2, 1),
	]
	comment = quality.render(reports)
	assert comment.startswith("<!-- machincast-qualite -->")
	assert "| Ruff | 0 |" in comment
	assert "| Mypy | 2 |" in comment


def test_a_long_output_is_truncated() -> None:
	lines = []
	for index in range(quality.MAX_LINES + 5):
		lines.append(str(index))
	text = quality._truncated("\n".join(lines))
	assert "lignes de plus" in text
