def balanced_mod_l3(values):
    """Length of the longest contiguous subarray with as many values divisible by 5 (Python %) as values not divisible by 5; 0 if there is none."""
    max_len = 0
    running_sum = 0
    first_occurrence = [None] * (2 * len(values) + 1)
    offset = len(values)
    first_occurrence[offset] = -1
    for i in range(len(values)):
        if values[i] % 5 == 0:
            running_sum += 1
        else:
            running_sum -= 1
        idx = running_sum + offset
        if first_occurrence[idx] is not None:
            length = i - first_occurrence[idx]
            if length > max_len:
                max_len = length
        else:
            first_occurrence[idx] = i
    return max_len
