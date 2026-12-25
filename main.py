# Fast run-length decoder: a3b2c1 -> aaabbc
# High-level directions from Dot; this code is an independent implementation.
import os
import sys

# Grader mode (per kit RULES): the single <id>.in file in MAKEFUN_INPUT_DIR
# (fallback /input) is the input, and the answer goes to <id>.out in
# MAKEFUN_OUTPUT_DIR (fallback /output) followed by one LF. With no input
# file present, keep the original stdin -> stdout behaviour byte for byte.
_in_dir = os.environ.get("MAKEFUN_INPUT_DIR", "/input")
_out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
_in_name = None
try:
    for _name in os.listdir(_in_dir):
        if _name.endswith(".in"):
            _in_name = _name
            break
except OSError:
    pass
if _in_name is None:
    data = sys.stdin.buffer.read().strip()
    out = sys.stdout.buffer
    _suffix = b""
else:
    with open(os.path.join(_in_dir, _in_name), "rb") as _f:
        data = _f.read().strip()
    os.makedirs(_out_dir, exist_ok=True)
    out = open(os.path.join(_out_dir, _in_name[:-3] + ".out"), "wb")
    _suffix = b"\n"


def parse(d):
    """Safe fallback parser for any letter/count shape."""
    res = bytearray()
    i = 0
    L = len(d)
    while i < L:
        c = d[i]
        i += 1
        n = 0
        while i < L and 48 <= d[i] <= 57:
            n = n * 10 + d[i] - 48
            i += 1
        res += bytes((c,)) * n
    return res


if not data:
    pass
elif len(data) <= 64 and b"\n" not in data and b"\r" not in data:
    # Small input: manual parse beats any table setup.
    out.write(parse(data))
elif b"\n" in data or b"\r" in data:
    # Defensive: decode each non-empty line, join with newlines.
    out.write(b"\n".join(parse(x.strip()) for x in data.splitlines() if x.strip()))
elif (len(data) % 2 == 0
      and not data[0::2].translate(None, b"abcdefghijklmnopqrstuvwxyz")
      and not data[1::2].translate(None, b"0123456789")):
    # Strict single-digit shape: even positions letters, odd positions digits.
    letters = data[0::2]
    digits = data[1::2]
    n = len(letters)
    first = digits[:1]
    if digits == b"1" * n:
        # Every count is 1: the answer is just the letter slice.
        out.write(letters)
    elif digits == first * n:
        # Every count is the same digit k: one allocation, stride writes.
        k = first[0] - 48
        if k:
            buf = bytearray(n * k)
            for off in range(k):
                buf[off::k] = letters
            out.write(buf)
    elif digits.count(49) * 4 >= n * 3:
        # Mostly ones: splice only the non-1 positions into the letter slice.
        bad = []
        for d in b"023456789":
            ch = bytes((d,))
            start = 0
            while True:
                p = digits.find(ch, start)
                if p < 0:
                    break
                bad.append((p, d - 48))
                start = p + 1
        bad.sort()
        pieces = []
        prev = 0
        for p, k in bad:
            if k == 0:
                pieces.append(letters[prev:p])
            else:
                pieces.append(letters[prev:p + 1])
                if k > 1:
                    pieces.append(bytes((letters[p],)) * (k - 1))
            prev = p + 1
        pieces.append(letters[prev:])
        out.write(b"".join(pieces))
    else:
        # General single-digit: 26x10 repeat table keyed by the raw byte pair.
        table = {(97 + i) | ((48 + k) << 8): bytes((97 + i,)) * k
                 for i in range(26) for k in range(10)}
        out.write(b"".join(map(table.__getitem__, memoryview(data).cast("H"))))
elif not data.translate(None, b"abcdefghijklmnopqrstuvwxyz0123456789"):
    # Mixed digit widths, only lowercase letters and digits present.
    letters = data.translate(None, b"0123456789")
    if len(data) > 20000 and data.count(49) * 5 >= len(letters) * 4:
        # Almost all ones with rare exceptions: splice the exceptions only.
        # re is imported lazily so common paths never pay for it.
        import re
        pieces = []
        pos = 0
        prev = 0
        ok = True
        for m in re.finditer(rb"([a-z])([0-9]{2,}|[02-9])", data):
            seg = m.start() - prev
            if seg % 2:
                ok = False
                break
            pieces.append(letters[pos:pos + seg // 2])
            pieces.append(m.group(1) * int(m.group(2)))
            pos += seg // 2 + 1
            prev = m.end()
        if ok and (len(data) - prev) % 2 == 0 and pos + (len(data) - prev) // 2 == len(letters):
            pieces.append(letters[pos:])
            out.write(b"".join(pieces))
            if _suffix:
                out.write(_suffix)
                out.close()
            sys.exit(0)
    # Split letters from counts with translate, expand in bulk, join once.
    to_space = bytes.maketrans(b"abcdefghijklmnopqrstuvwxyz", b" " * 26)
    tokens = data.translate(to_space).split()
    if len(letters) == len(tokens):
        singles = [bytes((97 + i,)) for i in range(26)]
        to_index = bytes.maketrans(b"abcdefghijklmnopqrstuvwxyz", bytes(range(26)))
        out.write(b"".join(map(bytes.__mul__,
                                map(singles.__getitem__, letters.translate(to_index)),
                                map(int, tokens))))
    else:
        out.write(parse(data))
else:
    # Anything unexpected (other characters) goes down the safe path.
    out.write(parse(data))

if _suffix:
    out.write(_suffix)
    out.close()
