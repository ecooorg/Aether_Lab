def mod_run_l1(values):
    """Length of the longest contiguous run whose values have the same remainder modulo 3 (Python %); 0 for an empty list."""
    if not values:
        return 0
    max_count = 0
    current_count = 0
    previous_remainder = -1
    for value in values:
        current_remainder = value % 3
        if current_remainder == previous_remainder:
            current_count += 1
        else:
            if current_count > max_count:
                max_count = current_count
            current_count = 1
            previous_remainder = current_remainder
    if current_count > max_count:
        max_count = current_count
    return max_count
