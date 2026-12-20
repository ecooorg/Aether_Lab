def balanced_mod_l1(values):
    """Length of the longest contiguous subarray with as many values divisible by 3 (Python %) as values not divisible by 3; 0 if there is none."""
    keys = [0]
    vals = [-1]
    best = 0
    curr = 0
    for i, x in enumerate(values):
        if x % 3 == 0:
            curr = curr + 1
        else:
            curr = curr - 1
        idx = 0
        found = 0
        while idx < len(keys):
            if keys[idx] == curr:
                length = i - vals[idx]
                if length > best:
                    best = length
                found = 1
                idx = len(keys)
            idx = idx + 1
        if found == 0:
            keys.append(curr)
            vals.append(i)
    return best
