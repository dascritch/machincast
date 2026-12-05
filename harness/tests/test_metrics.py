"""Les tests du harnais de mesures (https://github.com/dascritch/machincast/issues/738).

Ils se lancent à part des scénarios de MachinCast, qui demandent PostgreSQL, Qt et GStreamer :

	python -m pytest --noconftest harness/tests

Le harnais ne fait partie ni de `src/` ni des scénarios : il lit le code, il ne le sert pas.
"""

import ast

from harness.metrics import cohesion, complexity, coupling, martin, tokens
from harness.metrics.report import measure
from harness.metrics.sources import SourceFile
from harness.metrics_comment import render


def _source(module: str, text: str) -> SourceFile:
	return SourceFile.from_text(module, text)


def _class(code: str) -> ast.ClassDef:
	tree = ast.parse(code)
	classes = [node for node in tree.body if isinstance(node, ast.ClassDef)]
	return classes[0]


def test_effective_code_drops_docstrings_and_comments() -> None:
	code = '''"""Un module."""


def read() -> int:
	"""Lit."""
	# un commentaire
	return 1
'''
	effective = tokens.effective_code(ast.parse(code))
	assert "Un module." not in effective
	assert "Lit." not in effective
	assert "un commentaire" not in effective
	assert "return 1" in effective


def test_tcc_is_one_when_methods_share_an_attribute() -> None:
	cls = _class(
		"class Counter:\n"
		"\tdef __init__(self):\n"
		"\t\tself.total = 0\n\n"
		"\tdef add(self):\n"
		"\t\tself.total += 1\n\n"
		"\tdef read(self):\n"
		"\t\treturn self.total\n"
	)
	assert cohesion.tcc(cls) == 1.0


def test_tcc_is_zero_when_methods_touch_distinct_attributes() -> None:
	cls = _class("class Split:\n\tdef read(self):\n\t\treturn self.left\n\n\tdef write(self):\n\t\tself.right = 1\n")
	assert cohesion.tcc(cls) == 0.0


def test_tcc_is_undefined_below_two_methods() -> None:
	cls = _class("class One:\n\tdef read(self):\n\t\treturn self.value\n")
	assert cohesion.tcc(cls) is None


def test_lcom_is_one_when_each_attribute_has_one_method() -> None:
	cls = _class("class Split:\n\tdef read(self):\n\t\treturn self.left\n\n\tdef write(self):\n\t\tself.right = 1\n")
	assert cohesion.lcom(cls) == 1.0


def test_fan_out_counts_imported_types() -> None:
	sources = [
		_source("machincast.shared.engine", "class Engine:\n\tpass\n"),
		_source(
			"machincast.player.broadcast",
			"from machincast.shared.engine import Engine\n\n\nclass Broadcast:\n\tengine: Engine\n",
		),
	]
	couplings = coupling.measure(sources)
	assert couplings["machincast.player.broadcast.Broadcast"].fan_out == 1
	assert couplings["machincast.player.broadcast.Broadcast"].dependencies == frozenset(
		{"machincast.shared.engine.Engine"}
	)


def test_cbo_adds_the_classes_that_use_the_class() -> None:
	sources = [
		_source("machincast.shared.engine", "class Engine:\n\tpass\n"),
		_source(
			"machincast.player.broadcast",
			"from machincast.shared.engine import Engine\n\n\nclass Broadcast:\n\tengine: Engine\n\n\nclass Relay:\n\tengine: Engine\n",
		),
	]
	couplings = coupling.measure(sources)
	assert couplings["machincast.shared.engine.Engine"].cbo == 2


def test_stdlib_types_do_not_count_as_coupling() -> None:
	source = _source("machincast.player.broadcast", "from pathlib import Path\n\n\nclass Broadcast:\n\tpath: Path\n")
	couplings = coupling.measure([source])
	assert couplings["machincast.player.broadcast.Broadcast"].fan_out == 0


def test_root_modules_have_no_layer() -> None:
	sources = [_source("machincast.access", ""), _source("machincast.player.engine", "")]
	layers = martin.layer_names(sources)
	assert martin.layer_of("machincast.access", layers) is None
	assert martin.layer_of("machincast.player.engine", layers) == "player"


def test_a_dependency_towards_a_more_unstable_layer_is_a_violation() -> None:
	sources = [
		_source("machincast.shared.tools", "from machincast.player.engine import Engine\n"),
		_source(
			"machincast.player.engine",
			"from machincast.webserver.app import App\n\n\nclass Engine:\n\tapp: App\n",
		),
		_source("machincast.webserver.app", "class App:\n\tpass\n"),
		_source("machincast.indexer.audit", "from machincast.shared.tools import Tool\n"),
		_source("machincast.indexer.scan", "from machincast.shared.tools import Tool\n"),
	]
	layers = martin.measure(sources)
	violations = martin.stability_violations(layers)
	assert ("shared", "player") in violations


def test_an_empty_function_has_no_path() -> None:
	source = _source("machincast.player.engine", "class Engine:\n\tdef start(self) -> None:\n\t\t...\n")
	measured = complexity.measure(source)
	assert measured[0].cyclomatic == 0


def test_the_comment_compares_the_base_and_the_pull_request() -> None:
	base = measure([_source("machincast.player.engine", "class Engine:\n\tdef start(self) -> None:\n\t\tpass\n")])
	head = measure(
		[
			_source(
				"machincast.player.engine",
				"class Engine:\n\tdef start(self) -> None:\n\t\tif self.ready:\n\t\t\tpass\n",
			)
		]
	)
	comment = render(head, base, "preprod")
	assert comment.startswith("<!-- machincast-metrics -->")
	assert "| preprod |" in comment
	assert "| Attendu |" in comment
	assert "Comprendre chaque mesure" in comment
	assert "⚠️" in comment


def test_a_value_above_its_expected_range_is_shown_in_bold() -> None:
	body = "\tdef start(self) -> None:\n"
	for index in range(11):
		body += f"\t\tif self.flag{index}:\n\t\t\tpass\n"
	source = _source("machincast.player.engine", f"class Engine:\n{body}")
	comment = render(measure([source]), None, "")
	assert "**12**" in comment
