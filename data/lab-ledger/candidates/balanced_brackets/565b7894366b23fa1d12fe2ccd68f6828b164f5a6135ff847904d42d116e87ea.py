def balanced_brackets(values):
    """Codes 1='(' 2=')' 3='[' 4=']': return 1 if the sequence is balanced and properly nested, else 0; any other code makes it unbalanced."""
    stack = []
    for v in values:
        if v == 1:
            stack.append(2)
        elif v == 3:
            stack.append(4)
        elif v == 2 or v == 4:
            if len(stack) == 0 or stack.pop() != v:
                return 0
        else:
            return 0
    return 1 if len(stack) == 0 else 0
