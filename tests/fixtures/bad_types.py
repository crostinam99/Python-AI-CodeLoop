def add(a: int, b: int) -> int:
    return a + b

result: int = add("hello", "world")  # type mismatch

def missing_hints(x, y):
    return x + y