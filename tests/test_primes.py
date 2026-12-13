import random
import unittest

import ojtool
from ojtool.prime_utils import is_prime, primes_between, random_prime, random_primes


class PrimeTest(unittest.TestCase):
    def test_is_prime(self):
        primes = [2, 3, 5, 7, 11, 97, 7919, 104729, 999983]
        for p in primes:
            self.assertTrue(is_prime(p), p)
        for n in [-1, 0, 1, 4, 9, 100, 1000001]:
            self.assertFalse(is_prime(n), n)

    def test_primes_between(self):
        self.assertEqual(primes_between(12, 19), [13, 17, 19])
        self.assertEqual(primes_between(19, 12), [13, 17, 19])
        self.assertEqual(primes_between(0, 10), [2, 3, 5, 7])
        self.assertEqual(primes_between(14, 16), [])
        self.assertEqual(len(primes_between(0, 100)), 25)

    def test_segmented_sieve(self):
        lo = 10_000_000 - 100
        hi = 10_000_000 + 100
        result = primes_between(lo, hi)
        expected = [n for n in range(lo, hi + 1) if all(n % d for d in range(2, int(n ** 0.5) + 1))]
        self.assertEqual(result, expected)

    def test_random_prime(self):
        rng = random.Random(1)
        for _ in range(20):
            p = random_prime(1000, 2000, rng=rng)
            self.assertTrue(1000 <= p <= 2000)
            self.assertTrue(is_prime(p))

    def test_random_primes_unique(self):
        rng = random.Random(2)
        values = random_primes(10, 1000, 2000, rng=rng)
        self.assertEqual(len(values), 10)
        self.assertEqual(len(set(values)), 10)
        self.assertTrue(all(is_prime(p) for p in values))

    def test_no_prime(self):
        with self.assertRaises(ValueError):
            random_prime(14, 16)

    def test_legacy_helpers(self):
        self.assertEqual(len(ojtool.prime_e0_e2()), 25)
        self.assertIn(13, ojtool.prime(12, 19))
        self.assertEqual(ojtool.prime(12, 19), [13, 17, 19])
        self.assertTrue(len(ojtool.prime_e6_e7()) > 0)
        self.assertTrue(len(ojtool.prime_e7_e8()) > 0)


if __name__ == "__main__":
    unittest.main()
