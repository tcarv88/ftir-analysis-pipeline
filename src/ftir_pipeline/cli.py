import argparse
from .pipeline import run_pipeline

def build_parser():
    p = argparse.ArgumentParser(description="FTIR batch preprocessing pipeline")

    p.add_argument("--input", required=True, help="Path to Excel/CSV file or a folder containing such files")
    p.add_argument("--outdir", default="outputs", help="Output directory")

    # Pairing / extraction
    p.add_argument("--pairing", choices=["auto","first","odd-even","manual-x"], default="auto")
    p.add_argument("--manual-x", type=str, default=None, help="Comma-separated zero-based indices for X columns (with pairing=manual-x)")
    p.add_argument("--min-pts", type=int, default=16)

    # Mode / conversion
    p.add_argument("--mode", choices=["absorbance","transmittance01","transmittance100"])
    p.add_argument("--no-convert-t", dest="convert_transmittance", action="store_false", help="Do not convert transmittance to absorbance")
    p.set_defaults(convert_transmittance=True)

    # Range
    p.add_argument("--range-lo", type=float)
    p.add_argument("--range-hi", type=float)

    # Regrid
    p.add_argument("--regrid", choices=["none","union","intersection","custom"], default="union")
    p.add_argument("--custom-start", type=float)
    p.add_argument("--custom-end", type=float)
    p.add_argument("--custom-step", type=float, default=1.0)

    # Preprocessing
    p.add_argument("--baseline", action="store_true")
    p.add_argument("--lam", type=float, default=1e5)
    p.add_argument("--p", type=float, default=0.01)
    p.add_argument("--niter", type=int, default=10)

    p.add_argument("--smoothing", action="store_true")
    p.add_argument("--window", type=int, default=11)
    p.add_argument("--polyorder", type=int, default=3)

    # Normalization
    p.add_argument("--normalization", choices=["none","max1","vector","area1","minmax"], default="none")

    # Bands (optional)
    p.add_argument("--bands", dest="bands_str", type=str, help='e.g., "1730:1700-1760;1510:1490-1530" or "1730;1600;1510"')
    p.add_argument("--half-width", dest="maxima_half_width", type=float, default=30.0)
    p.add_argument("--basis", dest="percentages_basis", choices=["total","bandsum"], default="total")

    return p

def main():
    args = build_parser().parse_args()
    manual_x = None
    if args.manual_x:
        manual_x = [int(t.strip()) for t in args.manual_x.split(",") if t.strip() != ""]

    run_pipeline(
        input_path=args.input,
        outdir=args.outdir,
        pairing=args.pairing,
        manual_x=manual_x,
        min_pts=args.min_pts,
        mode=args.mode,
        convert_transmittance=args.convert_transmittance,
        range_lo=args.range_lo,
        range_hi=args.range_hi,
        regrid=args.regrid,
        custom_start=args.custom_start,
        custom_end=args.custom_end,
        custom_step=args.custom_step,
        baseline=args.baseline,
        lam=args.lam,
        p=args.p,
        niter=args.niter,
        smoothing=args.smoothing,
        window=args.window,
        polyorder=args.polyorder,
        normalization=args.normalization,
        bands_str=args.bands_str,
        maxima_half_width=args.maxima_half_width,
        percentages_basis=args.percentages_basis,
    )
