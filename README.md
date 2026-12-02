# Redis Key-Slot Audit

Redis Key-Slot Audit reports which Redis Cluster slots a group of byte keys maps to. It counts every input, including duplicates, and reports the sorted distinct slots and whether each group shares a slot. The report omits the original keys. The tool runs locally without constructing a Redis client.

## Run the example

With Python 3.11 or later:

```sh
python -m pip install -r requirements.txt
python audit.py
python -m unittest -v test_audit
```

The command-line example uses built-in synthetic data. For your own data, call `audit.summarize(groups)` with a list of 1–32 lists, each containing 1–100 nonempty `bytes` values of at most 128 bytes. Invalid input returns `{"error":"INVALID_INPUT"}`. To write compact JSON, call `audit.emit(groups, stream)`; it returns 0 on success and 2 on invalid input.

## Dependency

The wrapper uses `redis.crc.key_slot` from the separately installed redis-py 8.1.0 release. The study was based on [redis-py source commit e013126](https://github.com/redis/redis-py/commit/e013126df18e476fbb8b8215f040f39bd3242683). Redis, Inc. distributes redis-py under the [MIT License](https://github.com/redis/redis-py/blob/e013126df18e476fbb8b8215f040f39bd3242683/LICENSE).
