import os
from math import gcd, isqrt

# Primes below 1000, grouped into chunks whose product stays under 2^62.
# One C-level gcd per chunk replaces dozens of Python trial divisions:
# a chunk whose gcd with n is 1 contains no factor of n at all.
def _chunks():
    sieve = bytearray(b"\x01") * 1000
    sieve[0:2] = b"\x00\x00"
    for i in range(2, 32):
        if sieve[i]:
            sieve[i * i :: i] = b"\x00" * len(sieve[i * i :: i])
    chunks = []
    primes = []
    product = 1
    for p in range(2, 1000):
        if sieve[p]:
            if product * p >= 1 << 62:
                chunks.append((product, primes))
                primes = []
                product = 1
            primes.append(p)
            product *= p
    chunks.append((product, primes))
    return chunks


CHUNKS = _chunks()

# Deterministic Miller-Rabin bases for every n < 2^64.
BASES = (2, 325, 9375, 28178, 450775, 9780504, 1795265022)


def is_prime(n):
    if n < 2:
        return False
    d = n - 1
    s = (d & -d).bit_length() - 1
    d >>= s
    # Bases 2, 7, 61 decide every n < 2^32; the seven decide n < 2^64.
    for a in (2, 7, 61) if n < 1 << 32 else BASES:
        a %= n
        if a == 0:
            continue
        x = pow(a, d, n)
        if x == 1 or x == n - 1:
            continue
        for _ in range(s - 1):
            x = x * x % n
            if x == n - 1:
                break
        else:
            return False
    return True


def pollard_brent(n):
    """Return a nontrivial factor of composite n (deterministic)."""
    if n % 2 == 0:
        return 2
    c = 1
    while True:
        y = 2
        r = 1
        q = 1
        g = 1
        m = 128
        while g == 1:
            x = y
            for _ in range(r):
                y = (y * y + c) % n
            k = 0
            while k < r and g == 1:
                ys = y
                for _ in range(min(m, r - k)):
                    y = (y * y + c) % n
                    diff = x - y
                    if diff:
                        q = q * diff % n
                g = gcd(q, n)
                k += m
            r <<= 1
        if g == n:
            g = 1
            while g == 1:
                ys = (ys * ys + c) % n
                g = gcd(x - ys, n)
        if g != n:
            return g
        c += 1


def factor_into(n, out):
    if n == 1:
        return
    if is_prime(n):
        out.append(n)
        return
    root = isqrt(n)
    if root * root == n:
        factor_into(root, out)
        factor_into(root, out)
        return
    d = pollard_brent(n)
    factor_into(d, out)
    factor_into(n // d, out)


def factorize(n):
    out = []
    for product, primes in CHUNKS:
        if n == 1:
            break
        if gcd(n, product) == 1:
            continue
        for p in primes:
            if p * p > n:
                break
            while n % p == 0:
                out.append(p)
                n //= p
            if n == 1:
                break
    if n > 1:
        # Trial division removed every prime below 1000, so a leftover
        # below 1009**2 has no room for two factors: it is prime.
        if n < 1009 * 1009:
            out.append(n)
        else:
            factor_into(n, out)
    out.sort()
    return out


def main():
    in_dir = os.environ.get("MAKEFUN_INPUT_DIR", "/input")
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    name = next(f for f in os.listdir(in_dir) if f.endswith(".in"))
    with open(os.path.join(in_dir, name), "rb") as fh:
        data = fh.read().split()
    numbers = [int(tok) for tok in data[1:]]
    cache = {}
    lines = []
    for x in numbers:
        line = cache.get(x)
        if line is None:
            line = " ".join(map(str, factorize(x)))
            cache[x] = line
        lines.append(line)
    os.makedirs(out_dir, exist_ok=True)
    with open(os.path.join(out_dir, name[:-3] + ".out"), "w") as fh:
        fh.write("\n".join(lines))
        fh.write("\n")


if __name__ == "__main__":
    main()
