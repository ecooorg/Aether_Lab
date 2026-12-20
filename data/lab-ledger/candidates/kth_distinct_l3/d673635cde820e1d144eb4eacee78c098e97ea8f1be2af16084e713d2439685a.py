def kth_distinct_l3(values):
    """The 5-th smallest distinct value; 0 if there are fewer than 5 distinct values."""
    seen = set()
    for x in sorted(values):
        if x not in seen:
            seen.add(x)
            if len(seen) == 5:
                return x
    return 0
