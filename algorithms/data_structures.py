# Data structures written from scratch for the graph project.
# We do not use Python's dict, set, sorted(), list.sort(), heapq or deque here.
#
#   HashMap   : put / get / contains   -> O(1) on average, O(n) in the worst case
#   HashSet   : add / contains         -> O(1) on average
#   Queue     : enqueue / dequeue      -> O(1) (amortised, because the array sometimes doubles)
#   MinHeap   : push / pop             -> O(log n)
#   merge_sort: sort n items           -> O(n log n), needs O(n) extra space


def my_hash(key):
    # Polynomial rolling hash: h = h * 31 + (code of each character).
    # Works for strings, numbers and tuples because we hash their text form.
    text = str(key)
    h = 0
    for ch in text:
        h = (h * 31 + ord(ch)) % 1000000007
    return h


class HashMap:
    # Hash table with "separate chaining": every bucket is a small list of [key, value] pairs.
    # When the table gets more than 75% full we double the number of buckets (rehash).

    def __init__(self, capacity=8, can_resize=True):
        self.capacity = capacity
        self.buckets = []
        for i in range(capacity):
            self.buckets.append([])
        self.count = 0
        self.can_resize = can_resize
        self.probes = 0          # how many pairs we looked at (used in complexity_check.py)

    def bucket_of(self, key):
        return self.buckets[my_hash(key) % self.capacity]

    def put(self, key, value):
        bucket = self.bucket_of(key)
        for pair in bucket:
            if pair[0] == key:   # key already there -> just change the value
                pair[1] = value
                return
        bucket.append([key, value])
        self.count += 1
        if self.can_resize and self.count / self.capacity > 0.75:
            self.resize()

    def get(self, key, default=None):
        for pair in self.bucket_of(key):
            self.probes += 1
            if pair[0] == key:
                return pair[1]
        return default

    def contains(self, key):
        for pair in self.bucket_of(key):
            self.probes += 1
            if pair[0] == key:
                return True
        return False

    def resize(self):
        old_buckets = self.buckets
        self.capacity = self.capacity * 2
        self.buckets = []
        for i in range(self.capacity):
            self.buckets.append([])
        for bucket in old_buckets:          # every key goes to its new bucket: O(n)
            for pair in bucket:
                self.bucket_of(pair[0]).append(pair)

    def keys(self):
        result = []
        for bucket in self.buckets:
            for pair in bucket:
                result.append(pair[0])
        return result

    def size(self):
        return self.count

    def load_factor(self):
        return self.count / self.capacity

    # These let us write  m[key]  and  key in m  like with a normal dictionary.
    def __getitem__(self, key):
        for pair in self.bucket_of(key):
            if pair[0] == key:
                return pair[1]
        raise KeyError(key)

    def __setitem__(self, key, value):
        self.put(key, value)

    def __contains__(self, key):
        return self.contains(key)

    def __len__(self):
        return self.count


class HashSet:
    # A set is just a HashMap where we only care about the keys.

    def __init__(self):
        self.map = HashMap()

    def add(self, item):
        self.map.put(item, True)

    def contains(self, item):
        return self.map.contains(item)

    def __contains__(self, item):
        return self.map.contains(item)

    def __len__(self):
        return self.map.size()


class Queue:
    # FIFO queue stored in a circular array.
    # front = index of the first item, the items are at front, front+1, ... (wrapping around).

    def __init__(self, capacity=8):
        self.data = [None] * capacity
        self.front = 0
        self.count = 0

    def enqueue(self, item):
        if self.count == len(self.data):     # array is full -> make it twice as big
            self.grow()
        back = (self.front + self.count) % len(self.data)
        self.data[back] = item
        self.count += 1

    def dequeue(self):
        if self.count == 0:
            raise IndexError("dequeue from an empty queue")
        item = self.data[self.front]
        self.data[self.front] = None
        self.front = (self.front + 1) % len(self.data)
        self.count -= 1
        return item

    def grow(self):
        new_data = [None] * (2 * len(self.data))
        for i in range(self.count):
            new_data[i] = self.data[(self.front + i) % len(self.data)]
        self.data = new_data
        self.front = 0

    def is_empty(self):
        return self.count == 0

    def size(self):
        return self.count

    def to_list(self):
        result = []
        for i in range(self.count):
            result.append(self.data[(self.front + i) % len(self.data)])
        return result


def comes_before(a, b):
    # "Natural" order for vertex labels: numbers first (numerically), then text (A-Z).
    # So we get 1, 2, 10, A, B instead of 1, 10, 2, A, B.
    a_is_number = a.isdigit()
    b_is_number = b.isdigit()
    if a_is_number and b_is_number:
        return int(a) < int(b)
    if a_is_number and not b_is_number:
        return True
    if b_is_number and not a_is_number:
        return False
    return a < b


class MinHeap:
    # Binary min-heap stored in a list. The smallest label (natural order) is always at index 0.
    # Children of index i are 2i+1 and 2i+2, the parent is (i-1)//2.

    def __init__(self):
        self.items = []

    def push(self, item):
        self.items.append(item)
        i = len(self.items) - 1
        while i > 0:                                   # sift up
            parent = (i - 1) // 2
            if comes_before(self.items[i], self.items[parent]):
                self.items[i], self.items[parent] = self.items[parent], self.items[i]
                i = parent
            else:
                break

    def pop(self):
        if len(self.items) == 0:
            raise IndexError("pop from an empty heap")
        smallest = self.items[0]
        last = self.items.pop()
        if len(self.items) > 0:
            self.items[0] = last
            i = 0
            while True:                                # sift down
                left = 2 * i + 1
                right = 2 * i + 2
                best = i
                if left < len(self.items) and comes_before(self.items[left], self.items[best]):
                    best = left
                if right < len(self.items) and comes_before(self.items[right], self.items[best]):
                    best = right
                if best == i:
                    break
                self.items[i], self.items[best] = self.items[best], self.items[i]
                i = best
        return smallest

    def is_empty(self):
        return len(self.items) == 0

    def size(self):
        return len(self.items)


def merge_sort(items):
    # Sort labels in natural order. Split in half, sort both halves, then merge them.
    if len(items) <= 1:
        return list(items)
    middle = len(items) // 2
    left = merge_sort(items[:middle])
    right = merge_sort(items[middle:])

    result = []
    i = 0
    j = 0
    while i < len(left) and j < len(right):
        if comes_before(right[j], left[i]):
            result.append(right[j])
            j += 1
        else:                       # on a tie we take from the left, so the sort is stable
            result.append(left[i])
            i += 1
    while i < len(left):
        result.append(left[i])
        i += 1
    while j < len(right):
        result.append(right[j])
        j += 1
    return result


def reverse_list(items):
    result = []
    for i in range(len(items) - 1, -1, -1):
        result.append(items[i])
    return result
