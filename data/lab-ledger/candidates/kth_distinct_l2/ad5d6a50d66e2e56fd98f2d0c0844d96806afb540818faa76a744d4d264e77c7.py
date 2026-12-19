def kth_distinct_l2(values):
    """The 3-th smallest distinct value; 0 if there are fewer than 3 distinct values."""
    s = set()
    for x in values:
        s.add(x)
    if len(s) < 3:
        return 0
    ans = 0
    for i in range(3):
        m = min(s)
        ans = m
        s.discard(m)
    return ans
