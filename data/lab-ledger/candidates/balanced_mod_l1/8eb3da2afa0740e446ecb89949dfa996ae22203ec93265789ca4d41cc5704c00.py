def balanced_mod_l1(values):
    """Length of the longest contiguous subarray with as many values divisible by 3 (Python %) as values not divisible by 3; 0 if there is none."""
    diff_map_keys = [0]
    diff_map_vals = [-1]
    max_len = 0
    current_diff = 0
    for i, x in enumerate(values):
        if x % 3 == 0:
            current_diff += 1
        else:
            current_diff -= 1
        
        found = False
        j = 0
        while j < len(diff_map_keys):
            if diff_map_keys[j] == current_diff:
                length = i - diff_map_vals[j]
                if length > max_len:
                    max_len = length
                found = True
                j = len(diff_map_keys)
            j += 1
            
        if not found:
            diff_map_keys.append(current_diff)
            diff_map_vals.append(i)
            
    return max_len
