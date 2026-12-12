/* Directly probe checked intermediates unreachable with valid input bounds. */
#define main verifier_main
#include "verify.c"
#undef main

static bool refuses(unsigned i)
{
    if (setjmp(invalid))
        return true;
    switch (i) {
    case 0: (void)product(limit, 2); break;
    case 1: (void)product(-limit, 2); break;
    case 2: (void)sum(limit, 1); break;
    case 3: (void)sum(-limit, -1); break;  /* exclude the asymmetric minimum */
    case 4: (void)divide(integer(1), integer(0)); break;
    case 5: (void)mul((Q){1, limit}, (Q){1, 2}); break;
    case 6: (void)add((Q){limit, 3}, (Q){1, 2}); break;
    case 7: (void)sq(integer(limit)); break;
    }
    return false;
}

int main(void)
{
    for (unsigned i = 0; i < 8; ++i)
        if (!refuses(i))
            return 1;
    /* Cross multiplication here would overflow. */
    Q a = {limit, limit-1}, b = {limit-1, limit};
    Q one = mul(a, b);
    if (one.n != 1 || one.d != 1 || cmp(a, b) <= 0 || cmp(b, a) >= 0)
        return 1;
    return 0;
}
