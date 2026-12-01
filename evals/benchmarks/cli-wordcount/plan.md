# Plan

One module, `wc.py`, with a pure `count(text)` and a `main(argv)` that reads a
file or standard input. Public tests in `tests/test_wc.py` run the real CLI as a
subprocess, one test per REQ. The README documents setup, run and verify.
