# Equation rendering benchmarks

See `equation_threads.py` and `plot_equation_threads.py` for reproducible timing and plotting. `legacy_comparison.py` compares the exact previous archive separately. The delivered results include all raw samples and methodology.

Four rendering threads and shared native font data are the default in TyX 0.22.0. Threads stay within the background preview process; Tk image creation stays on the GUI thread. Native-only timings exclude application scheduling and painting.
