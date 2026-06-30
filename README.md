# Multi-Source Candidate Data Transformer

Internship assignment project for transforming candidate data from multiple input sources into a normalized output format.

This repository currently contains only the production-ready folder structure. Business logic will be added incrementally.

## Project Structure

```text
eightfold-candidate-transformer/
├── config/
├── input/
├── output/
├── src/
│   ├── models/
│   ├── parsers/
│   ├── services/
│   ├── utils/
│   └── validators/
├── tests/
├── main.py
├── README.md
└── requirements.txt
```

## Folder Purpose

- `src/`: Main application package. All reusable application code lives here instead of being placed at the project root.
- `src/parsers/`: Source-specific parsing modules. This will hold code that reads and converts different candidate data formats into internal Python structures.
- `src/models/`: Data models and schemas. This will define the shape of candidate-related data used across the application.
- `src/services/`: Application service layer. This will coordinate parsing, validation, transformation, and output generation without tying that workflow to `main.py`.
- `src/validators/`: Validation rules. This will contain checks for required fields, supported formats, and data quality constraints.
- `src/utils/`: Shared helper functions. This is reserved for generic utilities that do not belong to a specific business domain module.
- `input/`: Local input files for development and testing sample candidate data.
- `output/`: Generated output files. Keeping this separate makes it clear which files are produced by the application.
- `config/`: Configuration files such as source mappings, field aliases, or environment-specific settings.
- `tests/`: Automated tests for parsers, models, services, validators, and end-to-end behavior.

## Entry Point

- `main.py`: Command-line entry point for running the transformer. It is intentionally empty for now.

## Dependencies

- `requirements.txt`: Python package dependencies will be added only when they are needed.
