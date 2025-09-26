.PHONY: test

# Makefile should be run from the repository root (Code_Knowledge_Graphs)
# Preferred: use the bash one-click script; Fallback: try workspace-style path, then local tests path

test:
	@if [ -x "scripts/run_tests.sh" ]; then \
		echo "[Make] Using scripts/run_tests.sh"; \
		bash scripts/run_tests.sh; \
	else \
		echo "[Make] scripts/run_tests.sh not found, falling back to pytest"; \
		python -m pytest -q Code_Knowledge_Graphs/tests || python -m pytest -q tests; \
	fi
