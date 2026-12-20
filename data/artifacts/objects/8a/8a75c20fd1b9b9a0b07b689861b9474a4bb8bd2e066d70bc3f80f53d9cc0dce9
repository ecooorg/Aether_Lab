def distinct_windows_l3(values):
    """Number of runs of 6 consecutive values that are all different; 0 if the list has fewer than 6 values."""
    if len(values) < 6:
        return 0
    total = 0
    for i in range(len(values) - 5):
        chunk = values[i:i + 6]
        seen = []
        is_distinct = True
        for x in chunk:
            if x in seen:
                is_distinct = False
                break
            seen.append(x)
        if is_distinct:
            total += 1
    return total
