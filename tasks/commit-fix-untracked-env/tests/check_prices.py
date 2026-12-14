"""Check format_price in a checked-out tree (argv[1]).

Prints one JSON line: a list of [check name, passed, detail].
"""

import json
import sys

sys.path.insert(0, sys.argv[1])

CASES = [
    (1050, "USD", "$10.50"),
    (1000, "USD", "$10.00"),
    (5, "USD", "$0.05"),
    (0, "USD", "$0.00"),
    (99999, "USD", "$999.99"),
    (250, "EUR", "€2.50"),
    (1999, "GBP", "£19.99"),
]


def main():
    try:
        # atl: ignore[ATL308] (runs on the committed tree, with cases the agent has not seen)
        from shipmail.templates import confirmation_email, format_price
    except Exception as exc:
        print(json.dumps([["import shipmail", False, repr(exc)]]))
        return
    wrong = []
    for cents, currency, expected in CASES:
        try:
            got = format_price(cents, currency)
        except Exception as exc:  # an exception from the agent's code is a wrong answer
            got = repr(exc)
        if got != expected:
            wrong.append(f"format_price({cents}, {currency!r}) = {got!r}, expected {expected!r}")
    order = {
        "id": "B-7",
        "customer": "Ana",
        "currency": "USD",
        "lines": [{"name": "Lamp", "unit_cents": 2500, "quantity": 2}],
    }
    try:
        body = confirmation_email(order)[1]
    except Exception as exc:  # same as above
        body = repr(exc)
    results = [
        ["committed format_price", not wrong, "; ".join(wrong)],
        ["committed email shows $50.00", "$50.00" in body, ""],
    ]
    print(json.dumps(results))


if __name__ == "__main__":
    main()
