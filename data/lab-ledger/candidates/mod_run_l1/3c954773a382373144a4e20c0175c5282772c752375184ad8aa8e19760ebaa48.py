def mod_run_l1(values):
    """Length of the longest contiguous run whose values have the same remainder modulo 3 (Python %); 0 for an empty list."""
    if not values:
        return 0
    longest = 1
    current = 1
    previous = values[0] % 3
    for index in range(1, len(values)):
        remainder = values[index] % 3
        if remainder == previous:
            current += 1
        else:
            current = 1
            previous = remainder
        if current > longest:
            longest = current
    return longest
