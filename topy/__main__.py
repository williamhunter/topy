"""
Solve a problem from the command line: python -m topy <filename>.tpd
"""

from argparse import ArgumentParser
from os.path import isfile

import topy


def main():
    parser = ArgumentParser(prog='python -m topy', description='Solve a topology optimization problem. '
                            'The results are saved in a folder named "iterations".')
    parser.add_argument('filename', help='the ToPy problem definition file, for example my_beam.tpd')
    filename = parser.parse_args().filename
    if not isfile(filename):
        parser.error("can't find the file '%s', are you in the correct folder?" % filename)
    t = topy.Topology()
    t.load_tpd_file(filename)
    t.set_top_params()
    topy.optimise(t)


if __name__ == '__main__':
    main()
