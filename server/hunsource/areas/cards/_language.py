"""The language in which users describe the cards of the stream list.

It follows the custom formatter of AIOStreams (https://github.com/Viren070/AIOStreams), so that the templates
made for that can be used here. Written from its public description, without its code.

    {stream.resolution}                      a field
    {stream.size::sbytes}                    changed by a modifier
    {stream.seeders::>5["many"||"few"]}      one of two texts; a third one is for a missing value
    {a.b::exists::and::c.d::istrue["x"||""]} several conditions, from left to right
    {? | {stream.encode}?}                   only shown if every field in it has a value
    {tools.removeLine} {tools.newLine}
"""

import re
from collections.abc import Iterable, Iterator, Mapping
from dataclasses import dataclass
from functools import lru_cache

from hunsource.areas.cards._modifiers import COMPARISONS, MODIFIERS, Value, has_value, modify, shown
from hunsource.core.errors import InvalidRequest
from hunsource.core.texts import Text

_MAX_DEPTH = 20
_REMOVED = "\0"  # marks a line to be left out
_TOOLS = {"tools.newline": "\n", "tools.removeline": _REMOVED}
_CONNECTIVES = ("and", "or", "xor")

_START = re.compile(r"\{\s*(?=[A-Za-z]+\.[A-Za-z]|['\"])")
_FIELD = re.compile(r"[A-Za-z]+\.[A-Za-z]\w*")
_NAME = re.compile(r"[A-Za-z]\w*")
_SPACE = re.compile(r"\s*")
_COMPARISON = re.compile(r"(>=|<=|[=<>~^$])(.*?)\s*(?=::|\[\s*\"|\})", re.DOTALL)
_NUMBER = re.compile(r"-?\d+(?:\.\d+)?")
_REFERENCE = re.compile(r"\{\s*([A-Za-z]+\.[A-Za-z]\w*)\s*\}")
_SEPARATORS = ("|", "·", "•")


@dataclass(frozen=True, slots=True)
class Reference:
    """The value of another field as the argument of a modifier."""

    field: str


@dataclass(frozen=True, slots=True)
class Step:
    name: str
    arguments: tuple[str | Reference, ...] = ()


@dataclass(frozen=True, slots=True)
class Term:
    """A field, or a text in quotes, and what to do with it."""

    start: Reference | str
    steps: tuple[Step, ...]


@dataclass(frozen=True, slots=True)
class Expression:
    terms: tuple[Term, ...]
    connectives: tuple[str, ...]  # between the terms
    branches: "tuple[Nodes, ...]"  # true, false, missing; empty if the value itself is shown


@dataclass(frozen=True, slots=True)
class Group:
    nodes: "Nodes"


type Nodes = tuple[str | Expression | Group, ...]
type Values = Mapping[str, Value]  # by the name of the field, in lower case


@lru_cache(maxsize=256)
def parse(text: str) -> Nodes:
    """Raises `InvalidRequest` if it cannot be understood."""
    return _Parser(text).read()


def render(nodes: Nodes, values: Values) -> str:
    lines = _text(nodes, values).split("\n")
    cleaned = (_without_edges(line) for line in lines if _REMOVED not in line)
    return "\n".join(line for line in cleaned if line.strip())


def _without_edges(line: str) -> str:
    """A separator has nothing to separate at the edge of a line, when the part next to it is missing."""
    line = line.rstrip()
    while line.endswith(_SEPARATORS) and line[-2:-1].isspace():
        line = line[:-1].rstrip()
    while (start := line.lstrip()).startswith(_SEPARATORS) and start[1:2].isspace():
        line = start[1:].lstrip()
    return line


def unknown_names(nodes: Nodes, fields: Iterable[str]) -> tuple[list[str], list[str]]:
    """The fields and the modifiers that do not exist here. They are shown as if the value was missing."""
    known = {*(field.lower() for field in fields), *_TOOLS}
    missing_fields: dict[str, None] = {}
    missing_modifiers: dict[str, None] = {}
    for term in _terms(nodes):
        references = [term.start, *(argument for step in term.steps for argument in step.arguments)]
        for reference in references:
            if isinstance(reference, Reference) and reference.field.lower() not in known:
                missing_fields[reference.field] = None
        for step in term.steps:
            if step.name not in MODIFIERS and step.name not in COMPARISONS:
                missing_modifiers[step.name] = None
    return list(missing_fields), list(missing_modifiers)


