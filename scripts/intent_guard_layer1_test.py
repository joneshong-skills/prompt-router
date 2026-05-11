#!/Users/joneshong/.local/bin/python3
"""Layer 1: intent_guard unit test edge-case補強

Covers gaps in the 10-case self-test:
- keyword appears inside a quoted span (should be treated as code block)
- multiple keywords in the same text
-繁中特有字 (麼 vs 么 bug regression)
- keyword at very start / very end of text
- empty text / empty keyword edge cases
- diagnostic pattern appearing without the keyword present
"""

import os
import sys

sys.path.insert(0, os.path.dirname(__file__))
from intent_guard import (
    is_diagnostic_context,
    is_informational_context,
    should_skip_keyword_trigger,
)

PASS = 0
FAIL = 0


def check(label: str, got: bool, expected: bool) -> None:
    global PASS, FAIL
    if got == expected:
        PASS += 1
        print(f"  [PASS] {label}")
    else:
        FAIL += 1
        print(f"  [FAIL] {label}  expected={expected}  got={got}")


# --- Quoted / code-block suppression ---
check(
    "Keyword in fenced code block → should NOT skip",
    should_skip_keyword_trigger("```\nwhat is ralph?\n```", "ralph"),
    False,  # code block stripped → no match
)

check(
    "Keyword in inline code → depends on strip impl, at minimum no crash",
    isinstance(should_skip_keyword_trigger("`what is ralph?`", "ralph"), bool),
    True,
)

# --- Multiple keywords in same text ---
# Text asks about 'ralph' but invokes 'ultrawork' → only ralph should skip
check(
    "Multi-keyword: informational for ralph, actionable for ultrawork",
    is_informational_context("what is ralph? ultrawork start deep research", "ralph"),
    True,
)
check(
    "Multi-keyword: ultrawork not informational in that same text",
    is_informational_context("what is ralph? ultrawork start deep research", "ultrawork"),
    False,
)

# --- 繁中 麼 regression (OMC ZH missing 麼 bug) ---
check(
    "ZH-TW 麼 pattern — '什麼是 ralph'",
    is_informational_context("什麼是 ralph？", "ralph"),
    True,
)
check(
    "ZH-CN 么 pattern — '什么是 ralph'",
    is_informational_context("什么是 ralph？", "ralph"),
    True,
)

# --- Keyword at very start of text ---
check(
    "Keyword at start with informational suffix",
    is_informational_context("ralph 怎麼用啊，能解釋嗎", "ralph"),
    True,
)

# --- Keyword at very end of text ---
check(
    "Informational question ending with keyword",
    is_informational_context("我不太懂什麼是 ralph", "ralph"),
    True,
)

# --- Empty text ---
check(
    "Empty text → should_skip returns False",
    should_skip_keyword_trigger("", "ralph"),
    False,
)

# --- Keyword not present → both functions must return False ---
check(
    "Keyword absent: is_informational_context returns False",
    is_informational_context("what is ultrawork?", "ralph"),
    False,
)
check(
    "Keyword absent: is_diagnostic_context returns False",
    is_diagnostic_context("ralph keeps looping", "ultrawork"),
    False,
)

# --- Diagnostic: 'stuck' pattern ---
check(
    "Diagnostic 'stuck' — 'I am stuck with ralph'",
    is_diagnostic_context("I am stuck with ralph", "ralph"),
    True,
)

# --- Diagnostic: complaint without actionable suffix ---
check(
    "Diagnostic 'not working' — 'ralph is not working'",
    is_diagnostic_context("ralph is not working", "ralph"),
    True,
)

# --- "I know what X is" + actionable invocation ---
# Despite containing 'what ralph is', the user explicitly states "I know" and
# "I want ralph to start research" — actionable intent dominates. should_skip
# must be False so the keyword trigger fires.
# (OMC's informational pattern matches 'what is X' not 'what X is' — the
# latter is consumed by 'I know' negation in real usage.)
check(
    "I-know-what-X-is + actionable → should_skip False",
    should_skip_keyword_trigger(
        "I know what ralph is, but I also want ralph to start research", "ralph"
    ),
    False,
)

# Summary
print(f"\nLayer 1 unit: {PASS}/{PASS + FAIL} passed")
if FAIL:
    sys.exit(1)
