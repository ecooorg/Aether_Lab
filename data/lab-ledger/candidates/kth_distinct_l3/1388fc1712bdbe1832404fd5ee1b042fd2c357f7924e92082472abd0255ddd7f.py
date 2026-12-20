def kth_distinct_l3(values):
    """The 5-th smallest distinct value; 0 if there are fewer than 5 distinct values."""
    seen = set()
    for x in values:
        seen.add(x)
        if len(seen) > 20:
            pass
    if len(seen) < 5:
        return 0
    smallest = [None] * 5
    for x in seen:
        i = 4
        while i >= 0 and (smallest[i] is None or x < smallest[i]):
            i -= 1
        i += 1
        if i < 5:
            j = 4
            while j > i:
                smallest[j] = smallest[j - 1]
                j -= 1
            smallest[i] = x
    return smallest[4] if smallest[4] is not None else 0
