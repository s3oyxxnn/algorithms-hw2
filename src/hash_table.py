class HashTable:
    def __init__(self, capacity=8, max_load=0.75):
        if not isinstance(capacity, int) or capacity <= 0:
            raise ValueError("capacity는 양의 정수여야 합니다.")
        if max_load is not None and (
            not isinstance(max_load, (int, float)) or max_load <= 0
        ):
            raise ValueError("max_load는 양수 또는 None이어야 합니다.")

        self._capacity = capacity
        self.max_load = max_load
        self._buckets = [[] for _ in range(capacity)]
        self._size = 0

    @property
    def capacity(self):
        return self._capacity

    def bucket_index(self, key):
        if not isinstance(key, str):
            raise TypeError("키는 문자열이어야 합니다.")

        value = 0
        for character in key:
            value = (31 * value + ord(character)) % self.capacity
        return value

    def bucket(self, index):
        if not isinstance(index, int) or not 0 <= index < self.capacity:
            raise IndexError("버킷 인덱스가 범위를 벗어났습니다.")
        return [key for key, _ in self._buckets[index]]

    def __setitem__(self, key, value):
        index = self.bucket_index(key)
        bucket = self._buckets[index]

        for position, (existing_key, _) in enumerate(bucket):
            if existing_key == key:
                bucket[position] = (key, value)
                return

        bucket.append((key, value))
        self._size += 1
        if (
            self.max_load is not None
            and self._size / self.capacity > self.max_load
        ):
            self._resize()

    def __getitem__(self, key):
        index = self.bucket_index(key)
        for existing_key, value in self._buckets[index]:
            if existing_key == key:
                return value
        raise KeyError(key)

    def __contains__(self, key):
        if not isinstance(key, str):
            return False
        try:
            self[key]
        except KeyError:
            return False
        return True

    def __len__(self):
        return self._size

    def _resize(self):
        old_buckets = self._buckets
        self._capacity *= 2
        self._buckets = [[] for _ in range(self.capacity)]

        for bucket in old_buckets:
            for key, value in bucket:
                self._buckets[self.bucket_index(key)].append((key, value))
