# Model-selection experiment

Read [model methodology and results](../../docs/MODELS.md), [data contract](../../docs/DATA.md) and [variable catalogue](VARIABLE_CATALOGUE.md). `evaluation.json` contains retrospective metrics; `selected_model.json` identifies the selected features and model fingerprint; `search_coverage.json` records the finite search scope. Individual observations and private fitted-model files are not distributed.

Execution order with authorized private inputs: audit_raw.py, build_features.py, run_searches.py, audit_searches.py, evaluate_models.py, ablate_selected.py, importance_selected.py, diagnostic_alternatives.py, export_selected.py, controlled_selected.py. Read each script before execution; audit_remote.py/check_real_sources.py query remote resources. See SETUP.md in docs for environment/data requirements.
