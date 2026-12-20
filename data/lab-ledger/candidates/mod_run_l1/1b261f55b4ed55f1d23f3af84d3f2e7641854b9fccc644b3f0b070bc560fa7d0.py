def mod_run_l1(values):
    """Length of the longest contiguous run whose values have the same remainder modulo 3 (Python %); 0 for an empty list."""
    if not values:
        return 0
    max_count = 0
    current_count = 0
    last_remainder = -1
    for x in values:
        remainder = x % 3
        if remainder == last_remainder:
            current_count += 1
        else:
            current_count = 1
            last_remainder = remainder
        if current_count > max_count:
            max_count = current_count
    return max_count
