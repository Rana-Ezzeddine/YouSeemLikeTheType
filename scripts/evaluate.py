import sys

from cultureshift.cli import main


if __name__ == "__main__":
    sys.argv.insert(1, "evaluate")
    main()
