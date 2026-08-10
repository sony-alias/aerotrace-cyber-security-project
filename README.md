# Advanced Cyber Security Assignment — AeroTrace MRO Records Platform

## Student Information

- **Name:** Sony Alias, Athira S L
- **Student ID:** 2024ab12522, 2024ab12530 
- **Course:** SS*ZG681 / SE*ZG681 — Advanced Cyber Security
- **Programme:** BITS Pilani, Work Integrated Learning Programmes
- **System selected:** AeroTrace — maintenance records platform for an independent MRO organisation
- **System type:** Simulated

## Confidentiality Statement

This submission uses a realistic simulated enterprise architecture inspired by the
airline and aerospace industry. No proprietary organisational information is used.
All component names, data flows, risks and controls are generalised for academic purposes.

## System Summary

AeroTrace is the maintenance records platform of an independent MRO organisation
approved under DGCA CAR 145, serving several airline customers from two line stations
and a base maintenance hangar. It records maintenance tasks, component provenance and
release-to-service certifications, operating in a hybrid deployment with offline-capable
technician tablets synchronising to a cloud platform.

## Repository Structure

```text
README.md
report/
  final-report.md      Master report (all sections B.1–B.5)
  final-report.pdf     (generate from markdown)
  figures/             Rendered diagrams embedded in the report
diagrams/              PlantUML source files
  rendered/            Exported diagram images
risk/                  CVSS tables, risk register, gap analysis
templates/             Working templates
scripts/               Grading helper + render scripts
presentation/          Viva presentation outline
evidence/              Assumptions and supporting notes
prototype/             Runnable simulation of the platform and attack scenarios
```

## How to Render Diagrams

Diagrams use the C4 model, written in PlantUML. To render locally: install Java 17+
and Graphviz, install the PlantUML extension for VS Code, then preview any `.puml`
file in `diagrams/` with `Alt+D`. Exported images are committed to `diagrams/rendered/`
so diagrams can be viewed without a local PlantUML installation.

If Java is available but Graphviz is not (e.g. no Homebrew), run the helper script
which uses a bundled PlantUML jar and a conda-forge Graphviz build:

```bash
./scripts/render-diagrams.sh
```

## Automated Grading Checks

The assignment handbook's grading helper scripts are included:

```bash
python3 scripts/check_structure.py      # required files present (10/10)
python3 scripts/grade_report.py         # required topics present in report
python3 scripts/check_plantuml_files.py # at least 5 valid .puml diagrams
```

## Run the Prototype

The prototype simulates the B.3 Task 2 threat scenarios (supplier provenance
laundering and edge-node forged certification) against the current and proposed
designs.

```bash
cd prototype
python3 main.py          # demo of both attack scenarios
python3 -m unittest tests.py   # integrity and validation-chain tests
```

Expected demo result:

```
Result: current design blocks 0/2 scenarios; proposed design blocks 2/2
```

## Submission Checklist

- [ ] Final report PDF (generate from `report/final-report.md`)
- [x] Markdown report source (`report/final-report.md`)
- [x] C4 context diagram
- [x] C4 container diagram
- [x] C4 component diagram
- [x] Two attack graphs (diagram + table)
- [x] Defense-in-depth design (Task 3, four layers + traceability)
- [x] CVSS analysis (top two vulnerabilities scored and justified)
- [x] Gap analysis (B.4)
- [x] Risk register (markdown + CSV)
- [x] Viva presentation outline
- [x] Reflection / enterprise constraints (B.5)
- [x] Working prototype