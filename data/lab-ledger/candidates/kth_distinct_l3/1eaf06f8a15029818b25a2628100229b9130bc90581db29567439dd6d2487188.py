def kth_distinct_l3(values):
    """The 5-th smallest distinct value; 0 if there are fewer than 5 distinct values."""
    unique_set = set(values)
    if len(unique_set) < 5:
        return 0
    ordered_list = sorted(list(unique_set))
    return ordered_list[4]
