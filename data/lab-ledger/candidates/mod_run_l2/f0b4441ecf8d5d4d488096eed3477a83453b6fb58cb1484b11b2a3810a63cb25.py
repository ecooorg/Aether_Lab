def mod_run_l2(values):
    """Length of the longest contiguous run whose values have the same remainder modulo 4 (Python %); 0 for an empty list."""
    if not values:
        return 0
    longest_streak = 0
    current_streak = 0
    current_remainder = None
    for value in values:
        remainder = value % 4
        if remainder == current_remainder:
            current_streak += 1
        else:
            current_streak = 1
            current_remainder = remainder
        if current_streak > longest_streak:
            longest_streak = current_streak
    return longest_streak
