"""Group consecutive same-color pencil paths without reordering or splitting them."""


def batches(strokes):
    current = []
    color = None
    size = 0
    for c, path in strokes:
        if current and (color != c or len(current) >= 22 or len(path) + size > 760):
            yield color, current
            current = []
            size = 0
        color = c
        current.append(path)
        size += len(path)
    if current:
        yield color, current
