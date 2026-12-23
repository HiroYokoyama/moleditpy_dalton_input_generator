# Dalton Input Generator

A [MoleditPy](https://github.com/HiroYokoyama/python_molecular_editor)
plugin that generates input files for the
[Dalton](https://gitlab.com/dalton/dalton) quantum chemistry program from the
molecule currently shown in the editor.

Dalton needs two files per calculation, and the plugin writes both,
sharing one base name:

- `name.dal` — the keyword file (`**DALTON INPUT`, `**WAVE FUNCTIONS`, …)
- `name.mol` — the MOLECULE file (`BASIS` header, basis-set name, and the
  geometry grouped by element, in Ångström)

## Features (v0.1.0)

- Methods: HF, DFT, MP2 (as `.HF` + `.MP2`), and coupled cluster
  (`.CC` with `*CC INPUT`: CC2, CCSD, CCSD(T) via `.CC(T)`)
- DFT functionals (Dalton's documented combined functionals, Dalton
  spellings): B3LYP, B3LYPg, B3P86, BLYP, BP86, BPW91, PBE, PBE0,
  CAMB3LYP, KT1, KT2, KT3, OLYP
- Basis sets from Dalton's documented basis library: STO-3G, 3-21G,
  6-31G, 6-31G*, 6-31G**, 6-31+G*, 6-31++G**, 6-311G, 6-311G**,
  6-311++G**, cc-pVDZ, cc-pVTZ, cc-pVQZ, cc-pV5Z, cc-pCVTZ, cc-pCVQZ,
  aug-cc-pVDZ, aug-cc-pVTZ, aug-cc-pVQZ, aug-cc-pV5Z, Ahlrichs-VDZ,
  Ahlrichs-VTZ, Sadlej-pVTZ
- Job types: single point, geometry optimization (`.OPTIMIZE`),
  vibrational frequencies (`**PROPERTIES` / `.VIBANA`), and
  optimization + frequencies (closed-shell HF and DFT without a solvent,
  where Dalton has an analytic Hessian)
- Properties for HF/DFT single points and frequency jobs
  (`**PROPERTIES`): NMR shielding (`.SHIELD`), spin-spin coupling
  (`.SPIN-S`), magnetizability (`.MAGNET`), polarizability
  (`.POLARI` / `.ALPHA`), quadrupole moment (`.QUADRU`), nuclear
  quadrupole coupling (`.NQCC`), dipole gradient (`.DIPGRA`)
- Excitation energies via linear response (`.RUN RESPONSE`,
  `**RESPONSE` / `*LINEAR`, singlet or triplet) for HF/DFT single
  points
- Solvent via PCM (`*PCM` / `*PCMCAV`): 18 documented solvents, or a
  custom solvent (`.EPS`, `.EPSINF`, `.RSOLV`); HF/DFT only, as documented
- Run-mode toggles `.DIRECT` and `.PARALLEL`
- Total charge (written to the `.mol` file) and spin multiplicity, both
  taken from the molecule and editable. Open shells (HF and DFT) are
  written as high-spin restricted open-shell calculations
  (`*SCF INPUT` / `.DOUBLY OCCUPIED` / `.SINGLY OCCUPIED`). An
  electron-count consistency check is made; incompatible combinations
  (e.g. PCM with CC, properties with MP2) are rejected with an
  explanation instead of emitting invalid input
- Live preview of both files; saving writes the `.dal`/`.mol` pair

Only input syntax verified against the official Dalton manual is
generated — see [design.md](design.md) for the verified keyword table
and the features deliberately left out of this version.

## Usage

1. Load or build a molecule in MoleditPy.
2. Open **File → Export → Dalton Input (.dal/.mol)...**
3. Pick method, functional or CC model, basis set and job type; check
   charge and multiplicity, and set any properties, solvent, excitation or
   run-mode options.
4. Click **Save Input...** and choose the output file name; the
   `.mol` file is written next to the `.dal` file with the same base
   name.

Run the calculation with e.g. `dalton name` (the Dalton run script
picks up `name.dal` and `name.mol`).

## Development

```bash
python -m pytest tests/
```

The generator core (`dalton_input_generator/writer.py`) is pure
Python with no Qt dependency; golden tests cover both output files for
single-point, optimization, frequency, coupled-cluster, PCM, response
and property jobs.

## License

LGPL-3.0-or-later. Dalton itself is a separate program with its own
license; this plugin only writes input files for it.
