extract:
	python -m src.extraction.build_extracted_dataset

strict:
	python -m src.cleaning.build_strict_main_analysis

analyze:
	python -m src.analysis.strict_analysis

consistency:
	python -m src.analysis.statistical_consistency

notebooks:
	python -m src.analysis.build_notebooks

all:
	python -m src.extraction.build_extracted_dataset
	python -m src.cleaning.build_strict_main_analysis
	python -m src.analysis.strict_analysis
	python -m src.analysis.statistical_consistency

app:
	python -m streamlit run src/app/streamlit_app.py
