def run_length_encode(values):
    """Run-length encoding as a flat list [value, count, value, count, ...]."""
    if not values:
        return []
    result = []
    current_val = values[0]
    current_count = 0
    for v in values:
        if v == current_val:
            current_count += 1
        else:
            result.append(current_val)
            result.append(current_count)
            current_val = v
            current_count = 1
    result.append(current_val)
    result.append(current_count)
    return result
