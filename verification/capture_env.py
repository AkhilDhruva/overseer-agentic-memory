"""Capture the numerical environment (numpy + BLAS/LAPACK backend) that drives rSVD numerics.
Run: python verification/capture_env.py   (regenerates the table in verification/ENVIRONMENT.md)
"""
import sys, platform, os
def main():
    print("python      :", sys.version.replace("\n", " "))
    print("executable  :", sys.executable)
    print("platform    :", platform.platform())
    print("cpu         :", platform.machine(), "|", platform.processor())
    try:
        import numpy as np
        print("numpy       :", np.__version__, "@", np.__file__)
        try:
            cfg = np.show_config(mode="dicts")
            b = cfg.get("Build Dependencies", {})
            for lib in ("blas", "lapack"):
                d = b.get(lib, {})
                print(f"{lib:11}: name={d.get('name')} version={d.get('version')} detection={d.get('detection method')}")
            print("SIMD        :", cfg.get("SIMD Extensions", {}).get("found"))
        except Exception as e:
            print("numpy.show_config(dicts) unavailable:", e); np.show_config()
    except Exception as e:
        print("numpy NOT INSTALLED:", e)
    try:
        import scipy; print("scipy       :", scipy.__version__)
    except Exception:
        print("scipy       : (none)")
    print("threads     :", {v: os.environ.get(v, "(unset)") for v in
          ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS")})
    print("PYTHONHASHSEED:", os.environ.get("PYTHONHASHSEED", "(unset)"))

if __name__ == "__main__":
    main()
