"""Email subjects and bodies."""

SYMBOLS = {"USD": "$", "EUR": "€", "GBP": "£"}


def format_price(cents, currency="USD"):
    symbol = SYMBOLS.get(currency, currency + " ")
    return f"{symbol}{cents / 100}"


def order_total(order):
    return sum(line["unit_cents"] * line["quantity"] for line in order["lines"])


def confirmation_email(order):
    subject = f"Order {order['id']} confirmed"
    lines = [f"Hi {order['customer']},", "", "Thanks for your order:"]
    for line in order["lines"]:
        price = format_price(line["unit_cents"] * line["quantity"], order["currency"])
        lines.append(f"  {line['quantity']} x {line['name']}: {price}")
    lines += ["", f"Total: {format_price(order_total(order), order['currency'])}"]
    return subject, "\n".join(lines)


def shipping_email(order, tracking_number):
    subject = f"Order {order['id']} has shipped"
    total = format_price(order_total(order), order["currency"])
    body = (
        f"Hi {order['customer']},\n\n"
        f"Your order {order['id']} ({total}) is on its way.\n"
        f"Tracking number: {tracking_number}\n"
    )
    return subject, body
