import unittest

from src.linear_probing import LinearProbingTable
from test_hash_table import CommonHashTableTests


class LinearProbingTableTests(CommonHashTableTests, unittest.TestCase):
    table_class = LinearProbingTable

    def test_collisions_use_next_slot(self):
        table = LinearProbingTable(capacity=8, max_load=None)
        yonsei = "https://yonsei.ac.kr"
        google = "https://google.com"
        table[yonsei] = "yonsei"
        table[google] = "google"

        self.assertEqual(table.probe_sequence(yonsei), [3])
        self.assertEqual(table.probe_sequence(google), [3, 4])

    def test_probe_wraps_from_last_slot_to_zero(self):
        table = LinearProbingTable(capacity=8, max_load=None)
        first = "https://c.com"
        second = "https://youtube.com"
        table[first] = "c"
        table[second] = "youtube"

        self.assertEqual(table.probe_sequence(first), [7])
        self.assertEqual(table.probe_sequence(second), [7, 0])

    def test_wrapped_keys_are_retrievable_and_overwrite_keeps_length(self):
        table = LinearProbingTable(capacity=8, max_load=None)
        table["https://c.com"] = "first"
        table["https://youtube.com"] = "youtube"

        self.assertEqual(table["https://c.com"], "first")
        self.assertEqual(table["https://youtube.com"], "youtube")

        table["https://c.com"] = "updated"

        self.assertEqual(table["https://c.com"], "updated")
        self.assertEqual(len(table), 2)

    def test_insert_into_full_table_raises_instead_of_looping(self):
        table = LinearProbingTable(capacity=8, max_load=None)
        for index in range(8):
            table[f"key-{index}"] = f"value-{index}"

        with self.assertRaises(Exception):
            table["new-key"] = "new-value"

    def test_lookup_in_full_table_stops_after_visiting_every_slot(self):
        table = LinearProbingTable(capacity=8, max_load=None)
        for index in range(8):
            table[f"key-{index}"] = f"value-{index}"

        with self.assertRaises(KeyError):
            _ = table["missing-key"]

        self.assertEqual(len(table.probe_sequence("missing-key")), 8)


if __name__ == "__main__":
    unittest.main()
