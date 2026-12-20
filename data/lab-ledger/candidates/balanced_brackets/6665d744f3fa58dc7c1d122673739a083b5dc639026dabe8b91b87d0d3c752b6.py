def balanced_brackets(values):
    """Codes 1='(' 2=')' 3='[' 4=']': return 1 if the sequence is balanced and properly nested, else 0; any other code makes it unbalanced."""
    stack = []
    for v in values:
        if v == 1:
            stack.append(2)
        elif v == 3:
            stack.append(4)
        elif not stack or stack.pop() != v:
            return 0
    return 1 if not stack else 0
