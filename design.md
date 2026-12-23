# Design notes — Dalton Input Generator v0.1.0

Scope rule: **famous features only, and only syntax verified against
the Dalton manual.** Anything not verified is excluded (listed at the
bottom), never guessed.

Primary sources (Dalton manual, mirrored HTML edition of the official
manual at lct.jussieu.fr, plus the Dalton2018 manual PDF
(formerly on daltonprogram.org — the domain has been parked since
2026-11 and now serves a lander page; the PDF was read via the
GitHub mirror linked below):

- Wave-function input examples — https://www.lct.jussieu.fr/pagesperso/reinh/labo/manuals/Dalton-2.0/HTMLmanual/node35.html
- The MOLECULE input file — https://www.lct.jussieu.fr/pagesperso/reinh/labo/manuals/Dalton-2.0/HTMLmanual/node27.html
- Combined DFT functionals — https://www.lct.jussieu.fr/pagesperso/reinh/labo/manuals/Dalton-2.0/HTMLmanual/node149.html
- Vibrational frequencies — https://www.lct.jussieu.fr/pagesperso/reinh/labo/manuals/Dalton-2.0/HTMLmanual/node49.html
- Equilibrium geometries (optimization + properties) — https://www.lct.jussieu.fr/pagesperso/reinh/labo/manuals/Dalton-2.0/HTMLmanual/node38.html
- Dalton2018 manual, ch. 4–5 (MOLECULE/DALTON.INP structure, `.SPIN MULTIPLICITY` example) — https://github.com/zifn/qchem_nitrobenzene/raw/refs/heads/master/dalton2018manual.pdf

Expansion sources (same manual mirror unless noted):

- Coupled cluster chapter — …/node201.html; `*CC INPUT` reference — …/node202.html; multi-model CC example — …/node104.html
- Basis-set library list — …/node137.html
- `**PROPERTIES` reference — …/node164.html
- Direct methods — …/node82.html; parallel methods — …/node83.html
- Linear response (excitation energies) — …/node78.html and …/node189.html
- PCM — Dalton2018 manual PDF, ch. 14 and §25.1.5/§25.1.6 (`*PCM` / `*PCMCAV`)

## Verified: `.dal` file

| Construct | Manual evidence |
|---|---|
| File starts with `**DALTON INPUT` | all manual examples |
| `.RUN WAVE FUNCTIONS` in `**DALTON INPUT` for a single point | minimal SCF example, verbatim |
| `.OPTIMIZE` in `**DALTON INPUT` for geometry optimization (no `.RUN` line in that example) | DFT B3LYP optimization example, verbatim |
| `**WAVE FUNCTIONS` section | all examples |
| `.HF` for Hartree–Fock | minimal SCF example |
| `.MP2` directly after `.HF` for MP2 | minimal MP2 example, verbatim |
| `.DFT` followed by the functional name alone on the next line (one leading space) | B3LYP optimization example, verbatim |
| Functionals `B3LYP`, `BLYP`, `BP86`, `PBE`, `PBE0`, `KT3`, `CAMB3LYP` | "Combined functionals" reference page (note: Dalton spells the CAM functional `CAMB3LYP`, no hyphen) |
| Frequencies: `.RUN PROPERTIES` + `**PROPERTIES` + `.VIBANA` | vibrational-frequencies example, verbatim |
| Optimization + frequencies: `.OPTIMIZE` … `**PROPERTIES` / `.VIBANA` (properties evaluated at the optimized geometry) | equilibrium-geometries example, verbatim |
| Open shell (HF, DFT): `*SCF INPUT` / `.DOUBLY OCCUPIED` / n / `.SINGLY OCCUPIED` / multiplicity - 1 | Dalton2020 manual, `*SCF INPUT` reference and the high-spin open-shell DFT example ("We need to specify the number of singly as well as doubly occupied orbitals"). One number each because of `Nosymmetry`. With `.SINGLY OCCUPIED` alone the number of doubly occupied orbitals stays 0 (`DALTON/sirius/sirinp.F`). `.SPIN MULTIPLICITY` belongs to `*CONFIGURATION INPUT` (MCSCF) and is refused here |
| File ends with `**END OF DALTON INPUT` | most manual examples (a few old ones use `*END OF INPUT`; the long form is the current canonical terminator) |

The `**INTEGRALS` module exists in the manual but no keywords are
needed for this scope, so no `**INTEGRALS` section is emitted
(integrals use Dalton defaults).

## Verified: `.mol` file

| Construct | Manual evidence |
|---|---|
| First line `BASIS`, basis-set name on the next line | MOLECULE chapter examples |
| Two free-text comment lines follow | MOLECULE chapter ("two arbitrary title lines") |
| `Atomtypes=<n>` on the header line | MOLECULE chapter, water example |
| `Charge=<total>` on the header line for a charged molecule | MOLECULE chapter, H2O2+ Z-matrix example (`Atomtypes=3 Charge=2 Nosymmetry`) |
| `Nosymmetry` keyword on the header line | same example |
| `Angstrom` keyword on the header line (coordinates in Å instead of the default bohr) | MOLECULE chapter / Dalton2020 sample outputs (`AtomTypes=… NoSymmetry Angstrom`) |
| One block per element: header `Charge=<Z>.0 Atoms=<count>`, then atom lines `Sym x y z` | water example, verbatim (`Charge=8.0 Atoms=1`, `Charge=1.0 Atoms=2`) |
| Basis names `STO-3G`, `6-31G*`, `6-31G**`, `cc-pVDZ`, `cc-pVTZ`, `aug-cc-pVDZ`, `aug-cc-pVTZ` | basis-library names used in manual examples (`6-31G**` water example; `aug-cc-pVDZ` single-file example; `STO-3G` pre-optimization example) |

Atoms are grouped by element in first-appearance order because the
format defines one block per atom type; symmetry is always switched
off (`Nosymmetry`) because editor geometries must be used exactly as
given — Dalton's automatic symmetry detection could otherwise drop
symmetry-equivalent atoms from the input.

Charge/multiplicity consistency (electron count vs. unpaired
electrons) is validated in Python before anything is written. Open
shells are refused for CC (Dalton stops) and for MP2 (Dalton freezes the
singly occupied orbitals, `*MP2 INPUT` reference).

## Verified: expansion (famous features pass)

| Construct | Manual evidence |
|---|---|
| CC: `.CC` in `**WAVE FUNCTIONS`, then `*CC INPUT` with one model keyword | CC chapter (node201) and `*CC INPUT` reference (node202) |
| CC models `.CC2`, `.CCSD`, `.CC(T)` (`.CC(T)` is Dalton's spelling of CCSD(T)) | node202; the multi-model example (node104) runs `.CCSD` and `.CC(T)` in one file, so the keywords coexist as alternatives |
| Functionals extended to the full documented combined list: adds `B3LYP-G` (written as `B3LYPg`, its name in `DALTON/dft/fun-gga.c`; Dalton compares the whole name), `B3P86`, `BPW91`, `KT1`, `KT2`, `OLYP` (13 total) | combined-functionals page (node149) — the page's complete list is BLYP, B3LYP, B3LYP-G, BP86, B3P86, CAMB3LYP, KT1, KT2, KT3, OLYP, PBE0, PBE, BPW91 |
| Basis sets extended from the documented basis-library list: adds `3-21G`, `6-31G`, `6-31+G*`, `6-31++G**`, `6-311G`, `6-311G**`, `6-311++G**`, `cc-pVQZ`, `cc-pV5Z`, `cc-pCVTZ`, `cc-pCVQZ`, `aug-cc-pVQZ`, `aug-cc-pV5Z`, `Ahlrichs-VDZ`, `Ahlrichs-VTZ`, `Sadlej-pVTZ` (23 total) | basis-library page (node137) |
| Properties in `**PROPERTIES`: `.SHIELD` (NMR shielding — the documented spelling is `.SHIELD`, not `.SHIELDING`), `.SPIN-S`, `.MAGNET`, `.POLARI`, `.ALPHA`, `.QUADRU`, `.NQCC`, `.DIPGRA` | `**PROPERTIES` reference (node164) |
| `.DIRECT` and `.PARALLEL` in `**DALTON INPUT` | direct-methods (node82) and parallel-methods (node83) pages, verbatim examples |
| PCM: `*PCM` in `**DALTON INPUT` with `.SOLVNT` + solvent keyword on the next line, starting in column 1 (Dalton reads the first 8 characters as they are), or `.EPS`, `.EPSINF` and `.RSOLV` (Angstrom) for a custom solvent: `sirpcm.F` stops without a solvent name when EPS or RSOLV is missing; `.NEQRSP` is added for excitation energies; followed directly by `*PCMCAV` (empty = default cavity) | Dalton2018 manual ch. 14, §25.1.5/§25.1.6 |
| PCM solvent keywords (18): WATER, METHANOL, ETHANOL, CLFORM, METHYLCL, 12DICLET, TETRACLC, BENZENE, TOLUENE, CLBENZ, NITROMET, N-EPTANE, CYCLOHEX, ANILINE, ACETONE, TETHYDFU, DIMETSOX, ACETONIT | Dalton2018 §25.1.5 solvent table |
| Excitations: `.RUN RESPONSE` in `**DALTON INPUT`; `**RESPONSE` / `*LINEAR` / `.SINGLE RESIDUE` / `.DIPLEN` / `.ROOTS` + count; `.TRPFLG` for triplet excitations | linear-response pages (node78, node189); Dalton2018 ch. 14 example (`.ROOTS` takes one number per symmetry — the `.mol` file always uses `Nosymmetry`, so a single number is correct) |

Documented scope limits enforced by validation: PCM is implemented
in Dalton for HF/DFT/MCSCF, so it is rejected for MP2/CC here;
properties are offered on the plain HF/DFT SCF route (not the MP2/CC
property routes, which need extra modules); excitations are offered
for HF/DFT single points only and are not combined with the
properties block; frequencies are refused where Dalton has no analytic
Hessian (MP2, CC, PCM, open shells, CAMB3LYP).

## Alignment with the non-Pro input generators

Reference plugins studied (registry `plugins.json` in
HiroYokoyama/moleditpy-plugins, cloned read-only): the repo-based
semver generators **CP2K** (0.12.0), **Quantum ESPRESSO** (0.14.0) and
**VASP** (0.11.0) — the direct analogues of this plugin — plus the
older single-file generators (Psi4, NWChem, MOPAC, Gaussian/GAMESS
non-Pro) for contrast.

Aligned with the repo-based generators:

- Package form (not single-file): pure-Python `writer.py` with
  `default_settings()` and `suggested_filename()`, Qt dialog in
  `main_dialog.py` — the siblings' module layout.
- `PLUGIN_CATEGORY = "Export"`, `PLUGIN_TAGS = ["DFT", "Generator"]`,
  `PLUGIN_DEPENDENCIES = ["numpy", "pyvista", "rdkit"]` (same values
  as CP2K/QE/VASP).
- Registration via `context.add_export_action("Dalton Input
  (.dal/.mol)...", ...)` in `initialize()` (File → Export menu), not
  an Extensions-menu action.
- Non-modal singleton dialog: `WINDOW_ID` +
  `context.get_window`/`register_window`, constructed with a shared
  `persistent_settings` dict, a `get_molecule` callback reading
  `context.current_molecule` (property, with the
  `mw.current_mol` fallback the siblings use), and a `mark_modified`
  callback; settings persist across dialog opens.
- `run(main_window)` entry point alongside `initialize(context)`, and
  `register_save_handler` / `register_load_handler` /
  `register_document_reset_handler` for document state.
- Dialog chrome: `QDialogButtonBox` with **Save Input...** /
  **Copy** / Close buttons, live preview pane, save through
  `QFileDialog.getSaveFileName(..., writer.suggested_filename(settings))`.

Deliberate differences (kept, with reason):

- No `cluster_link.py` / "Submit to Cluster..." button: cluster
  submission goes through the Job Manager plugin, and wiring Dalton
  jobs into it is out of scope for v0.1.0.
- `PLUGIN_SUPPORTED_PYTHON_VERSION` and `PLUGIN_LICENSE` are kept in
  `__init__.py`: the sibling packages omit them there, but the
  registry metadata carries them and the Molden Analyzer template
  sets the precedent of declaring them in the package.
- Settings are a typed `DaltonSettings` dataclass in `writer.py`
  (with `settings_from_dict()` bridging the siblings' dict-based
  persistent-settings pattern): the dataclass keeps the two-file
  generator's validation in one place.
- Two-file save and two-file preview: Dalton always needs the
  `.dal`/`.mol` pair, unlike the single-file siblings; the preview
  shows both files under `===== name =====` headers and saving writes
  both from one dialog action.
- Dialog size 900×700 instead of the siblings' 940×720: the Dalton
  option set is smaller; the layout follows the same form.

## Excluded (unverified or out of famous scope)

- `M06-2X` and other Minnesota functionals, the `B98`/`B97` series,
  and double hybrids (`B2PLYP`): checked against Dalton's documented
  combined-functionals list (node149) — they are **not in it**, so
  they stay excluded.
- ANO basis sets: in Dalton's library, but the manual requires the
  `ATOMBASIS` per-atom form for them; this generator emits the common
  `BASIS` form only. Sapporo sets: not in Dalton's documented
  basis-library list (node137).
- A `.DIPOLE` properties keyword: none exists in the `**PROPERTIES`
  reference (node164) — the dipole moment is part of the default SCF
  output, so there is nothing to emit.
- `.RAMAN` / `.VCD` / `.ECD` and the SOPPA/CC property routes:
  documented, but they need extra modules/settings beyond the famous
  minimal form used here.
- PCM for MP2/CC (not implemented for them in Dalton), the older
  SCRF `*SOLVENT` route (superseded by `*PCM` in the current manual).
- `.DFT` via `*DFT INPUT` / `.FUNC`, `GGAKey` hand-built functionals.
- MCSCF/CASSCF, relativistic options, Z-matrix (`.mol` `ZMAT`) input,
  `ATOMBASIS` per-atom basis sets.
- Old-style `**FINAL` section name and `.MINIMIZE` / `.WALK`
  optimizers — superseded by `.OPTIMIZE` + `**PROPERTIES` in the
  current manual examples.
