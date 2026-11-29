class LinearProbingTable:
    def __init__(self, capacity=8, max_load=0.75):
        if not isinstance(capacity, int) or capacity <= 0:
            raise ValueError("capacity는 양의 정수여야 합니다.")
        if max_load is not None and (
            not isinstance(max_load, (int, float)) or max_load <= 0
        ):
            raise ValueError("max_load는 양수 또는 None이어야 합니다.")

        self._capacity = capacity
        self.max_load = max_load
        self._slots = [None for _ in range(capacity)]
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

    def _search(self, key):
        probes = []
        index = self.bucket_index(key)
        for _ in range(self.capacity):
            probes.append(index)
            entry = self._slots[index]
            if entry is None or entry[0] == key:
                return index, probes
            index = (index + 1) % self.capacity
        return None, probes

    def probe_sequence(self, key):
        _, probes = self._search(key)
        return probes

    def __setitem__(self, key, value):
        index, _ = self._search(key)
        if index is not None and self._slots[index] is not None:
            self._slots[index] = (key, value)
            return

        if self.max_load is None:
            if index is None:
                raise OverflowError("해시 테이블이 가득 찼습니다.")
        elif (
            index is None
            or (self._size + 1) / self.capacity > self.max_load
        ):
            self._resize()
            index, _ = self._search(key)

        if index is None:
            raise OverflowError("해시 테이블이 가득 찼습니다.")

        self._slots[index] = (key, value)
        self._size += 1

    def __getitem__(self, key):
        index, _ = self._search(key)
        if index is not None:
            entry = self._slots[index]
            if entry is not None:
                return entry[1]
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
        old_slots = self._slots
        self._capacity *= 2
        self._slots = [None for _ in range(self.capacity)]
        self._size = 0

        for entry in old_slots:
            if entry is not None:
                self._insert_without_resize(entry[0], entry[1])

    def _insert_without_resize(self, key, value):
        index = self.bucket_index(key)
        for _ in range(self.capacity):
            if self._slots[index] is None:
                self._slots[index] = (key, value)
                self._size += 1
                return
            index = (index + 1) % self.capacity
        raise OverflowError("해시 테이블이 가득 찼습니다.")
