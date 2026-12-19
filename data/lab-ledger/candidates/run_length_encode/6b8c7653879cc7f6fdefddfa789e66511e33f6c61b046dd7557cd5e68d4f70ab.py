def run_length_encode(values):
    """Run-length encoding as a flat list [value, count, value, count, ...]."""
    if not values:
        return []
    result = []
    i = 0
    while i < len(values):
        val = values[i]
        j = i
        while j < len(values) and values[j] == val:
            j += 1
        result.extend([val, j - i])
        i = j
    return result
