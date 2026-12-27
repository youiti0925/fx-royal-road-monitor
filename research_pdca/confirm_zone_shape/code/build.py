"""python -B build.py {old|new} : world + signal lists (confirm_line_shape/code/period.build, unchanged), cached in /dev/shm/confirm_zs."""
import sys
from common import P
P.build(sys.argv[1], "small")
