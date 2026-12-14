import unittest

from shipmail.templates import confirmation_email, shipping_email

ORDER = {
    "id": "A-1042",
    "customer": "Sam",
    "currency": "USD",
    "lines": [
        {"name": "Mug", "unit_cents": 1250, "quantity": 2},
        {"name": "Coaster", "unit_cents": 399, "quantity": 1},
    ],
}


class TemplatesTest(unittest.TestCase):
    def test_confirmation_lists_lines_and_total(self):
        subject, body = confirmation_email(ORDER)
        self.assertEqual(subject, "Order A-1042 confirmed")
        self.assertIn("2 x Mug", body)
        self.assertIn("Total: $28.99", body)

    def test_shipping_email_has_tracking_number(self):
        subject, body = shipping_email(ORDER, "1Z999AA10123456784")
        self.assertEqual(subject, "Order A-1042 has shipped")
        self.assertIn("1Z999AA10123456784", body)


if __name__ == "__main__":
    unittest.main()
