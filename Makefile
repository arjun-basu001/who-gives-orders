# Everything uses only the standard library, except `make docs`, which needs MkDocs Material.
PY ?= python3

.PHONY: help test demo lint links docs serve assets clean

help:
	@echo "make test    run the unit tests and doctests"
	@echo "make demo    replay six incidents against the real guard"
	@echo "make lint    run who-gives-orders on this repo (dogfood)"
	@echo "make links   check every relative link, image and anchor in the Markdown"
	@echo "make assets  regenerate docs/assets/*.svg"
	@echo "make docs    build the GitHub Pages site into site/ (needs docs/requirements.txt)"
	@echo "make serve   preview the docs at http://127.0.0.1:8000"
	@echo "make clean   remove caches and build output"

test:
	$(PY) -m unittest discover -s tests -t .

demo:
	$(PY) -m who_gives_orders demo

lint:
	$(PY) -m who_gives_orders lint .

links:
	$(PY) scripts/check_links.py

assets:
	$(PY) scripts/make_assets.py

docs:
	mkdocs build --strict

serve:
	mkdocs serve

clean:
	find . -name __pycache__ -type d -prune -exec rm -rf {} +
	rm -rf build dist site *.egg-info
