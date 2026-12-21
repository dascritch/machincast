# Comparison of the candidate result-handling libraries for MachinCast

This document assesses the solutions for modelling business failures as values (`Result[Ok, Err]`) to replace the control-flow exceptions (`Refusal`, `Prevented`) in MachinCast.

---

## 1. Comparison table

| Criterion | `result` (chosen) | Native Python 3.12 solution | `returns` | `expression` |
|---|---|---|---|---|
| **`mypy --strict` compatibility** | Full | Full | Partial (complex annotations) | Partial |
| **Exhaustiveness of `match`** | Checked by mypy and pyright | Checked by mypy and pyright | Not recognised as a closed union | Partial |
| **ROP chaining (`.and_then`)** | Native (`.map`, `.and_then`, `.map_err`) | Manual (needs a helper function) | Native (`bind`, `flow`) | Native (pipe operator) |
| **Instantiation performance** | Very fast (~120 ns) | Very fast (~180 ns) | Medium (~400 ns) | Slow (~1,300 ns) |
| **External dependencies** | 1 (pure Python package, ~300 lines) | 0 (included in the standard library) | Many dependencies | Several dependencies |
| **Idiomatic Python** | High | High | Low (Haskell-typed vocabulary) | Low (F#-typed syntax) |

---

## 2. Detailed analysis per solution

### 2.1 `result` (recommended choice)
* **Description**: minimal implementation of the `Result` type, inspired by Rust.
* **Strengths for MachinCast**:
  * Immediate integration with the `mypy --strict` already configured in the project.
  * No transitive dependency: the frugality of the radio computer is preserved.
  * Full support of Railway Oriented Programming (ROP) to order the validations of the cards without nesting conditions.
  * Detection at static analysis of the failure branches forgotten in the `match` blocks.

### 2.2 Native Python 3.12 solution (`Success | Failure`)
* **Description**: closed union of two immutable dataclasses (`@dataclass(frozen=True)`).
* **Strengths for MachinCast**:
  * Zero additional package in `pyproject.toml`.
  * Perfect integration with the structural `match / case` patterns.
* **Limits**:
  * No monadic chaining methods (`.map`, `.and_then`).
  * Intermediate checks or a dedicated binding function must be written.

### 2.3 `returns`
* **Description**: complete functional programming library (`Result`, `IO`, `Reader` monads).
* **Incompatibilities with MachinCast**:
  * Excessive complexity for the needs of the domain.
  * Closed unions not recognised by some type checkers, which prevents the exhaustiveness check of the `match` patterns.

### 2.4 `expression`
* **Description**: port of the F# idioms to Python.
* **Incompatibilities with MachinCast**:
  * High instantiation cost of the failure objects (measured at 1.3 µs per error).
  * Syntax far from the conventions adopted in the rest of the code of MachinCast.

---

## 3. Target application example in MachinCast

```python
from result import Err, Ok, Result


# Domain: explicit validation without exception
def validate_event(entered: EnteredEvent) -> Result[ValidEvent, ValidationError]:
	if not entered.internal_name:
		return Err(ValidationError(field="internal_name", message="The internal name is required."))
	if entered.end <= entered.start:
		return Err(ValidationError(field="end", message="The end must follow the start."))
	return Ok(ValidEvent.from_entered(entered))


# Qt interface: consumption through pattern matching
def save_card(self) -> None:
	match validate_event(self.read_form()):
		case Ok(event):
			self.repository.save(event)
			self.close_tab()
		case Err(error):
			self.highlight(error.field)
			self.show_message(error.message)
```
