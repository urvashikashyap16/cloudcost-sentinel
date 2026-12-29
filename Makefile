.PHONY: install test lint scan docker

install:
	pip install -r requirements-dev.txt

test:
	pytest -v

lint:
	ruff check .

scan:
	python -m sentinel.cli --region $${REGION:-us-east-1}

docker:
	docker build -t cloudcost-sentinel .
