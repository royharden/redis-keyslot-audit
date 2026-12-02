"""Offline byte-key slot summary; user-owned wrapper around redis-py."""
import json
import sys
from typing import TextIO

from redis.crc import key_slot

INVALID = {'error': 'INVALID_INPUT'}


def summarize(groups: object) -> dict:
    """Accept concrete lists only; reject every invalid input before hashing."""
    if type(groups) is not list or not 1 <= len(groups) <= 32:
        return INVALID.copy()
    for group in groups:
        if type(group) is not list or not 1 <= len(group) <= 100:
            return INVALID.copy()
        if any(type(key) is not bytes or not 1 <= len(key) <= 128 for key in group):
            return INVALID.copy()
    summaries = []
    for index, group in enumerate(groups):
        slots = sorted({key_slot(key) for key in group})
        summaries.append({'index': index, 'count': len(group),
                          'same_slot': len(slots) == 1, 'slots': slots})
    return {'groups': summaries}


def emit(groups: object, stream: TextIO | None = None) -> int:
    """Write compact JSON without key material; return the process exit status."""
    result = summarize(groups)
    print(json.dumps(result, separators=(',', ':')), file=stream or sys.stdout)
    return 2 if 'error' in result else 0


if __name__ == '__main__':
    raise SystemExit(emit([[b'{x}:one', b'{x}:two'], [b'alpha', b'beta']]))
