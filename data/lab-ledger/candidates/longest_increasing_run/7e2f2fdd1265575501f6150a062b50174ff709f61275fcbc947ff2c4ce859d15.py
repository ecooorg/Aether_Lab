def longest_increasing_run(values):
    """Length of the longest strictly increasing contiguous run; 0 for an empty list."""
    if not values:
        return 0
    runs = []
    current = 1
    for index in range(len(values) - 1):
        if values[index + 1] > values[index]:
            current += 1
        else:
            runs.append(current)
            current = 1
    runs.append(current)
    return max(runs)
