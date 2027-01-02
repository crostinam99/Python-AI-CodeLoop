import os
import sys
import unused_module  # F401

def bad_function():
    x = 1
    if x == 1:
        if x > 0:
            return True
        else:
            return False
    else:
        return False

undefined_variable  # F821