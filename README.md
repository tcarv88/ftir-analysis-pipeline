# FTIR Analysis Pipeline

[![CI](https://github.com/tcarv88/ftir-analysis-pipeline/actions/workflows/ci.yml/badge.svg)](https://github.com/tcarv88/ftir-analysis-pipeline/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

A reproducible pipeline to preprocess and analyze **FTIR spectra** in batches (Excel/CSV).  
Includes optional **Asymmetric Least Squares (AsLS) baseline correction**, **Savitzky–Golay smoothing**, normalization, regridding, and spectral **band analysis**.

---

## Features

- Batch import from Excel/CSV (multiple files or sheets)
- Column pairing detection (auto, first, odd-even, manual)
- AsLS baseline correction (configurable `lam`, `p`, `niter`)
- Savitzky–Golay smoothing (`window`, `polyorder`)
- Normalization options:
  - none
  - max1
  - vector
  - area1
  - minmax
- Export:
  - Long-format table (tidy)
  - Wide-format table (samples as columns)
- Band integration:
  - By predefined windows or peak maxima with adaptive limits
  - Relative percentages (basis: total spectrum or band sum)
- CLI tool (`ftir-pipeline`) and Python API (`run_pipeline`)

---

## Quickstart

This repository includes a small synthetic FTIR dataset (`examples/data/demo.xlsx`) so you can test the pipeline immediately.

### 1. Install
Clone the repo and install in editable mode:

```bash
git clone https://github.com/tcarv88/ftir-analysis-pipeline.git
cd ftir-analysis-pipeline
pip install -e .
