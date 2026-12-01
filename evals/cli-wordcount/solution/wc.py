"""Count the whitespace-separated words in a file or standard input."""

import sys


def count(text: str) -> int:
    return len(text.split())


def main(argv: list[str]) -> int:
    if len(argv) > 1:
        print("usage: wc.py [PATH]", file=sys.stderr)
        return 2
    if argv:
        try:
            with open(argv[0], encoding="utf-8") as handle:
                text = handle.read()
        except FileNotFoundError:
            print(f"error: {argv[0]}: no such file", file=sys.stderr)
            return 2
    else:
        text = sys.stdin.read()
    print(count(text))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
