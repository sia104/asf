# Todo REST API

Goal: a small HTTP JSON API for a todo list, kept in memory.

## Requirements

- REQ-1: When a client sends GET /health, the API shall respond 200 with the JSON {"status": "ok"}.
- REQ-2: When a client POSTs a JSON object with a non-empty "title" to /todos, the API shall respond 201 with the created todo: an integer "id", the "title" and "done" set to false.
- REQ-3: When a client sends GET /todos, the API shall respond 200 with a JSON list of every todo created so far, in creation order.
- REQ-4: If a POST to /todos has no non-empty "title", then the API shall respond 400.
- REQ-5: The API shall listen on the port given by `--port` and bind to 127.0.0.1.

## Out of scope

Persistence, authentication, updating and deleting todos.
