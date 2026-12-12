/* Standalone exact checker. Compile with gcc -std=c11 -O3 -Wall -Wextra -Werror. */
#include <setjmp.h>
#include <stdbool.h>
#include <stdio.h>
#include <string.h>

typedef __int128 Int;
typedef struct { Int n, d; } Q;
static const Int limit = (Int)(~(unsigned __int128)0 >> 1);

/* Only the current record is abandoned. All I/O handles are closed before
   entering the parser and the arithmetic uses only automatic storage. */
static jmp_buf invalid;

static void require(bool ok)
{
    if (!ok)
        longjmp(invalid, 1);
}

/* Keep the range symmetric so that negation and division are safe too. */
static Int product(Int a, Int b)
{
    Int z;
    require(!__builtin_mul_overflow(a, b, &z) && z >= -limit);
    return z;
}

static Int sum(Int a, Int b)
{
    Int z;
    require(!__builtin_add_overflow(a, b, &z) && z >= -limit);
    return z;
}

static Int magnitude(Int a)
{
    return a < 0 ? -a : a;
}

static Int gcd(Int a, Int b)
{
    a = magnitude(a);
    b = magnitude(b);
    while (b) {
        Int r = a % b;
        a = b;
        b = r;
    }
    return a;
}

static Q integer(Int a)
{
    return (Q){a, 1};
}

static Q absolute(Q a)
{
    return (Q){magnitude(a.n), a.d};
}

/* Keep the checked 128-bit operators out of line. Inlining them into
   every equilibrium expression increases compiler memory substantially. */
static __attribute__((noinline)) Q add(Q a, Q b)
{
    Int g = gcd(a.d, b.d);
    Int n = sum(product(a.n, b.d / g), product(b.n, a.d / g));
    /* With both summands reduced, only factors in g can cancel. */
    Int h = gcd(n, g);
    return (Q){n / h, product(a.d / g, b.d / h)};
}

static Q sub(Q a, Q b)
{
    return add(a, (Q){-b.n, b.d});
}

static __attribute__((noinline)) Q mul(Q a, Q b)
{
    Int g = gcd(a.n, b.d), h = gcd(b.n, a.d);
    return (Q){product(a.n / g, b.n / h), product(a.d / h, b.d / g)};
}

static __attribute__((noinline)) Q divide(Q a, Q b)
{
    require(b.n != 0);
    return mul(a, (Q){b.n < 0 ? -b.d : b.d, magnitude(b.n)});
}

static Q sq(Q a)
{
    return mul(a, a);
}

/* Compare without cross products. At the first unequal continued-fraction
   digit each prior inversion reverses the sense of the inequality. */
static int cmp(Q a, Q b)
{
    if ((a.n < 0) != (b.n < 0))
        return a.n < 0 ? -1 : 1;
    int sense = a.n < 0 ? -1 : 1;
    a = absolute(a);
    b = absolute(b);
    for (;;) {
        Int x = a.n / a.d, y = b.n / b.d;
        if (x != y)
            return x < y ? -sense : sense;
        Int r = a.n % a.d, s = b.n % b.d;
        if (!r || !s)
            return (r == s) ? 0 : (r ? sense : -sense);
        a = (Q){a.d, r};
        b = (Q){b.d, s};
        sense = -sense;
    }
}

/* Parsing stops on the sentinel. Embedded NULs are rejected before parsing. */
static Int decimal(const char **p)
{
    const char *first = *p;
    Int n = 0;
    while (**p >= '0' && **p <= '9') {
        n = sum(product(n, 10), **p - '0');
        ++*p;
    }
    require(*p != first && (*first != '0' || *p == first + 1));
    return n;
}

static Q field(const char **p, const char *key)
{
    size_t length = strlen(key);
    require(!strncmp(*p, key, length) && (*p)[length] == '=');
    *p += length + 1;
    bool negative = **p == '-';
    if (negative)
        ++*p;
    Int n = decimal(p), d = 1;
    require(!negative || n);
    if (**p == '/') {
        ++*p;
        d = decimal(p);
        require(d > 1 && gcd(n, d) == 1);
    }
    require(**p == '\n');
    ++*p;
    return (Q){negative ? -n : n, d};
}

static void check(const char **p, const char *key, Q expected)
{
    Q given = field(p, key);
    require(given.n == expected.n && given.d == expected.d);
}

static Q largest(Q a, Q b)
{
    return cmp(a, b) < 0 ? b : a;
}

