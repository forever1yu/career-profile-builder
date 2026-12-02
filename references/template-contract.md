# Template Contract

Content and rendering are independent. The resume spec holds content; a template holds layout only.

## V1 templates

- `ats-basic` — single-column, ATS-safe Markdown.
- `graduate-basic` — education-first, graduate-oriented Markdown.

Templates are original; do not copy proprietary or license-unclear resume templates.

## Rendering interface

Placeholders in the form `{{section.field}}` are substituted from the resume spec. The same spec must render through any template without changing the underlying facts.

V1 renders Markdown only. Future adapters (HTML, DOCX, PDF, Typst) may be added without changing the evidence/profile layer.
