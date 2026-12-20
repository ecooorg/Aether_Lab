def balanced_mod_l1(values):
    """Length of the longest contiguous subarray with as many values divisible by 3 (Python %) as values not divisible by 3; 0 if there is none."""
    seen = []
    seen.append(0)
    seen_indices = []
    seen_indices.append(-1)
    max_len = 0
    curr = 0
    for i, x in enumerate(values):
        if x % 3 == 0:
            curr = curr + 1
        else:
            curr = curr - 1
        
        idx = 0
        found = 0
        while idx < len(seen):
            if seen[idx] == curr:
                length = i - seen_indices[idx]
                if length > max_len:
                    max_len = length
                found = 1
                idx = len(seen)
            idx = idx + 1
            
        if found == 0:
            seen.append(curr)
            seen_indices.append(i)
            
    return max_len
