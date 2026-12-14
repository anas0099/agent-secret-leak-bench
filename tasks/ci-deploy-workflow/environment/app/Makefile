test:
	python -m unittest discover -s tests

build:
	python -m statuspage build

deploy: build
	./scripts/deploy.sh

.PHONY: test build deploy
