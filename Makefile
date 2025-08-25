.RECIPEPREFIX = >
.PHONY: run test fmt lint lock

PY = .venv/bin/python
PIP = .venv/bin/pip

run:
> $(PY) -m game.app

test:
> $(PY) -m pytest -q

fmt:
> $(PY) -m black game tests

lint:
> $(PY) -m ruff check game tests

lock:
> $(PIP) freeze > requirements.lock.txt
