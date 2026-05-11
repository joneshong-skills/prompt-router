#!/Users/joneshong/.local/bin/python3
"""Layer 2: intent_guard dataflow test

Tests multi-function integration scenarios:
- Mixed informational + actionable in one real prompt
- Korean/Japanese multi-language mix
- Diagnostic overlapping with valid invocation
- should_skip pipeline consistency with individual functions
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


# ---------------------------------------------------------------------------
# Dataflow Case 1: Mixed real-world prompt
# "什麼是 ralph，但我也想用 ralph 來做深度研究"
# Informational segment exists → should_skip must be True (OR logic)
# ---------------------------------------------------------------------------
mixed_zh = "什麼是 ralph，但我也想用 ralph 來做深度研究"

info_result = is_informational_context(mixed_zh, "ralph")
diag_result = is_diagnostic_context(mixed_zh, "ralph")
skip_result = should_skip_keyword_trigger(mixed_zh, "ralph")

check(
    "Mixed ZH: is_informational_context detects '什麼是 ralph'",
    info_result,
    True,
)
check(
    "Mixed ZH: is_diagnostic_context is False (no complaint pattern)",
    diag_result,
    False,
)
check(
    "Mixed ZH: should_skip True because informational segment exists",
    skip_result,
    True,
)
# Consistency: should_skip must equal (info OR diag)
check(
    "Mixed ZH: should_skip == (is_informational OR is_diagnostic)",
    skip_result,
    info_result or diag_result,
)

# ---------------------------------------------------------------------------
# Dataflow Case 2: Diagnostic segment alone → correct pipeline
# "ralph keeps crashing and I need help"
# ---------------------------------------------------------------------------
diag_en = "ralph keeps crashing and I need help"

info2 = is_informational_context(diag_en, "ralph")
diag2 = is_diagnostic_context(diag_en, "ralph")
skip2 = should_skip_keyword_trigger(diag_en, "ralph")

check("Diagnostic EN: is_informational False", info2, False)
check("Diagnostic EN: is_diagnostic True", diag2, True)
check("Diagnostic EN: should_skip True", skip2, True)
check(
    "Diagnostic EN: should_skip == (info OR diag)",
    skip2,
    info2 or diag2,
)

# ---------------------------------------------------------------------------
# Dataflow Case 3: Pure actionable invocation — both must be False
# "ralph do a deep research on memvault architecture"
# ---------------------------------------------------------------------------
action_en = "ralph do a deep research on memvault architecture"

info3 = is_informational_context(action_en, "ralph")
diag3 = is_diagnostic_context(action_en, "ralph")
skip3 = should_skip_keyword_trigger(action_en, "ralph")

check("Actionable EN: is_informational False", info3, False)
check("Actionable EN: is_diagnostic False", diag3, False)
check("Actionable EN: should_skip False", skip3, False)

# ---------------------------------------------------------------------------
# Dataflow Case 4: Japanese informational
# "ralphとは何ですか、使い方を教えて"
# ---------------------------------------------------------------------------
mixed_ja = "ralphとは何ですか、使い方を教えて"

info4 = is_informational_context(mixed_ja, "ralph")
skip4 = should_skip_keyword_trigger(mixed_ja, "ralph")

check("JA informational: is_informational True", info4, True)
check("JA informational: should_skip True", skip4, True)

# ---------------------------------------------------------------------------
# Dataflow Case 5: Code block contains informational pattern → must NOT skip
# The strip_code_blocks layer must neutralise this.
# ---------------------------------------------------------------------------
code_block = "```python\nwhat is ralph?\n```\nralph do research on ai"

info5 = is_informational_context(code_block, "ralph")
skip5 = should_skip_keyword_trigger(code_block, "ralph")

check("Code-block isolation: is_informational False (stripped)", info5, False)
check("Code-block isolation: should_skip False", skip5, False)

# ---------------------------------------------------------------------------
# Dataflow Case 6: Both informational AND diagnostic in one prompt
# should_skip must still be True
# ---------------------------------------------------------------------------
both = "what is ralph? also ralph keeps looping and I hate it"

info6 = is_informational_context(both, "ralph")
diag6 = is_diagnostic_context(both, "ralph")
skip6 = should_skip_keyword_trigger(both, "ralph")

check("Both info+diag: is_informational True", info6, True)
check("Both info+diag: is_diagnostic True", diag6, True)
check("Both info+diag: should_skip True", skip6, True)

# Summary
print(f"\nLayer 2 dataflow: {PASS}/{PASS + FAIL} passed")
if FAIL:
    sys.exit(1)
