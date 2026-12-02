import unittest

from bs4 import BeautifulSoup

from steam_api import _parse_results_html, _price_to_float


def price(text):
    return _price_to_float(BeautifulSoup(f"<div>{text}</div>", "html.parser").div)


class PriceTests(unittest.TestCase):
    def test_comma_decimal_with_space_thousands(self):
        self.assertEqual(price("1 299,00 pуб."), 1299.0)

    def test_kzt_price(self):
        self.assertEqual(price("12 999,00 ₸"), 12999.0)

    def test_dot_decimal_with_comma_thousands(self):
        self.assertEqual(price("1,299.00"), 1299.0)

    def test_comma_decimal_with_dot_thousands(self):
        self.assertEqual(price("1.299,00"), 1299.0)

    def test_integer_price(self):
        self.assertEqual(price("199"), 199.0)

    def test_free_is_none(self):
        self.assertIsNone(price("Бесплатно"))


class ParseTests(unittest.TestCase):
    def test_parses_discounted_row(self):
        html = (
            '<a class="search_result_row" data-ds-appid="123">'
            '<span class="title">Tom &amp; Jerry &lt;Test&gt;</span>'
            '<div class="discount_pct">-50%</div>'
            '<div class="discount_original_price">1 299,00 pуб.</div>'
            '<div class="discount_final_price">649,00 pуб.</div>'
            '</a>'
            '<a class="search_result_row" data-ds-appid="456,789">'
            '<span class="title">No Discount</span>'
            '<div class="search_price">100 pуб.</div>'
            '</a>'
        )
        games = _parse_results_html(html, "ru")
        self.assertEqual(len(games), 1)
        game = games[0]
        self.assertEqual(game["appid"], 123)
        self.assertEqual(game["name"], "Tom & Jerry <Test>")
        self.assertEqual(game["discount_percent"], 50)
        self.assertEqual(game["original_price"], 1299.0)
        self.assertEqual(game["final_price"], 649.0)
        self.assertEqual(game["region"], "ru")


if __name__ == "__main__":
    unittest.main()
