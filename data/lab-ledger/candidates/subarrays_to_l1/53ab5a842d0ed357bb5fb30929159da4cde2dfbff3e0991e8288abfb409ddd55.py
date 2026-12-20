def subarrays_to_l1(values):
    """Number of non-empty contiguous subarrays whose sum equals 5."""
    return sum(1 for i in range(len(values)) for j in range(i + 1, len(values) + 1) if sum(values[i:j]) == 5)
