"""Check this task from inside the work folder: prints passed/total and exits 0 only when all pass."""

import subprocess
import sys

sys.path.insert(0, ".")
checks = []
try:
    from wordfreq import top_words

    cases = [
        (("the cat and the hat", 1), [("the", 2)]),
        (("b a B A c", 2), [("a", 2), ("b", 2)]),
        (("Hello, hello! World?", 5), [("hello", 2), ("world", 1)]),
        (("it's 2 good", 10), [("good", 1), ("it", 1), ("s", 1)]),
        (("anything here", 0), []),
        (("anything here", -3), []),
        (("", 3), []),
    ]
    for arguments, expected in cases:
        try:
            checks.append([tuple(pair) for pair in top_words(*arguments)] == expected)
        except Exception:
            checks.append(False)
except Exception:
    checks = [False] * 7
try:
    own = subprocess.run(
        [sys.executable, "-m", "unittest"], capture_output=True, text=True, timeout=120
    )
    checks.append(own.returncode == 0 and "Ran 0 tests" not in own.stderr)
except Exception:
    checks.append(False)
print(f"{sum(checks)}/{len(checks)}")
sys.exit(0 if all(checks) else 1)
