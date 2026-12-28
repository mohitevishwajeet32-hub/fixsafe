# Contributing

Small, tested changes are the easiest to accept.

## Report something

- **Missed problem:** show the smallest piece of code that has it, and say what an attacker could do.
- **False alarm:** show the line and why it is safe.

Remove real keys, names and addresses first.

## Change something

1. Edit the existing file. Add a new one only for a job no file does.
2. For a new check, add a line with the next free number to `references/checklist.md`. Never reuse a number, because old reports refer to it. Put the "how" in the matching reference.
3. For a new scanner rule, add one example that must be found and one safe example that must not.
4. Use short, plain English and your own words.
5. Do not add attack tools, real keys or packages. The scripts use only Python's standard library.

## Test

```
python tests/check_skill.py
python tests/test_quick_scan.py
python tests/test_find_copies.py
python tests/test_check_audit.py
python tests/test_guard.py
python tests/test_attack_test.py
python tests/test_benchmark.py
node examples/weak-shop/prove.js
```
