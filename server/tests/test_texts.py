"""Every text of the server can be shown in English too."""

import ast
import re
from collections.abc import Iterator
from pathlib import Path

import pytest

import hunsource
from hunsource.core.english import ENGLISH
from hunsource.core.errors import AppError, NotFound
from hunsource.core.texts import Text

_PACKAGE = Path(hunsource.__file__).parent


def _names(template: str) -> set[str]:
    return set(re.findall(r"{(\w+)}", template))


def _error_names(kind: type[AppError] = AppError) -> set[str]:
    # Those with parameters of their own pass their text on to `super().__init__`.
    names = {kind.__name__} if kind.__init__ is AppError.__init__ else set[str]()
    return names.union(*(_error_names(child) for child in kind.__subclasses__()))


def _creates_text(call: ast.Call) -> bool:
    match call.func:
        case ast.Name(id=name):
            return name == "Text" or name in _error_names()
        case ast.Attribute(value=ast.Call(func=ast.Name(id="super")), attr="__init__"):
            return bool(call.args) and isinstance(call.args[0], ast.Constant)
    return False


def _calls() -> Iterator[tuple[str, ast.Call]]:
    for file in _PACKAGE.rglob("*.py"):
        for node in ast.walk(ast.parse(file.read_text(encoding="utf-8"))):
            if isinstance(node, ast.Call) and _creates_text(node):
                yield f"{file.relative_to(_PACKAGE)}:{node.lineno}", node


def _templates() -> set[str]:
    found: set[str] = set()
    for place, call in _calls():
        text = call.args[0] if call.args else None
        # A computed text would never be found in the dictionary.
        assert not isinstance(text, ast.JoinedStr | ast.BinOp), f"{place}: give the values as parameters"
        if isinstance(text, ast.Constant) and isinstance(text.value, str):
            given = {keyword.arg for keyword in call.keywords}
            assert None in given or given == _names(text.value), f"{place}: wrong values"
            if re.search(r"[^\W\d_]", re.sub(r"{\w+}", "", text.value)):  # not only values and punctuation
                found.add(text.value)
    return found


def test_every_text_is_translated():
    used = _templates()
    assert used - ENGLISH.keys() == set(), "missing from core/english.py"
    assert ENGLISH.keys() - used == set(), "not used any more"


@pytest.mark.parametrize("hungarian", ENGLISH)
def test_translations_have_the_same_values(hungarian: str):
    assert _names(ENGLISH[hungarian]) == _names(hungarian)


def test_a_text_is_hungarian_until_it_is_translated():
    error = NotFound("Nincs beállított fiók: {tracker}", tracker="{ncore}")
    assert str(error) == error.text == "Nincs beállított fiók: {ncore}"
    assert error.text.to("en") == "No account is set up: {ncore}"


def test_a_text_may_contain_another_one():
    text = Text("{origin}{number} (konvertált){forced}", origin=Text("Mellékelt"), number=" 2", forced="")
    assert text == "Mellékelt 2 (konvertált)"
    assert text.to("en") == "Included 2 (converted)"
