def foo(x):
    y = bar(x)
    return y


def bar(v):
    return v * 2


class C:
    def m(self, z):
        return bar(z)
