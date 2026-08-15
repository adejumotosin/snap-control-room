.PHONY: setup test demo infra-up infra-down clean

setup:
	python -m venv .venv
	.venv/bin/python -m pip install --upgrade pip
	.venv/bin/python -m pip install -e '.[dev]'

test:
	python -m unittest discover -s tests -v

demo:
	python snap.py demo --clean

infra-up:
	docker compose up -d

infra-down:
	docker compose down

clean:
	python snap.py clean

