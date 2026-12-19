def max_subarray_sum(values):
    """Largest sum of a non-empty contiguous slice; 0 for an empty list."""
    if not values:
        return 0
    stack = [0]
    for x in values:
        stack.append(stack[-1] + x)
    min_seen = stack[0]
    best = stack[1] - min_seen
    for s in stack[1:]:
        if s - min_seen > best:
            best = s - min_seen
        if s < min_seen:
            min_seen = s
    return best
