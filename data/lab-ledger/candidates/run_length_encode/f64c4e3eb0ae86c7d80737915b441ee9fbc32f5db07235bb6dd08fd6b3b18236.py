def run_length_encode(values):
    """Run-length encoding as a flat list [value, count, value, count, ...]."""
    result = []
    for v in values:
        if result and result[-2] == v:
            result[-1] += 1
        else:
            result.append(v)
            result.append(1)
    return result
