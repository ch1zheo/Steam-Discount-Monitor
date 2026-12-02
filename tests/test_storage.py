import json
import os
import tempfile
import unittest

import storage


class StorageTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.path = os.path.join(self.tmp.name, "state.json")

    def tearDown(self):
        self.tmp.cleanup()

    def test_load_missing_returns_empty(self):
        self.assertEqual(storage.load_state(self.path), {})

    def test_roundtrip_and_helpers(self):
        state = {}
        storage.set_discount(state, 1, "ru", 50, "Game")
        storage.set_discount(state, 1, "ua", 25, "Game")
        storage.set_arbitrage(state, 1, 12.5)
        storage.save_state(state, self.path)

        loaded = storage.load_state(self.path)
        self.assertEqual(loaded["1"]["regions"], {"ru": 50, "ua": 25})
        self.assertEqual(loaded["1"]["name"], "Game")
        self.assertEqual(storage.get_arbitrage(loaded, "1"), 12.5)
        self.assertFalse(storage.should_notify(loaded, 1, "ru", 50))
        self.assertTrue(storage.should_notify(loaded, 1, "ru", 40))
        self.assertTrue(storage.should_notify(loaded, 1, "kz", 10))

    def test_remove_discount_keeps_other_regions(self):
        state = {}
        storage.set_discount(state, 1, "ru", 50)
        storage.set_discount(state, 1, "ua", 25)
        storage.remove_discount(state, 1, "ru")
        self.assertEqual(state["1"]["regions"], {"ua": 25})
        storage.remove_discount(state, 1, "ua")
        self.assertNotIn("1", state)

    def test_broken_json_starts_empty(self):
        with open(self.path, "w", encoding="utf-8") as f:
            f.write("{broken")
        self.assertEqual(storage.load_state(self.path), {})

    def test_unexpected_shapes_are_dropped(self):
        with open(self.path, "w", encoding="utf-8") as f:
            json.dump({"1": "bad", "2": {"regions": "bad"}}, f)
        self.assertEqual(storage.load_state(self.path), {"2": {"regions": {}}})

    def test_atomic_write_leaves_no_tmp(self):
        storage.save_state({"1": {"regions": {"ru": 5}}}, self.path)
        self.assertFalse(os.path.exists(self.path + ".tmp"))


if __name__ == "__main__":
    unittest.main()
