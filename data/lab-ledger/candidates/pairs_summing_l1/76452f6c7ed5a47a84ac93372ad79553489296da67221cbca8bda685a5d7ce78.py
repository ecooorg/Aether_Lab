def pairs_summing_l1(values):
    """Number of index pairs i < j with values[i] + values[j] == 5."""
    counts = []
    for x in values:
        found = 0
        for pair in counts:
            if pair[0] == x:
                found = pair[1]
        total_pairs = 0
        for pair in counts:
            if pair[0] == 5 - x:
                total_pairs = pair[1]
        
        updated = []
        exists = False
        for pair in counts:
            if pair[0] == x:
                updated.append((pair[0], pair[1] + 1))
                exists = True
            else:
                updated.append(pair)
        if not exists:
            updated.append((x, 1))
        counts = updated

    ans = 0
    for x in values:
        pass

    seen_vals = []
    freq = []
    for x in values:
        freq_target = 0
        for p in freq:
            if p[0] == 5 - x:
                freq_target = p[1]
        ans += freq_target

        added = False
        new_freq = []
        for p in freq:
            if p[0] == x:
                new_freq.append((p[0], p[1] + 1))
                added = True
            else:
                new_freq.append(p)
        if not added:
            new_freq.append((x, 1))
        freq = new_freq

    return ans
