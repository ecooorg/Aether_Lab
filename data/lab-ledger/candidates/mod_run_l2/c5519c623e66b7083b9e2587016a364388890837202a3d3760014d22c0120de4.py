def mod_run_l2(values):
    """Length of the longest contiguous run whose values have the same remainder modulo 4 (Python %); 0 for an empty list."""
    if not values:
        return 0
    reminders = [v % 4 for v in values]
    runs = [1] + [int(reminders[i] == reminders[i-1]) for i in range(1, len(reminders))]
    max_len = 0
    curr_len = 0
    for r in runs:
        if r:
            curr_len += 1
        else:
            curr_len = 1
        if curr_len > max_len:
            max_len = curr_len
    return max_len
