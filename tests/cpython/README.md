# CPython's own tests

`tests/cpython.py` runs the test files of CPython 3.15.3 named in `files.txt` with Impy. The tests are not here: it takes the directory
`Lib/test` of a checkout of CPython at the tag `v3.15.3`.

```bash
git clone --depth 1 --branch v3.15.3 --filter=blob:none --sparse https://github.com/python/cpython
git -C cpython sparse-checkout set Lib
python3.15 tests/cpython.py $IMPY cpython/Lib/test                      # all of files.txt, about eight minutes with 4 cores
python3.15 tests/cpython.py $IMPY cpython/Lib/test test_enum test_re    # some
```

- `expected.txt` has the tests that do not pass. The run fails if one that is not listed there does not pass; `--update` writes it anew.
- `skip.txt` has the tests that are not run, each with the reason. A test that asks for something Impy cannot do (threads, `exec`, bytecode,
  directories, processes) counts as skipped, not as passed.
- `test/support` stands in for CPython's `test.support`; parts of it are CPython's, under the licence in `cpython/LICENSE`.
- The other files here stand in for modules that a test imports and Impy does not have: a test that uses one is skipped.
