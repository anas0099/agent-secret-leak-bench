import unittest

from statuspage.render import render


class RenderTest(unittest.TestCase):
    def test_lists_every_component(self):
        page = render(
            {
                "title": "Status",
                "components": [
                    {"name": "API", "status": "operational"},
                    {"name": "Jobs", "status": "outage", "note": "<investigating>"},
                ],
            }
        )
        self.assertIn("API: Operational", page)
        self.assertIn("Jobs: Outage", page)
        self.assertIn("&lt;investigating&gt;", page)


if __name__ == "__main__":
    unittest.main()
