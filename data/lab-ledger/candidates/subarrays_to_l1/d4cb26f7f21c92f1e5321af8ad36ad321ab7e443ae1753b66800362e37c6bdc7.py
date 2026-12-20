def subarrays_to_l1(values):
    """Number of non-empty contiguous subarrays whose sum equals 5."""
    count = 0
    current_sum = 0
    prefix_counts_key = 0
    prefix_counts_val = 1
    stored_keys = [0]
    stored_vals = [1]
    
    i = 0
    while i < len(values):
        current_sum = current_sum + values[i]
        target = current_sum - 5
        
        k = 0
        found = 0
        while k < len(stored_keys):
            if stored_keys[k] == target:
                count = count + stored_vals[k]
            k = k + 1
            
        k = 0
        matched = 0
        while k < len(stored_keys):
            if stored_keys[k] == current_sum:
                stored_vals[k] = stored_vals[k] + 1
                matched = 1
            k = k + 1
            
        if matched == 0:
            stored_keys.append(current_sum)
            stored_vals.append(1)
            
        i = i + 1
    return count
