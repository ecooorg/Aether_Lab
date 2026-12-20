def run_length_encode(values):
    """Run-length encoding as a flat list [value, count, value, count, ...]."""
    if not values:
        return []
    result = []
    i = 0
    n = len(values)
    while i < n:
        val = values[i]
        j = i
        while j < n and values[j] == val:
            j += 1
        result.append(val)
        result.append(j - i)
        i = j
    return result
