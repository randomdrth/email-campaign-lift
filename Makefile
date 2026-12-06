# Full pipeline: raw CSV -> dbt (staging, fact, mart + data tests) -> analysis tables -> charts
UV := uv run
DBT := $(UV) dbt --no-use-colors

.PHONY: all dbt tier1 power adjust charts test app

all: dbt tier1 power adjust charts

dbt:
	$(DBT) build --profiles-dir .

tier1:
	$(UV) python -m analysis.tier1

power:
	$(UV) python -m analysis.tier2_power

adjust:
	$(UV) python -m analysis.variance_reduction

charts:
	$(UV) python -m analysis.charts

test:
	$(UV) pytest -q

# Same lean dependencies as the deployed app (app/requirements.txt); no dbt needed to preview.
app:
	uv run --no-project --python 3.11 --with-requirements app/requirements.txt streamlit run app/streamlit_app.py
