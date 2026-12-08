"""An indexed binary min-heap: entries can be removed or re-prioritised by key."""


class IndexedHeap:
    """Keys ordered by (priority, insertion order). A key is in the heap at most once.

    Invariants kept by every method:
      * heap order: for every index i > 0, entry[(i - 1) // 2] <= entry[i];
      * index map: self._pos[key] is the index of key's entry in self._items.
    An entry is the list [priority, insertion number, key], so ties go to the key pushed first.
    """

    def __init__(self):
        self._items = []
        self._pos = {}
        self._count = 0

    def __len__(self):
        return len(self._items)

    def __contains__(self, key):
        return key in self._pos

    def push(self, key, priority):
        if key in self._pos:
            raise KeyError("already in the heap: %r" % (key,))
        entry = [priority, self._count, key]
        self._count += 1
        self._items.append(entry)
        self._pos[key] = len(self._items) - 1
        self._up(len(self._items) - 1)

    def peek(self):
        """(key, priority) of the smallest entry, or None when empty."""
        if not self._items:
            return None
        priority, _, key = self._items[0]
        return key, priority

    def pop(self):
        """Remove and return (key, priority) of the smallest entry; IndexError when empty."""
        if not self._items:
            raise IndexError("pop from an empty heap")
        priority, _, key = self._remove_at(0)
        return key, priority

    def remove(self, key):
        """Remove key wherever it is; KeyError when it is not in the heap. Returns its priority."""
        index = self._pos[key]
        return self._remove_at(index)[0]

    def update(self, key, priority):
        """Give key a new priority; it keeps its insertion number for ties."""
        index = self._pos[key]
        old = self._items[index][0]
        self._items[index][0] = priority
        if priority < old:
            self._up(index)
        else:
            self._down(index)

    def priority(self, key):
        return self._items[self._pos[key]][0]

    def keys_in_order(self):
        """All keys from smallest to largest entry, without changing the heap."""
        return [entry[2] for entry in sorted(self._items)]

    def _remove_at(self, index):
        items = self._items
        entry = items[index]
        last = items.pop()
        del self._pos[entry[2]]
        if index < len(items):
            # The last entry fills the hole. It may belong lower (larger than a child) or higher
            # (smaller than the hole's parent, when the hole is in another subtree): restore both ways.
            items[index] = last
            self._pos[last[2]] = index
            self._down(index)
            self._up(self._pos[last[2]])
        return entry

    def _swap(self, i, j):
        items = self._items
        items[i], items[j] = items[j], items[i]
        self._pos[items[i][2]] = i
        self._pos[items[j][2]] = j

    def _up(self, index):
        items = self._items
        while index > 0:
            parent = (index - 1) // 2
            if items[parent] <= items[index]:
                break
            self._swap(parent, index)
            index = parent

    def _down(self, index):
        items = self._items
        size = len(items)
        while True:
            left = 2 * index + 1
            if left >= size:
                return
            child = left
            if left + 1 < size and items[left + 1] < items[left]:
                child = left + 1
            if items[index] <= items[child]:
                return
            self._swap(index, child)
            index = child
