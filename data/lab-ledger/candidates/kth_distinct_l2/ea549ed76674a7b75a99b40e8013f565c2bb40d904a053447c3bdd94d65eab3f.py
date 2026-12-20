def kth_distinct_l2(values):
    """The 3-th smallest distinct value; 0 if there are fewer than 3 distinct values."""
    unique_items = []
    for x in values:
        if x not in unique_items:
            unique_items.append(x)
    if len(unique_items) < 3:
        return 0
    unique_items.sort()
    return unique_items[2]