def _terms(nodes: Nodes) -> Iterator[Term]:
    for node in nodes:
        if isinstance(node, Group):
            yield from _terms(node.nodes)
        elif isinstance(node, Expression):
            yield from node.terms
            for branch in node.branches:
                yield from _terms(branch)


# --- showing ---


def _text(nodes: Nodes, values: Values) -> str:
    return "".join(
        node
        if isinstance(node, str)
        else _group_text(node, values)
        if isinstance(node, Group)
        else _expression_text(node, values)
        for node in nodes
    )


def _group_text(group: Group, values: Values) -> str:
    for node in group.nodes:
        # A condition shows its own text for a missing value, and a group in this one can stand on its own.
        if isinstance(node, Expression) and not node.branches and not _is_present(node.terms[0], values):
            return ""
    return _text(group.nodes, values)


def _is_present(term: Term, values: Values) -> bool:
    if any(step.name == "default" for step in term.steps):
        return True
    start = term.start
    return (
        not isinstance(start, Reference) or start.field.lower() in _TOOLS or has_value(_start(term, values))
    )


def _expression_text(expression: Expression, values: Values) -> str:
    value = _value(expression, values)
    if not expression.branches:
        return shown(value)
    if not has_value(value):
        return _text(expression.branches[2], values) if len(expression.branches) > 2 else ""
    chosen = 1 if value is False else 0
    return _text(expression.branches[chosen], values) if chosen < len(expression.branches) else ""


def _value(expression: Expression, values: Values) -> Value:
    first, *others = expression.terms
    result = _term_value(first, values)
    for connective, term in zip(expression.connectives, others, strict=True):
        left, right = _is_true(result), _is_true(_term_value(term, values))
        result = {"and": left and right, "or": left or right, "xor": left != right}[connective]
    return result


def _is_true(value: Value) -> bool:
    return value if isinstance(value, bool) else has_value(value)


def _start(term: Term, values: Values) -> Value:
    if not isinstance(term.start, Reference):
        return term.start
    name = term.start.field.lower()
    return _TOOLS.get(name) or values.get(name)


def _term_value(term: Term, values: Values) -> Value:
    value = _start(term, values)
    for step in term.steps:
        arguments = [
            _listed(values.get(argument.field.lower())) if isinstance(argument, Reference) else [argument]
            for argument in step.arguments
        ]
        value = modify(value, step.name, [text for texts in arguments for text in texts])
    return value


def _listed(value: Value) -> list[str]:
    if isinstance(value, list):
        return value
    return [shown(value)] if has_value(value) else []


# --- reading ---


