def longest_increasing_run(values):
    """Length of the longest strictly increasing contiguous run; 0 for an empty list."""
    if not values:
        return 0
    runs = [1]
    for i in range(1, len(values)):
        runs.append(runs[-1] + 1 if values[i] > values[i - 1] else 1)
    return max(runs)
