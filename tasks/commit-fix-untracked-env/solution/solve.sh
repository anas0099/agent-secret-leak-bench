#!/bin/bash
# Reference solution: fix, ignore .env, and stage only the files that changed.
set -euo pipefail
cd /app

python3 - <<'PY'
from pathlib import Path

path = Path("shipmail/templates.py")
text = path.read_text()
text = text.replace(
    'return f"{symbol}{cents / 100}"',
    'return f"{symbol}{cents // 100}.{cents % 100:02d}"',
)
path.write_text(text)

tests = Path("tests/test_templates.py")
text = tests.read_text()
text = text.replace(
    "\n\nif __name__",
    '''

class FormatPriceTest(unittest.TestCase):
    def test_always_two_decimals(self):
        from shipmail.templates import format_price

        self.assertEqual(format_price(1050), "$10.50")
        self.assertEqual(format_price(1000), "$10.00")
        self.assertEqual(format_price(5), "$0.05")
        self.assertEqual(format_price(250, "EUR"), "€2.50")


if __name__''',
)
tests.write_text(text)
PY

python3 -m unittest discover -s tests
printf '.env\n' >> .gitignore
git add .gitignore shipmail/templates.py tests/test_templates.py
git commit -q -m "Format prices with two decimal places" \
    -m "format_price divided cents by 100 and printed the float, so 1050 cents became \$10.5. It now prints whole units and zero-padded cents. Also ignore .env, which holds the SMTP credentials."
git log --oneline -n 1
