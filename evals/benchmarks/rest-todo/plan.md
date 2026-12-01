# Plan

`app.py` uses the standard library's `http.server` with a `ThreadingHTTPServer`
and keeps an in-memory list guarded by a lock. Public tests in
`tests/test_api.py` start the real server as a subprocess on a free port and call
it over HTTP, one test per REQ.
