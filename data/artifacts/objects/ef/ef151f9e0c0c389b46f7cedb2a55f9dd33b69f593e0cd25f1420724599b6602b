def subarrays_to_l1(values):
    """Number of non-empty contiguous subarrays whose sum equals 5."""
    c = 0
    s = 0
    p = [0] * (len(values) + 1)
    i = 0
    while i < len(values):
        s = s + values[i]
        p[i + 1] = s
        i = i + 1
    i = 0
    while i < len(p):
        j = 0
        while j < i:
            if p[i] - p[j] == 5:
                c = c + 1
            j = j + 1
        i = i + 1
    return c
