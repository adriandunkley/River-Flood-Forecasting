# The manuscript

[Read the paper (PDF)](Jamaica_River_Flood_Forecasting_Preprint.pdf).

The manuscript is a preprint for author review. The candidate arXiv primary category is `physics.ao-ph`. The [arXiv TeX instructions](https://info.arxiv.org/help/submit_tex.html) explain how to upload source and inspect the rendered submission preview.

## Build with TeX Live 2025

Run from this directory.

```sh
pdflatex -no-shell-escape -halt-on-error -interaction=nonstopmode main.tex
pdflatex -no-shell-escape -halt-on-error -interaction=nonstopmode main.tex
```

The bibliography is maintained in `references.tex`. It uses LaTeX’s `thebibliography` environment, so the build does not require BibTeX or Biber. The source uses the three vector figures in `figures/`. [Analysis reproduction](../analysis/README.md) describes how to regenerate the figures and numerical tables.
