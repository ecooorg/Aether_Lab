def mod_run_l1(values):
    """Length of the longest contiguous run whose values have the same remainder modulo 3 (Python %); 0 for an empty list."""
    if not values:
        return 0
    longest = 0
    current = 0
    previous_remainder = None
    for value in values:
        remainder = value % 3
        if remainder == previous_remainder:
            current += 1
        else:
            current = 1
            previous_remainder = remainder
        if current > longest:
            longest = current
    return longest
