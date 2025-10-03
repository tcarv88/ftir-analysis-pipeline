import argparse
from .pipeline import run_pipeline

def build_parser():
    p = argparse.ArgumentParser(description="FTIR batch preprocessing pipeline")
    p.add_argument('--input', required=True, help='Path to Excel/CSV file')
    p.add_argument('--sheet', default=None, help='Excel sheet name (if applicable)')
    p.add_argument('--x-col', default='wavenumber_cm-1', help='X column (wavenumber)')
    p.add_argument('--y-col', default='absorbance', help='Y column (absorbance)')
    p.add_argument('--outdir', default='outputs', help='Output directory')

    p.add_argument('--baseline', choices=['none','asls'], default='none')
    p.add_argument('--lam', type=float, default=1e5)
    p.add_argument('--p', type=float, default=0.01)
    p.add_argument('--niter', type=int, default=10)

    p.add_argument('--smooth', action='store_true')
    p.add_argument('--window', type=int, default=11)
    p.add_argument('--polyorder', type=int, default=2)

    p.add_argument('--norm', choices=['none','minmax','vector'], default='none')

    p.add_argument('--no-plots', dest='make_plots', action='store_false')
    p.set_defaults(make_plots=True)

    return p

def main():
    args = build_parser().parse_args()
    run_pipeline(
        input_path=args.input,
        sheet=args.sheet,
        x_col=args.x_col,
        y_col=args.y_col,
        outdir=args.outdir,
        baseline=args.baseline,
        lam=args.lam,
        p=args.p,
        niter=args.niter,
        smooth=args.smooth,
        window=args.window,
        polyorder=args.polyorder,
        norm=args.norm,
        make_plots=args.make_plots,
    )
