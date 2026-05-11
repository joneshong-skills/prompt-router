"""
intent_guard.py — Keyword trigger intent classifier
Ported from OMC magic-keywords.ts + keyword-detector.mjs

Guards against false keyword activations when the user is:
  1. Asking about a keyword (informational intent)
  2. Complaining about a keyword (diagnostic intent)

Usage:
    from intent_guard import should_skip_keyword_trigger

    if should_skip_keyword_trigger(user_text, "ralph"):
        # do NOT activate ralph mode
        pass

Self-test:
    ~/.local/bin/python3 intent_guard.py --self-test
"""

from __future__ import annotations

import re
import sys

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------

_CONTEXT_WINDOW = 80  # chars before/after keyword position to inspect

# ---------------------------------------------------------------------------
# Informational intent patterns (port from OMC magic-keywords.ts line 24-29)
# ---------------------------------------------------------------------------

_INFORMATIONAL_PATTERNS: list[re.Pattern] = [
    # English
    re.compile(
        r"\b(?:what(?:'s|\s+is)|what\s+are|how\s+(?:to|do\s+i)\s+use"
        r"|explain(?:ation)?|tell\s+me\s+about|describe)\b",
        re.IGNORECASE,
    ),
    # Korean
    re.compile(r"(?:뭐야|무엇(?:이야|인가요)?|어떻게|설명|사용법)", re.UNICODE),
    # Japanese
    re.compile(r"(?:とは|って何|使い方|説明)", re.UNICODE),
    # Traditional + Simplified Chinese
    # Note: 麼 (U+9EBC) = Traditional; 么 (U+4E48) = Simplified; both included
    re.compile(r"(?:什么是|什麼是|怎(?:麼|么|樣)用|如何使用|解释|說明|说明)", re.UNICODE),
]

# ---------------------------------------------------------------------------
# Diagnostic intent patterns (port from OMC keyword-detector.mjs line 535-545,
# extended to cover crashing / not working / stuck-with variants which OMC
# missed but appear frequently in real complaint phrasing.)
# ---------------------------------------------------------------------------


def _build_diagnostic_patterns(keyword: str) -> list[re.Pattern]:
    esc = re.escape(keyword.strip())
    if not esc:
        return []
    return [
        # "ralph keeps looping / crashing / dying / hanging / running / failing"
        # "ralph has a bug / issue", "ralph is stuck / broken / not working / dead"
        # "ralph isn't working"
        re.compile(
            rf"\b{esc}\b[^\n]{{0,48}}"
            rf"\b(?:keeps?\s+(?:looping|re-?running|crashing|dying|hanging|running|failing|breaking)"
            rf"|has\s+(?:a\s+)?(?:bug|issue|problem|error)"
            rf"|is\s+(?:stuck|broken|failing|crashing|hanging|dead|not\s+working)"
            rf"|isn'?t\s+working"
            rf"|loop(?:ing)?)\b",
            re.IGNORECASE,
        ),
        # "bug with ralph / issue in ralph / stuck with ralph / broken in ralph"
        re.compile(
            rf"\b(?:bug|issue|problem|error|stuck|broken)\b[^\n]{{0,16}}\b(?:with|in|on)\s+\b{esc}\b",
            re.IGNORECASE,
        ),
        # Korean diagnostic — 자꾸/계속 … 재실행/반복/루프/멈춤
        re.compile(
            rf"{esc}.{{0,14}}(?:자꾸|계속).{{0,14}}(?:재실행|반복|루프|멈추)",
            re.UNICODE,
        ),
        # Chinese diagnostic — 一直/持續 loop/出錯/bug
        re.compile(
            rf"{esc}.{{0,20}}(?:一直|持續|不停).{{0,20}}(?:loop|出錯|出bug|bug|重複|迴圈|循環)",
            re.UNICODE | re.IGNORECASE,
        ),
    ]


# Sentence boundary — splits on terminal punctuation and newlines.
# Used to scope informational/diagnostic detection to the sentence containing
# the keyword, avoiding cross-sentence false positives in multi-keyword text
# such as "what is ralph? ultrawork start research" (ultrawork should NOT
# inherit informational context from a prior sentence).
_SENTENCE_BOUNDARY = re.compile(r"[.!?。！？;；\n]+")


