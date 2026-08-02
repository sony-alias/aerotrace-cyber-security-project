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
report/         Final report source and PDF
diagrams/       PlantUML source files
  rendered/     Exported diagram images
risk/           CVSS tables and risk register
templates/      Working templates
scripts/        Structure and grading helper scripts
presentation/   Viva presentation outline
evidence/       Assumptions and supporting notes
```

## How to Render Diagrams

Diagrams use the C4 model, written in PlantUML. To render locally: install Java 17+
and Graphviz, install the PlantUML extension for VS Code, then preview any `.puml`
file in `diagrams/` with `Alt+D`. Exported images are committed to `diagrams/rendered/`
so diagrams can be viewed without a local PlantUML installation.

## Submission Checklist

- [ ] Final report PDF
- [ ] Markdown report source
- [x] C4 context diagram
- [x] C4 container diagram
- [x] C4 component diagram
- [ ] Two attack graphs
- [ ] CVSS analysis
- [ ] Risk register
- [ ] Viva presentation outline
- [ ] Reflection