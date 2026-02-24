PROJECT=slack-pr-approver
PYTHON=python
UV=uv
VENV=.venv

HOST=gateway.cloud.apetrov.io
PORT=2122
USER=apetrov
REMOTE_PATH=/home/apetrov/devanta
SSH=ssh -p $(PORT) $(USER)@$(HOST)

.PHONY: setup install run docker-build docker-run clean deploy-copy deploy-local-env compose-build compose-up deploy-local deploy

setup:
	$(UV) venv $(VENV)
	. $(VENV)/bin/activate && $(UV) pip install -e .

install:
	. $(VENV)/bin/activate && $(UV) pip install -e .

run:
	. $(VENV)/bin/activate && $(PYTHON) app.py

docker-build:
	docker build -t $(PROJECT) .

docker-run:
	docker run --rm --env-file .env $(PROJECT)

clean:
	rm -rf $(VENV)

deploy-copy:
	rsync -ahivr --progress -e "ssh -p $(PORT)" --exclude-from=.rsyncignore --delete ./ $(USER)@$(HOST):$(REMOTE_PATH)

deploy-local-env:
	cp ./mlcore/env.yml.production ./mlcore/env.yml

compose-build:
	docker compose build

compose-up:
	docker compose down || true
	docker compose up -d

deploy-local: deploy-local-env
	$(MAKE) compose-build
	$(MAKE) compose-up
	echo "Deployed locally"

deploy: deploy-copy
	$(SSH) 'bash -l -c "cd $(REMOTE_PATH) && make deploy-local"'
