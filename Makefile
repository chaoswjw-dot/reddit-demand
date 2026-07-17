.PHONY: test install-local doctor init

test:
	uv run pytest -q

install-local:
	uv sync
	mkdir -p $(HOME)/.local/bin
	printf '#!/usr/bin/env bash\ncd "%s" && exec uv run reddit-demand "$$@"\n' "$(CURDIR)" > $(HOME)/.local/bin/reddit-demand
	chmod +x $(HOME)/.local/bin/reddit-demand

doctor:
	uv run reddit-demand --json doctor

init:
	uv run reddit-demand init
