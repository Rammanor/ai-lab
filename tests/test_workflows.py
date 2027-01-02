import re
from pathlib import Path

WORKFLOWS = Path(__file__).parent.parent / ".github" / "workflows"


def test_command_rules_do_not_end_inside_a_word():
    """`Bash(x/:*)` means "x/", a space, then anything, so it misses `x/name`."""
    rules = [
        rule
        for path in WORKFLOWS.glob("*.yml")
        for rule in re.findall(r"Bash\([^)]*\)", path.read_text())
    ]

    assert rules
    assert [rule for rule in rules if rule.endswith("/:*)")] == []
