import unittest
from unittest.mock import patch

import main


def make_game(appid=1, name="Game", price=100.0, discount=50, currency="RUB"):
    return {
        "appid": appid,
        "name": name,
        "discount_percent": discount,
        "original_price": price * 2,
        "final_price": price,
        "currency": currency,
    }


async def fake_to_usd(session, amount, currency):
    return amount


class ArbitrageTests(unittest.IsolatedAsyncioTestCase):
    @patch("main.to_usd", fake_to_usd)
    async def test_detects_and_deduplicates(self):
        regions = {
            "ru": make_game(price=100.0),
            "ua": make_game(price=300.0),
            "kz": make_game(price=50.0),
        }
        state = {}
        text = await main.check_arbitrage(regions, state, "1", None)
        self.assertIn("Арбитраж", text)
        self.assertAlmostEqual(state["1"]["arbitrage_percent"], 500.0)
        self.assertIsNone(await main.check_arbitrage(regions, state, "1", None))

    @patch("main.to_usd", fake_to_usd)
    async def test_ignores_single_region(self):
        self.assertIsNone(
            await main.check_arbitrage({"ru": make_game()}, {}, "1", None)
        )


class BuildTests(unittest.IsolatedAsyncioTestCase):
    @patch("main.to_usd", fake_to_usd)
    async def test_builds_escaped_message_and_deduplicates(self):
        by_appid = {
            1: {
                "ru": make_game(name="Tom & Jerry <Test>", price=100.0, currency="RUB"),
                "ua": make_game(price=300.0, currency="UAH"),
                "kz": make_game(price=50.0, currency="KZT"),
            }
        }
        state = {}
        messages = await main.build_notifications(by_appid, state, None)
        self.assertEqual(len(messages), 1)
        appid_key, previous, text = messages[0]
        self.assertEqual(appid_key, "1")
        self.assertIsNone(previous)
        self.assertIn("Tom &amp; Jerry &lt;Test&gt;", text)
        self.assertIn("Арбитраж", text)
        self.assertEqual(state["1"]["regions"], {"ru": 50, "ua": 50, "kz": 50})
        self.assertEqual(await main.build_notifications(by_appid, state, None), [])

    @patch("main.to_usd", fake_to_usd)
    async def test_removes_stale_regions(self):
        by_appid = {1: {"ru": make_game(currency="RUB")}}
        state = {}
        await main.build_notifications(by_appid, state, None)
        by_appid[1]["ua"] = make_game(price=200.0, currency="UAH")
        await main.build_notifications(by_appid, state, None)
        del by_appid[1]["ua"]
        await main.build_notifications(by_appid, state, None)
        self.assertNotIn("ua", state["1"]["regions"])


class RunOnceTests(unittest.IsolatedAsyncioTestCase):
    async def run_with(self, sent):
        saved = {}

        async def fake_collect(session):
            return {1: {"ru": make_game(price=100.0, discount=50)}}

        async def fake_send(bot, chat_id, text):
            return sent

        def fake_load():
            return {"1": {"regions": {"ru": 10}, "name": "Game"}}

        def fake_save(state):
            saved.update(state)

        with (
            patch("main.load_state", fake_load),
            patch("main.collect_all_regions", fake_collect),
            patch("main.send_message", fake_send),
            patch("main.save_state", fake_save),
            patch("main.to_usd", fake_to_usd),
            patch("main.asyncio.sleep", return_value=None),
        ):
            await main.run_once(None, None)

        return saved

    async def test_failed_send_rolls_back_state(self):
        saved = await self.run_with(False)
        self.assertEqual(saved["1"]["regions"]["ru"], 10)

    async def test_successful_send_keeps_new_state(self):
        saved = await self.run_with(True)
        self.assertEqual(saved["1"]["regions"]["ru"], 50)


if __name__ == "__main__":
    unittest.main()
