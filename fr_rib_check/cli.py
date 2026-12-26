"""Check one saved French RIB."""

import os
import re
import sys

HELP = """fr-rib-check PATH

Check one saved French RIB.
PATH is a file path, or - to read stdin.
A passing RIB prints fr-rib-check and the 23-character electronic form.
Exit 0 is a pass or this help. Exit 1 is a rejected file. Exit 2 is a usage error.
"""
USAGE = "usage: fr-rib-check <path>\n"
COLUMNS = {letter: str(number) for number, letters in enumerate(
    ("AJ", "BKS", "CLT", "DMU", "ENV", "FOW", "GPX", "HQY", "IRZ"), 1
) for letter in letters}


def read_path(path):
    if path == "-":
        return os.read(0, 65)
    fd = os.open(path, os.O_RDONLY)
    try:
        return os.read(fd, 65)
    finally:
        os.close(fd)


def verdict(data):
    if len(data) > 64:
        return "error too-large"
    if data.endswith(b"\n"):
        data = data[:-1]
    if any(not (48 <= c <= 57 or 65 <= c <= 90 or c in b" .-") for c in data):
        return "error bad-char"
    text = data.decode("ascii")
    if any(c in text for c in " .-"):
        if text[0] in " .-" or text[-1] in " .-":
            return "error bad-shape"
        fields = re.split(r"[ .-]+", text)
        if len(fields) != 4:
            return "error bad-shape"
    else:
        if len(text) != 23:
            return "error bad-length"
        fields = [text[:5], text[5:10], text[10:21], text[21:]]
    widths = (5, 5, 11, 2)
    if any(len(field) > width for field, width in zip(fields, widths)):
        return "error bad-length"
    bank, branch, account, key = [field.zfill(width) for field, width in zip(fields, widths)]
    for field, code in ((bank, "bad-bank"), (branch, "bad-branch"), (key, "bad-key")):
        if not field.isdigit():
            return "error " + code
    electronic = bank + branch + account + key
    digits = "".join(COLUMNS.get(c, c) for c in electronic)
    if int(digits) % 97:
        return "error bad-check"
    return "fr-rib-check " + electronic


def main(argv=None, reader=read_path):
    if argv is None:
        argv = sys.argv[1:]
    if len(argv) != 1:
        sys.stderr.write(USAGE)
        return 2
    path = argv[0]
    if path in ("-h", "--help"):
        sys.stdout.write(HELP)
        return 0
    if not path or (path.startswith("-") and path != "-") or "\n" in path:
        sys.stderr.write(USAGE)
        return 2
    try:
        data = reader(path)
    except OSError:
        result = "error unreadable"
    else:
        result = verdict(data)
    print(result)
    return 1 if result.startswith("error ") else 0


if __name__ == "__main__":
    sys.exit(main())
