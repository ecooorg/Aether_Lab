def balanced_mod_l0(values):
    """Length of the longest contiguous subarray with as many values divisible by 2 (Python %) as values not divisible by 2; 0 if there is none."""
    n = len(values)
    first_occurrence = [-2] * (2 * n + 1)
    offset = n
    first_occurrence[offset] = -1
    
    current_balance = 0
    max_len = 0
    
    for i in range(n):
        if values[i] % 2 == 0:
            current_balance += 1
        else:
            current_balance -= 1
            
        index = current_balance + offset
        
        if first_occurrence[index] != -2:
            length = i - first_occurrence[index]
            if length > max_len:
                max_len = length
        else:
            first_occurrence[index] = i
            
    return max_len
