.PHONY: model test

model:
	python -m clinical_research_dashboard.build_model --raw data/raw/trial_activation_records.csv --out data/model --html dashboards/clinical_research_report.html

test:
	python -m pytest -q
