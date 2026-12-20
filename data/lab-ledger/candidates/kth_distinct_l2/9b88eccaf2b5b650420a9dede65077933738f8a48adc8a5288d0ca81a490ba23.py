def kth_distinct_l2(values):
    """The 3-th smallest distinct value; 0 if there are fewer than 3 distinct values."""
    unique_elements = []
    for x in values:
        found = False
        for u in unique_elements:
            if x == u:
                found = True
        if not found:
            unique_elements.append(x)
    if len(unique_elements) < 3:
        return 0
    unique_elements.sort()
    return unique_elements[2]
