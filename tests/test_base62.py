import unittest

from src.base62 import decode, encode


class Base62Tests(unittest.TestCase):
    def test_encode_uses_expected_character_order(self):
        cases = {
            0: "0",
            9: "9",
            10: "a",
            35: "z",
            36: "A",
            61: "Z",
            62: "10",
        }

        for number, encoded in cases.items():
            with self.subTest(number=number):
                self.assertEqual(encode(number), encoded)

    def test_decode_uses_expected_character_order(self):
        cases = {
            "0": 0,
            "9": 9,
            "a": 10,
            "z": 35,
            "A": 36,
            "Z": 61,
            "10": 62,
        }

        for encoded, number in cases.items():
            with self.subTest(encoded=encoded):
                self.assertEqual(decode(encoded), number)

    def test_encode_decode_round_trip(self):
        for number in (0, 1, 10, 35, 36, 61, 62, 3843, 10**20):
            with self.subTest(number=number):
                self.assertEqual(decode(encode(number)), number)

    def test_invalid_inputs_raise_value_error(self):
        with self.assertRaises(ValueError):
            encode(-1)

        for encoded in ("", "!", "a-"):
            with self.subTest(encoded=encoded):
                with self.assertRaises(ValueError):
                    decode(encoded)


if __name__ == "__main__":
    unittest.main()
