def kth_distinct_l1(values):
    """The 2-th smallest distinct value; 0 if there are fewer than 2 distinct values."""
    unique_values = []
    for x in values:
        exists = False
        for y in unique_values:
            if x == y:
                exists = True
                break
        if not exists:
            unique_values.append(x)
    
    if len(unique_values) < 2:
        return 0
    
    unique_values.sort()
    return unique_values[1]
