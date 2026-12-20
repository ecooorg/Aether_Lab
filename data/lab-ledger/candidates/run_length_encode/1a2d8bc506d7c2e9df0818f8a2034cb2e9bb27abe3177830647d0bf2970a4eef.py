def run_length_encode(values):
    """Run-length encoding as a flat list [value, count, value, count, ...]."""
    result = []
    i = 0
    while i < len(values):
        val = values[i]
        count = 0
        while i < len(values) and values[i] == val:
            count += 1
            i += 1
        result.append(val)
        result.append(count)
    return result
