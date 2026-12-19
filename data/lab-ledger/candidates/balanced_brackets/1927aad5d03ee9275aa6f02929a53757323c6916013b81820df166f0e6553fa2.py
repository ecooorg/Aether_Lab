def balanced_brackets(values):
    """Codes 1='(' 2=')' 3='[' 4=']': return 1 if the sequence is balanced and properly nested, else 0; any other code makes it unbalanced."""
    stack = []
    for x in values:
        if x == 1:
            stack.append(2)
        elif x == 3:
            stack.append(4)
        elif x == 2 or x == 4:
            if not stack:
                return 0
            if stack.pop() != x:
                return 0
        else:
            return 0
    if stack:
        return 0
    return 1
