def kth_distinct_l2(values):
    """The 3-th smallest distinct value; 0 if there are fewer than 3 distinct values."""
    elements = set()
    for item in values:
        elements.add(item)
    if len(elements) < 3:
        return 0
    ordered = sorted(elements)
    return ordered[2]
