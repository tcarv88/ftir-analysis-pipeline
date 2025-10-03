# FTIR Analysis Pipeline

A reproducible pipeline to preprocess and analyze FTIR spectra in batches (e.g., Excel/CSV sheets of multiple samples).  
Includes optional **Asymmetric Least Squares (AsLS)** baseline correction, Savitzky–Golay smoothing, normalization, and export of **long/wide** tables and plots.

## Features
- Batch import from Excel/CSV (multiple sheets supported)
- AsLS baseline correction (configurable `lam`, `p`, `niter`)
- Savitzky–Golay smoothing (`window_length`, `polyorder`)
- Min–max or vector normalization
- Export:
  - Long-format table (tidy)
  - Wide-format table (samples as columns)
- Optional PNG plots for quick QC
- CLI usage and Python API
- Tested on Python 3.10+

> ⚠️ **Plug-in your existing logic**: replace the TODOs in `src/ftir_pipeline/pipeline.py` with the working functions from your current script (e.g., `asls_baseline`, preprocessing, pivot/exports). The CLI is already wired and will pass flags/paths to your functions.

## Installation

```bash
# (recommended) in a virtual environment
pip install -e .
```

Or directly from a local wheel after building.

## Command-line usage

```bash
ftir-pipeline   --input examples/data/demo.xlsx   --sheet A-norm   --x-col wavenumber_cm-1   --y-col absorbance   --baseline asls --lam 1e5 --p 0.01 --niter 10   --smooth --window 11 --polyorder 2   --norm vector   --outdir outputs
```

### Key options
- `--baseline [none|asls]` (default: `none`)
- `--lam` (AsLS smoothness), `--p` (asymmetry), `--niter`
- `--smooth` + `--window` and `--polyorder`
- `--norm [none|minmax|vector]`
- `--sheet` if reading from Excel with multiple sheets
- `--x-col`, `--y-col` for column names
- `--outdir` where CSVs/PNGs are saved

## Python API

```python
from ftir_pipeline.pipeline import run_pipeline

run_pipeline(
    input_path="examples/data/demo.xlsx",
    sheet="A-norm",
    x_col="wavenumber_cm-1",
    y_col="absorbance",
    outdir="outputs",
    baseline="asls",
    lam=1e5, p=0.01, niter=10,
    smooth=True, window=11, polyorder=2,
    norm="vector",
    make_plots=True,
)
```

## Repository structure
```
ftir-analysis-pipeline/
├─ src/ftir_pipeline/
│  ├─ __init__.py
│  ├─ pipeline.py        # <— put your actual processing code here
│  └─ cli.py             # argparse CLI that calls the pipeline
├─ examples/data/demo.xlsx
├─ tests/test_import.py
├─ .github/workflows/ci.yml
├─ .gitignore
├─ LICENSE
├─ pyproject.toml
├─ requirements.txt
├─ CITATION.cff
└─ README.md
```

## Contributing
PRs and issues welcome. Please include a minimal dataset to reproduce bugs.

## License
[MIT](LICENSE)

## Citation
If you use this in academic work, please cite using the `CITATION.cff` file.
