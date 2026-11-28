set shell := ["bash", "-euo", "pipefail", "-c"]

default:
    @just --list

# Full static validation; the gate CI runs.
check: validate test

# Schema shape plus cross-field safety rules on catalog/catalog.json.
validate:
    python3 scripts/validate-catalog.py

test:
    python3 -m pytest -q tests
