# Full pipeline: raw CSV -> dbt (staging, fact, mart + data tests) -> analysis tables -> charts
UV := uv run
DBT := $(UV) dbt --no-use-colors

.PHONY: all dbt tier1 power charts test docs

all: dbt tier1 power charts

dbt:
	$(DBT) build --profiles-dir .

tier1:
	$(UV) python -m analysis.tier1

power:
	$(UV) python -m analysis.tier2_power

charts:
	$(UV) python -m analysis.charts

test:
	$(UV) pytest -q
