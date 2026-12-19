def balanced_brackets(values):
    """Codes 1='(' 2=')' 3='[' 4=']': return 1 if the sequence is balanced and properly nested, else 0; any other code makes it unbalanced."""
    s = []
    for x in values:
        if x == 1:
            s.append(2)
        elif x == 3:
            s.append(4)
        elif x == 2 or x == 4:
            if not s or s.pop() != x:
                return 0
        else:
            return 0
    return 0 if s else 1
