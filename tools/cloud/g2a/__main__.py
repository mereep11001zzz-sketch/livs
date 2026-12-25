"""LIVS G2a artificial fixture study. Outputs always go to a new directory."""
import argparse
from pathlib import Path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    cmd = parser.add_subparsers(dest='action', required=True)
    cal = cmd.add_parser('calibrate',help='measure the preregistered boxes and tapers')
    cal.add_argument('out',type=Path)
    args=parser.parse_args()
    if args.action=='calibrate':
        from calibrate import run
        run(args.out)


if __name__ == '__main__':
    main()
