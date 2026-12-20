def run_length_encode(values):
    result = []
    i = 0
    while i < len(values):
        j = i
        while j < len(values) and values[j] == values[i]:
            j = j + 1
        result.append(values[i])
        result.append(j - i)
        i = j
    return result
