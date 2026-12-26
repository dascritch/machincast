"""Scénarios du plugin « push » (https://github.com/dascritch/machincast/issues/123), et de ses règles
(https://github.com/dascritch/machincast/issues/916). Leurs étapes sont dans push_steps.py."""

from pytest_bdd import scenarios

from conftest import PLUGIN

scenarios(
	str(PLUGIN / "tests" / "features" / "push.feature"),
	str(PLUGIN / "tests" / "features" / "push_rules.feature"),
)
