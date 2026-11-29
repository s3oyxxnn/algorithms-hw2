import unittest

from src.hash_table import HashTable


class CommonHashTableTests:
    table_class = None

    # SPEC 6절: 빈 테이블에서 키를 조회하면 KeyError가 발생한다.
    def test_lookup_in_empty_table_raises_key_error(self):
        table = self.table_class()

        with self.assertRaises(KeyError):
            _ = table["missing"]

    # SPEC 6절: 지정된 두 URL은 capacity=8일 때 모두 3번 버킷에 해시된다.
    def test_specified_urls_collide_and_both_remain_retrievable(self):
        capacity = 8
        urls = ("https://yonsei.ac.kr", "https://google.com")

        def bucket_index(key):
            value = 0
            for character in key:
                value = (31 * value + ord(character)) % capacity
            return value

        self.assertEqual(bucket_index(urls[0]), 3)
        self.assertEqual(bucket_index(urls[1]), 3)

        table = self.table_class(capacity=capacity)
        table[urls[0]] = "yonsei"
        table[urls[1]] = "google"

        self.assertEqual(table[urls[0]], "yonsei")
        self.assertEqual(table[urls[1]], "google")

    # SPEC 6절: 같은 키를 다시 넣으면 값만 바뀌고 항목 수는 그대로다.
    def test_setting_same_key_updates_value_without_increasing_length(self):
        table = self.table_class()
        table["key"] = "first"

        table["key"] = "updated"

        self.assertEqual(table["key"], "updated")
        self.assertEqual(len(table), 1)

    # SPEC 6절: capacity=8, max_load=0.75에서 7번째 항목을 넣으면 16으로 확장된다.
    def test_seventh_item_doubles_capacity_and_preserves_existing_items(self):
        table = self.table_class(capacity=8, max_load=0.75)
        items = [(f"key-{index}", f"value-{index}") for index in range(7)]

        for key, value in items[:6]:
            table[key] = value
        self.assertEqual(table.capacity, 8)

        key, value = items[6]
        table[key] = value

        self.assertEqual(table.capacity, 16)
        for key, value in items:
            with self.subTest(key=key):
                self.assertEqual(table[key], value)


class HashTableTests(CommonHashTableTests, unittest.TestCase):
    table_class = HashTable

    # SPEC 6절: max_load=None이면 항목 수가 버킷 수를 넘어도 확장하지 않는다.
    def test_none_max_load_disables_growth(self):
        table = HashTable(capacity=8, max_load=None)

        for index in range(10):
            table[f"key-{index}"] = f"value-{index}"

        self.assertEqual(len(table), 10)
        self.assertEqual(table.capacity, 8)
        for index in range(10):
            with self.subTest(index=index):
                self.assertEqual(table[f"key-{index}"], f"value-{index}")

    # SPEC 3절, 6절: 두 지정 URL은 capacity=8에서 3번 버킷에 해시되고 그 버킷에 함께 저장된다.
    def test_bucket_index_and_contents_for_specified_colliding_urls(self):
        table = HashTable(capacity=8)
        urls = ("https://yonsei.ac.kr", "https://google.com")

        for index, url in enumerate(urls):
            table[url] = f"value-{index}"

        for url in urls:
            with self.subTest(url=url):
                self.assertEqual(table.bucket_index(url), 3)
                self.assertIn(url, table.bucket(3))

    # SPEC 3절, 6절: 체이닝된 버킷에 없는 키를 조회하면 KeyError가 발생한다.
    def test_missing_key_in_collision_bucket_raises_key_error(self):
        table = HashTable(capacity=8)
        urls = ("https://yonsei.ac.kr", "https://google.com")

        for index, url in enumerate(urls):
            table[url] = f"value-{index}"

        missing_key = next(
            f"missing-{index}"
            for index in range(1000)
            if table.bucket_index(f"missing-{index}") == 3
        )

        with self.assertRaises(KeyError):
            _ = table[missing_key]


if __name__ == "__main__":
    unittest.main()
