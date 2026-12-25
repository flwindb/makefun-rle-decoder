"""Differential tests for main.py against a naive reference decoder."""
import io
import random
import sys
import types

code = open("main.py", "rb").read()
compiled = compile(code, "main.py", "exec")


def run(inp: bytes) -> bytes:
    old_in, old_out = sys.stdin, sys.stdout
    outbuf = io.BytesIO()
    sys.stdin = types.SimpleNamespace(buffer=io.BytesIO(inp))
    sys.stdout = types.SimpleNamespace(buffer=outbuf)
    try:
        exec(compiled, {"__name__": "__main__"})
    except SystemExit:
        pass
    finally:
        sys.stdin, sys.stdout = old_in, old_out
    return outbuf.getvalue()


def naive(s: str) -> bytes:
    out = []
    i = 0
    while i < len(s):
        c = s[i]
        i += 1
        n = 0
        while i < len(s) and s[i].isdigit():
            n = n * 10 + int(s[i])
            i += 1
        out.append(c * n)
    return "".join(out).encode()


def check(cases):
    for s in cases:
        want = naive(s)
        for suffix in (b"", b"\n", b"\r\n"):
            got = run(s.encode() + suffix)
            assert got == want, (s, suffix, got[:80], want[:80])


def main():
    random.seed(20261225)
    cases = ["", "a0", "a00", "a01", "a001b002", "a000128", "z9",
             "a10b1", "a1b10", "a128b1c1", "a127b128c129", "a3b2c1"]
    for cnt in [0, 1, 2, 3, 9, 10, 63, 64, 65, 99, 100, 127, 128, 129, 255, 256, 1000]:
        cases.append(f"a{cnt}")
        cases.append(f"a{cnt}b1c2")
        cases.append(f"b1c2a{cnt}")
        cases.append("a1" * 50 + f"z{cnt}" + "b1" * 50)
    for n in [1, 2, 10, 63, 64, 65, 100, 1000, 5000]:
        cases.append("a1" * n)
        cases.append("".join(chr(97 + i % 26) + "1" for i in range(n)))
        for k in "023456789":
            cases.append("".join(chr(97 + i % 26) + k for i in range(n)))
        cases.append("".join(chr(97 + random.randrange(26)) + str(random.randint(0, 9))
                             for _ in range(n)))
    for _ in range(2000):
        pairs = random.choice([1, 2, 3, 5, 10, 50, 63, 64, 65, 100, 300, 1000])
        parts = []
        for _ in range(pairs):
            c = chr(97 + random.randrange(26))
            r = random.random()
            if r < 0.5:
                cnt = random.randint(0, 9)
            elif r < 0.75:
                cnt = random.randint(10, 99)
            elif r < 0.9:
                cnt = random.choice([126, 127, 128, 129, 130, 255, 256])
            else:
                cnt = random.randint(100, 5000)
            parts.append(c + str(cnt))
        cases.append("".join(parts))
    check(cases)
    print(f"all ok: {len(cases)} cases x3 line endings")


if __name__ == "__main__":
    main()
