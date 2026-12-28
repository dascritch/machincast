"""Scénarios du port machincast_push.api.Web et de son adaptateur HTTP (https://github.com/dascritch/machincast/issues/1152)."""

import json

from machincast_push.api import Outcome, answered, ask, post
from pytest_bdd import given, parsers, scenarios, then, when
from receiver import Received, Receiver

from conftest import PLUGIN

scenarios(str(PLUGIN / "tests" / "features" / "web.feature"))

TOKEN = {"Authorization": "Bearer hackme"}


@given("un service qui répond en JSON")
def service(receiver: Receiver) -> None:
	assert receiver.all() == []


@given(parsers.re(r"le service répond (?P<answer>.+)"))
def service_answers(receiver: Receiver, answer: str) -> None:
	receiver.answer = answer.encode()


@given(parsers.re(r"le service refuse, et répond (?P<answer>.+)"))
def service_refuses(receiver: Receiver, answer: str) -> None:
	receiver.answer = answer.encode()
	receiver.failures = -1


@when("un mode d'envoi l'interroge", target_fixture="outcome")
def asked(receiver: Receiver) -> Outcome:
	return ask(post, receiver.address("compte"), TOKEN)


@when(parsers.re(r"un mode d'envoi lui donne (?P<value>.+)"), target_fixture="outcome")
def given_value(receiver: Receiver, value: str) -> Outcome:
	return ask(post, receiver.address("compte"), TOKEN, json.loads(value))


@then(parsers.re(r"la réponse est (?P<expected>.+)"))
def answer_is(outcome: Outcome, expected: str) -> None:
	assert outcome.success, outcome.reason
	assert answered(outcome) == json.loads(expected)


@then(parsers.parse("l'échec se dit « {reason} »"))
def failure_says(outcome: Outcome, reason: str) -> None:
	assert (outcome.success, outcome.reason) == (False, reason)


def _received(receiver: Receiver, method: str, header: str) -> Received:
	(found,) = receiver.all()
	name, _colon, value = header.partition(": ")
	assert (found.method, found.headers[name]) == (method, value)
	return found


@then(parsers.parse("le service a reçu un {method}, à l'en-tête « {header} », sans corps"))
def received_without_body(receiver: Receiver, method: str, header: str) -> None:
	assert _received(receiver, method, header).body == b""


@then(parsers.parse("le service a reçu un {method}, à l'en-tête « {header} », de corps {expected}"))
def received_body(receiver: Receiver, method: str, header: str, expected: str) -> None:
	assert json.loads(_received(receiver, method, header).body) == json.loads(expected)
