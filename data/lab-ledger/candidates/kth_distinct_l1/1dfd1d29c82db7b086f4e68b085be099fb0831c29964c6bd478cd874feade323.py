def kth_distinct_l1(values):
    """The 2-th smallest distinct value; 0 if there are fewer than 2 distinct values."""
    seen = []
    for item in values:
        if item not in seen:
            seen.append(item)
    
    first_min = None
    second_min = None
    for item in seen:
        if first_min is None or item < first_min:
            second_min = first_min
            first_min = item
        elif (second_min is None or item < second_min) and item != first_min:
            second_min = item
            
    if second_min is not None:
        return second_min
    return 0
