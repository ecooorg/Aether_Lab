def balanced_brackets(values):
    """Codes 1='(' 2=')' 3='[' 4=']': return 1 if the sequence is balanced and properly nested, else 0; any other code makes it unbalanced."""
    stack = []
    for code in values:
        if code == 1:
            stack.append(2)
        elif code == 3:
            stack.append(4)
        elif code == 2 or code == 4:
            if not stack:
                return 0
            if stack.pop() != code:
                return 0
        else:
            return 0
    return 0 if stack else 1
