# no __init__.py here, simulating missing package metadata
from pkg.utils import helper

class A:
    def m(self, a):
        return helper(a)