# ---------------------------------------------------------------------------
# Code block stripping (prevent detection inside fenced code)
# ---------------------------------------------------------------------------

_CODE_BLOCK_RE = re.compile(r"```[\s\S]*?```")
_INLINE_CODE_RE = re.compile(r"`[^`]+`")


def _strip_code_blocks(text: str) -> str:
    text = _CODE_BLOCK_RE.sub("", text)
    text = _INLINE_CODE_RE.sub("", text)
    return text


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------


def _sentences_with_keyword(text: str, keyword: str) -> list[str]:
    """Split text into sentences and return only those containing the keyword.

    Sentence-level scoping prevents cross-sentence false positives where an
    informational phrase in one sentence bleeds into a keyword in a different
    sentence (e.g., 'what is ralph? ultrawork start' must not flag ultrawork).
    """
    clean = _strip_code_blocks(text)
    esc = re.escape(keyword)
    kw_re = re.compile(
        rf"(?<![A-Za-z0-9_]){esc}(?![A-Za-z0-9_])",
        re.IGNORECASE,
    )
    return [s for s in _SENTENCE_BOUNDARY.split(clean) if kw_re.search(s)]


def is_informational_context(text: str, keyword: str) -> bool:
    """Return True if *text* appears to be asking about *keyword* rather than
    invoking it (e.g., 'what is ralph', 'ralph 怎麼用').

    Sentence-scoped: only sentences containing the keyword are inspected, so
    'what is X. Y start research' does not mark Y as informational.
    """
    for sentence in _sentences_with_keyword(text, keyword):
        if any(p.search(sentence) for p in _INFORMATIONAL_PATTERNS):
            return True
    return False


def is_diagnostic_context(text: str, keyword: str) -> bool:
    """Return True if *text* is complaining about *keyword* rather than
    invoking it (e.g., 'ralph keeps looping', 'bug with ralph').

    Sentence-scoped to keep diagnostic detection precise.
    """
    patterns = _build_diagnostic_patterns(keyword)
    if not patterns:
        return False
    for sentence in _sentences_with_keyword(text, keyword):
        if any(p.search(sentence) for p in patterns):
            return True
    return False


def should_skip_keyword_trigger(text: str, keyword: str) -> bool:
    """Combined guard: return True if the keyword trigger should be suppressed.

    True when the user is ASKING ABOUT or COMPLAINING ABOUT the keyword,
    not actually invoking it.
    """
    return is_informational_context(text, keyword) or is_diagnostic_context(text, keyword)


# ---------------------------------------------------------------------------
# Self-test (run with --self-test)
# ---------------------------------------------------------------------------


def _self_test() -> None:
    cases: list[tuple[str, str, str, bool]] = [
        # (label, text, keyword, expected)
        # --- Informational ---
        ("EN informational", "what is ralph?", "ralph", True),
        ("ZH-TW informational", "ralph 怎麼用啊", "ralph", True),
        ("ZH-CN informational", "什么是 ralph", "ralph", True),
        ("JA informational", "ralphとは何ですか", "ralph", True),
        ("KO informational", "ralph 사용법 알려줘", "ralph", True),
        # --- Diagnostic ---
        ("EN diagnostic loop", "ralph keeps looping and I can't stop it", "ralph", True),
        ("EN diagnostic bug", "there is a bug with ralph today", "ralph", True),
        # --- Should NOT be skipped ---
        ("Normal invocation", "ralph do a deep research on AI", "ralph", False),
        ("No keyword", "what is ultrawork?", "ralph", False),
        ("Code block", "```\nwhat is ralph?\n```", "ralph", False),
    ]

    passed = 0
    failed = 0
    for label, text, kw, expected in cases:
        result = should_skip_keyword_trigger(text, kw)
        status = "PASS" if result == expected else "FAIL"
        if status == "PASS":
            passed += 1
        else:
            failed += 1
        print(f"[{status}] {label}")
        if result != expected:
            print(f"       text={text!r}  keyword={kw!r}")
            print(f"       expected={expected}  got={result}")

    print(f"\n{passed}/{passed + failed} passed")
    if failed:
        sys.exit(1)


if __name__ == "__main__":
    if "--self-test" in sys.argv:
        _self_test()
    else:
        print(__doc__)