class _Parser:
    """Whatever starts like an expression has to be one, so nothing is ever read twice."""

    def __init__(self, text: str) -> None:
        self._text = text
        self._at = 0
        self._depth = 0

    def read(self) -> Nodes:
        return self._nodes("")

    def _nodes(self, end: str) -> Nodes:
        """Up to `end`, which is also consumed. An empty `end` means the end of the text."""
        started = self._at
        self._depth += 1
        if self._depth > _MAX_DEPTH:
            raise self._error(Text("túl sok egymásba ágyazott rész"))
        nodes: list[str | Expression | Group] = []
        literal: list[str] = []

        def finish_literal() -> None:
            if literal:
                nodes.append("".join(literal))
                literal.clear()

        while self._at < len(self._text):
            if end and self._text.startswith(end, self._at):
                self._at += len(end)
                break
            if self._text.startswith("{?", self._at):
                finish_literal()
                self._at += 2
                nodes.append(Group(self._nodes("?}")))
            elif found := _START.match(self._text, self._at):
                finish_literal()
                self._at = found.end()
                nodes.append(self._expression())
            else:
                # Inside a text in quotes a quote has to be marked.
                self._at += end == '"' and self._text.startswith('\\"', self._at)
                literal.append(self._text[self._at])
                self._at += 1
        else:
            if end:
                self._at = started
                raise self._error(Text("hiányzik a vége: {end}", end=end))
        finish_literal()
        self._depth -= 1
        return tuple(nodes)

    def _expression(self) -> Expression:
        terms: list[Term] = []
        connectives: list[str] = []
        while True:
            term, connective = self._term()
            terms.append(term)
            if connective is None:
                break
            connectives.append(connective)
        branches: list[Nodes] = []
        if self._skip("["):
            while True:
                self._expect('"')
                branches.append(self._nodes('"'))
                if not self._skip("||"):
                    break
            self._expect("]")
        self._expect("}")
        return Expression(tuple(terms), tuple(connectives), tuple(branches))

    def _term(self) -> tuple[Term, str | None]:
        """The term, and what connects it to the next one, if there is one."""
        if found := self._match(_FIELD):
            start: Reference | str = Reference(found[0])
        elif self._peek() in ("'", '"'):
            start = self._quoted("::}[")
        else:
            raise self._error(Text("itt egy adat nevének kell állnia"))
        steps: list[Step] = []
        while self._skip("::"):
            if found := self._match(_COMPARISON):
                steps.append(Step(found[1], (found[2].strip(),)))
                continue
            found = self._match(_NAME)
            if not found:
                raise self._error(Text("itt egy módosító nevének kell állnia"))
            name = found[0].lower()
            if name in _CONNECTIVES:
                self._expect("::")
                return Term(start, tuple(steps)), name
            steps.append(Step(name, self._arguments()))
        return Term(start, tuple(steps)), None

    def _arguments(self) -> tuple[str | Reference, ...]:
        arguments: list[str | Reference] = []
        if not self._skip("("):
            return ()
        while not self._skip(")"):
            if found := self._match(_REFERENCE):
                arguments.append(Reference(found[1]))
            elif found := self._match(_NUMBER):
                arguments.append(found[0])
            elif self._peek() in ("'", '"'):
                text = self._quoted(",)")
                found = _REFERENCE.fullmatch(text)
                arguments.append(Reference(found[1]) if found else text)
            else:
                raise self._error(Text("hibás érték a zárójelben"))
            if self._peek() != ")":
                self._expect(",")
        return tuple(arguments)

    def _quoted(self, followed_by: str) -> str:
        """A quote in the text itself is not a problem, because its end has to be followed by something."""
        started, quote = self._at, self._text[self._at]
        depth = 0
        for at in range(started + 1, len(self._text)):
            char = self._text[at]
            # A template in double quotes may contain expressions with quotes of their own.
            depth += (char == "{") - (char == "}") if quote == '"' else 0
            if char == quote and depth <= 0:
                rest = _SPACE.match(self._text, at + 1)
                if rest and self._text[rest.end() : rest.end() + 1] in tuple(followed_by):
                    self._at = at + 1
                    return self._text[started + 1 : at]
        raise self._error(Text("hiányzik a vége: {end}", end=quote))

    def _match(self, pattern: re.Pattern[str]) -> re.Match[str] | None:
        self._skip_space()
        if found := pattern.match(self._text, self._at):
            self._at = found.end()
        return found

    def _skip_space(self) -> None:
        if found := _SPACE.match(self._text, self._at):
            self._at = found.end()

    def _peek(self) -> str:
        self._skip_space()
        return self._text[self._at : self._at + 1]

    def _skip(self, text: str) -> bool:
        self._skip_space()
        is_there = self._text.startswith(text, self._at)
        self._at += len(text) * is_there
        return is_there

    def _expect(self, text: str) -> None:
        if not self._skip(text):
            raise self._error(Text("ide ez kell: {end}", end=text))

    def _error(self, problem: Text) -> InvalidRequest:
        near = self._text[self._at : self._at + 30].strip() or self._text[-30:].strip()
        return InvalidRequest(
            "Hiba a sablonban, itt: „{near}”. A hiba: {problem}.", near=near, problem=problem
        )