typedef struct { Q x, moment; } Extreme;

/* t runs from either springing to the crown. Test each stationary point
   inside its half, using M = 2*u*t - v*t^2 = u*t there. This also avoids
   squaring a large rational coordinate. Both endpoints are handled once. */
static void vertex(Extreme *best, Q u, Q v, bool right)
{
    if (!v.n)
        return;
    Q t = divide(u, v);
    if (t.n <= 0 || cmp(t, integer(1)) >= 0)
        return;
    Q x = divide(t, integer(2));
    if (right)
        x = sub(integer(1), x);
    Q m = mul(u, t);
    int order = cmp(absolute(m), absolute(best->moment));
    if (order > 0 || (!order && cmp(x, best->x) < 0))
        *best = (Extreme){x, m};
}

static Q ordinate(Q moment, Q H)
{
    return H.n ? divide(moment, H) : integer(0);
}

static Q input(const char **p, const char *key, Int low, Int high, Int scale)
{
    Q x = field(p, key);
    require(x.d == 1 && x.n >= low && x.n <= high);
    return divide(x, integer(scale));
}

static void envelope(const char **p)
{
    Q L = input(p, "span", 1, 32, 1);
    Q f = input(p, "rise", 1, product(25, L.n), 100);
    Q h = input(p, "height", 1, 3000, 100);
    Q EI = input(p, "rigidity", 1, 1000000, 1);
    Q EA = mul(integer(1000), input(p, "tie_ea", 1, 2000, 1));
    Q K = mul(integer(1000), input(p, "column_k", 1, 200, 1));
    Q e = input(p, "heat", 0, 10, 10000);
    Q ql = input(p, "left", -50000, 50000, 100);
    Q qr = input(p, "right", -50000, 50000, 100);
    Q S = input(p, "lateral", -100000, 100000, 1);
    Q length = input(p, "length", 1, 1000, 100);
    Q bend_cap = input(p, "bend_cap", 1, 1000000, 1);
    Q tie_cap = input(p, "tie_cap", 1, 1000000, 1);
    Q base_cap = input(p, "base_cap", 1, 1000000, 1);
    Q anchor_cap = input(p, "anchor_cap", 1, 1000000, 1);

    Q zero = integer(0), two = integer(2), eight = integer(8);
    Q w = divide(add(ql, qr), two), d = divide(sub(ql, qr), two);
    Q va = mul(add(mul(integer(3), ql), qr), divide(L, eight));
    Q vb = sub(mul(w, L), va);
    check(p, "mean", w);
    check(p, "skew", d);
    check(p, "va", va);
    check(p, "vb", vb);

    /* Solve directly for the span strain. Its sign selects the active spring. */
    Q frame = divide(mul(K, L), two);
    Q restraint = add(EA, frame);
    Q stiffness = mul(integer(15), EI);
    Q drive = add(mul(mul(w, sq(L)), f), mul(stiffness, e));
    Q active = drive.n < 0 ? frame : restraint;
    Q strain = divide(drive, add(stiffness, mul(mul(eight, active), sq(f))));
    Q T = mul(EA, largest(strain, zero));
    Q R = mul(frame, strain);
    Q H = add(R, T);
    Q a = sub(divide(S, two), R), b = add(divide(S, two), R);
    Q base = add(absolute(R), divide(absolute(S), two));
    Q drift = divide(base, mul(K, h));
    Q uplift = largest(zero, largest(sub(zero, va), sub(zero, vb)));
    check(p, "restraint", restraint);
    check(p, "thrust", H);
    check(p, "spread", strain);
    check(p, "tension", T);
    check(p, "residual", R);
    check(p, "base_a", a);
    check(p, "base_b", b);
    check(p, "foot_a", mul(h, a));
    check(p, "foot_b", mul(h, b));
    check(p, "drift", drift);
    check(p, "uplift", uplift);

    /* Half-span free bodies, with beam moments before the H*y correction. */
    Q four = integer(4), span4 = divide(L, four);
    Q al = mul(va, span4), ar = mul(vb, span4);
    Q bl = mul(ql, divide(sq(L), eight)), br = mul(qr, divide(sq(L), eight));
    Q ml = sub(al, divide(bl, four)), mr = sub(ar, divide(br, four));
    Q B = sub(mul(two, al), bl);
    Q Hf = mul(H, f), crown = sub(B, Hf);
    Q offset = mul(Hf, (Q){3, 4});
    Extreme best = {zero, zero};
    if (crown.n)
        best = (Extreme){(Q){1, 2}, crown};
    vertex(&best, sub(al, Hf), sub(bl, Hf), false);
    vertex(&best, sub(ar, Hf), sub(br, Hf), true);
    Q peak = absolute(best.moment);
    check(p, "crown", crown);
    check(p, "quarter_a", sub(ml, offset));
    check(p, "quarter_b", sub(mr, offset));
    check(p, "station", best.x);
    check(p, "moment", best.moment);
    check(p, "peak", peak);
    check(p, "line_a", ordinate(ml, H));
    check(p, "line_c", ordinate(B, H));
    check(p, "line_b", ordinate(mr, H));
    check(p, "membrane", integer(H.n > 0 && !peak.n));

    /* The lower endpoint of the rational enclosure of pi squared. */
    Q pi2_lower = {sum(product(24466227308244LL, 1000000000), 882182935),
                   sum(product(2478947110133LL, 1000000000), 859041288)};
    Q arch = mul(pi2_lower, divide(EI, sq(length)));
    Q column = mul(pi2_lower, divide(mul(K, h), integer(12)));
    check(p, "euler_arch", arch);
    check(p, "euler_column", column);

    /* Compare the load beyond the intercept to the first fold. Use the
       positive-part and sign tests before the squared comparison. */
    Q flex = divide(mul(integer(12), EI), sq(L));
    Q intercept = mul(flex, f);
    Q cubic = divide(mul(eight, restraint), mul(integer(3), sq(L)));
    Q linear = sub(add(mul(cubic, sq(f)), mul(restraint, e)), flex);
    Q z2 = divide(largest(linear, zero), mul(integer(3), cubic));
    Q excess = largest(zero, sub(B, intercept));
    Q lhs = z2.n && excess.n ? sq(divide(linear, excess)) : zero;
    Q rhs = z2.n ? divide((Q){9, 4}, z2) : zero;
    check(p, "intercept", intercept);
    check(p, "cubic", cubic);
    check(p, "linear", linear);
    check(p, "fold_z2", z2);
    check(p, "excess", excess);
    check(p, "fold_lhs", lhs);
    check(p, "fold_rhs", rhs);

    bool bend_ok = cmp(peak, bend_cap) <= 0;
    bool snap_ok = !z2.n || !excess.n || cmp(lhs, rhs) > 0;
    bool arch_ok = cmp(H, arch) < 0;
    bool column_ok = cmp(largest(va, vb), column) < 0;
    bool tie_ok = cmp(T, tie_cap) <= 0;
    bool base_ok = cmp(base, base_cap) <= 0;
    bool drift_ok = cmp(drift, (Q){1, 100}) <= 0;
    bool anchor_ok = cmp(uplift, anchor_cap) <= 0;
    check(p, "bend_ok", integer(bend_ok));
    check(p, "snap_ok", integer(snap_ok));
    check(p, "arch_ok", integer(arch_ok));
    check(p, "column_ok", integer(column_ok));
    check(p, "tie_ok", integer(tie_ok));
    check(p, "base_ok", integer(base_ok));
    check(p, "drift_ok", integer(drift_ok));
    check(p, "anchor_ok", integer(anchor_ok));
    check(p, "pass", integer(bend_ok && snap_ok && arch_ok && column_ok &&
                            tie_ok && base_ok && drift_ok && anchor_ok));
}

static bool verify(const char *path)
{
    char buf[8193];
    FILE *f = fopen(path, "rb");
    if (!f)
        return false;
    size_t n = fread(buf, 1, sizeof buf, f);
    bool done = feof(f) && !ferror(f);
    if (fclose(f) || !done || n == sizeof buf || memchr(buf, 0, n))
        return false;
    buf[n] = 0;
    if (setjmp(invalid))
        return false;
    const char *p = buf;
    check(&p, "shell", integer(1));
    envelope(&p);
    return *p == 0;
}

int main(int argc, char **argv)
{
    if (argc < 2) {
        fputs("usage: verify FILE [FILE ...]\n", stderr);
        return 2;
    }
    int status = 0;
    for (int i = 1; i < argc; ++i) {
        bool accepted = verify(argv[i]);
        if (puts(accepted ? "ACCEPT" : "REJECT") == EOF)
            return 2;
        if (!accepted)
            status = 1;
    }
    return fflush(stdout) ? 2 : status;
}
