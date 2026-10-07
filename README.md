# Overseer: Tamper-Evident Memory for AI Agents Using Bitemporal Knowledge Graphs

Reference implementation and verification campaign for the Overseer paper by Akhil Reddy Gaddam.
Published record: Zenodo DOI [10.5281/zenodo.23023088](https://doi.org/10.5281/zenodo.23023088).

**Interactive demo:** edit a record in a six-event agent ledger and watch verification fail:
https://akhil-portfolio-pi-five.vercel.app/overseer-demo.html

## What it is

When several AI agents share a memory, one wrong or malicious write silently poisons every later
decision, and nobody can prove what an agent knew at the moment it acted. Overseer is a governed
memory substrate that makes this auditable:

- **Bitemporal records.** Every fact carries *valid time* (when it was true in the world) and
  *transaction time* (when the agent recorded it). Corrections are new records, never edits, so
  "what did the agent believe at 10:05?" has an exact answer.
- **Hash-chained, append-only events.** Each record's hash covers the previous record's hash and
  its own canonical serialisation (`CANONICAL_SERIALIZATION_SPEC.md`). Changing, deleting or
  reordering any record breaks every later hash.
- **External anchoring.** The manifest of this bundle is anchored with OpenTimestamps
  (`MANIFEST.sha256.ANCHORED-2026-07-14.ots`), so even rewriting the whole ledger is detectable.
- **A provenance spine** over temporal knowledge graphs (`tkg_spine_v2.py`), with a verification
  campaign: probes, ablations, Z3 checks, an adversarial battery, scaling and fidelity runs.

## Repository layout

| Path | What it is |
|---|---|
| `tkg_spine_v2.py` | Engine v2.1 (sha256 pinned in `MANIFEST.sha256`) |
| `tkg_*.py`, `verify_*.py`, `fractal_*.py`, `stress_*.py` | Ingest, scheduling, SVD bridge, verifiers, experiments |
| `tests/` | Property tests (Hypothesis) |
| `verification/` | The verification campaign: probes, ablations, Z3, adversarial battery, scaling, fidelity, evidence log |
| `paper/` | LaTeX source, bibliography and built PDFs (arXiv bundle and the Zenodo record) |
| `CANONICAL_SERIALIZATION_SPEC.md` | The hashed normal form |
| `MANIFEST.sha256`, `ANCHOR_RECORD_*` | File hashes and the external anchor |
| `docs/BUNDLE_README.md` | The original frozen-bundle README with the full reproduction recipe and expected numbers |
| `DATA.md` | Where to get the datasets, which are not in this repository |

## Reproduce

Environment: Python 3.11, numpy, scipy, pytest, hypothesis, z3-solver.

```bash
pip install numpy scipy pytest hypothesis z3-solver
PYTHONHASHSEED=0 python -m pytest -q tests
PYTHONHASHSEED=0 bash verification/reproduce.sh
```

Full-scale runs need the datasets described in `DATA.md`. Expected numbers for every run are in
`docs/BUNDLE_README.md` and `verification/FABLE5_EVIDENCE_LOG.md`.

## Datasets

Not included. ICEWS14 and GDELT are licensed CC BY-NC-SA 4.0 (non-commercial) and are large
(69 MB for GDELT). `DATA.md` lists the sources, the pinned commits and the sha256 of each file
so a download can be checked against `MANIFEST.sha256`.

## Citation

```
Gaddam, A. R. (2026). Overseer: Tamper-Evident Memory for AI Agents Using Bitemporal Knowledge Graphs.
Zenodo. https://doi.org/10.5281/zenodo.23023088
```

## License

MIT for the code in this repository. See `LICENSE`. The paper is distributed under the terms of its Zenodo record.
