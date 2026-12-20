def drops_by_l1(values):
    """Number of index pairs i < j with values[i] - values[j] >= 3."""
    sorted_seen = []
    count = 0
    for x in values:
        low = 0
        high = len(sorted_seen)
        while low < high:
            mid = (low + high) // 2
            if sorted_seen[mid] >= x + 3:
                low = mid + 1
            else:
                high = mid
        count += low
        
        ins_low = 0
        ins_high = len(sorted_seen)
        while ins_low < ins_high:
            mid = (ins_low + ins_high) // 2
            if sorted_seen[mid] >= x:
                ins_low = mid + 1
            else:
                ins_high = mid
        sorted_seen.append(0)
        i = len(sorted_seen) - 1
        while i > ins_low:
            sorted_seen[i] = sorted_seen[i - 1]
            i -= 1
        sorted_seen[ins_low] = x
    return count
