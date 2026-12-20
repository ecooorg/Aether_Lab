def kth_distinct_l2(values):
    """The 3-th smallest distinct value; 0 if there are fewer than 3 distinct values."""
    s = set(values)
    if len(s) < 3:
        return 0
    ans = 0
    for i in range(3):
        ans = min(s)
        s.discard(ans)
    return ans
