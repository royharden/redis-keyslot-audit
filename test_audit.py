import binascii
import contextlib
import io
import unittest

from redis.crc import key_slot

from audit import emit, summarize


class AuditTests(unittest.TestCase):
    def test_exact_golden(self):
        expected = ('{"groups":[{"index":0,"count":2,"same_slot":true,"slots":[16287]},'
                    '{"index":1,"count":2,"same_slot":false,"slots":[865,15419]}]}\n')
        out = io.StringIO()
        self.assertEqual(emit([[b'{x}:one', b'{x}:two'], [b'alpha', b'beta']], out), 0)
        self.assertEqual(out.getvalue(), expected)
        for key, hashed, slot in [(b'{x}:one', b'x', 16287),
                                  (b'{x}:two', b'x', 16287),
                                  (b'alpha', b'alpha', 865),
                                  (b'beta', b'beta', 15419)]:
            self.assertEqual(binascii.crc_hqx(hashed, 0) % 16384, slot)
            self.assertEqual(key_slot(key), slot)

    def test_invalid_input(self):
        invalid = [None, True, False, 1, 'keys', b'keys', (), [], [[]],
                   [[b'a']] * 33, [[b'a'] * 101], [[b'']], [[b'a' * 129]],
                   [[True]], [[False]], [[1]], [['key']], [[bytearray(b'a')]],
                   [[memoryview(b'a')]], [(b'a',)], [[b'ok'], ['bad']]]
        for value in invalid:
            with self.subTest(case=invalid.index(value)):
                out = io.StringIO()
                self.assertEqual(emit(value, out), 2)
                self.assertEqual(out.getvalue(), '{"error":"INVALID_INPUT"}\n')

    def test_duplicates_order_determinism_and_no_mutation(self):
        groups = [[b'beta', b'alpha', b'beta'], [b'{x}:two', b'{x}:one']]
        before = [list(group) for group in groups]
        expected = summarize(groups)
        self.assertEqual(expected['groups'][0],
                         {'index': 0, 'count': 3, 'same_slot': False, 'slots': [865, 15419]})
        self.assertEqual(summarize([list(reversed(g)) for g in groups]), expected)
        self.assertEqual(summarize(groups), expected)
        self.assertEqual(groups, before)

    def test_maximum_bounds(self):
        result = summarize([[b'a' * 128] * 100 for _ in range(32)])
        self.assertEqual(len(result['groups']), 32)
        self.assertTrue(all(g['count'] == 100 and g['same_slot'] for g in result['groups']))

    def test_tag_edge_cases(self):
        for key, hashed in [(b'{}:key', b'{}:key'), (b'{open', b'{open'),
                            (b'{{x}}', b'{x'), (b'{a}{b}', b'a'),
                            (b'{}{x}', b'{}{x}'), (b'\x00\xff', b'\x00\xff')]:
            self.assertEqual(summarize([[key]])['groups'][0]['slots'],
                             [binascii.crc_hqx(hashed, 0) % 16384])

    def test_redaction(self):
        sentinel = b'SYNTHETIC-REDACTION-SENTINEL-45'
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            self.assertEqual(emit([[sentinel]]), 0)
            self.assertEqual(emit([[sentinel], [sentinel.decode()]]), 2)
        self.assertNotIn(sentinel.decode(), out.getvalue() + err.getvalue())
        self.assertEqual(err.getvalue(), '')


if __name__ == '__main__':
    unittest.main()
