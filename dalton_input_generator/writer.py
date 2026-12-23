"""Dalton input writer.

Pure-Python generation (no Qt imports) of the two files a Dalton
calculation needs:

* ``<name>.dal`` -- the DALTON.INP-style keyword file
* ``<name>.mol`` -- the MOLECULE file (basis set + geometry)

Only syntax verified against the official Dalton manual is emitted;
see ``design.md`` at the repository root for the verified keyword table
and the list of deliberately excluded features. The module is named
``writer`` and exposes ``default_settings()`` to match the house
conventions of the other non-Pro input generator plugins (CP2K /
Quantum ESPRESSO / VASP input generators).
"""

from dataclasses import dataclass

# Element symbols in atomic-number order (index + 1 == Z).
ELEMENTS = (
    "H He Li Be B C N O F Ne Na Mg Al Si P S Cl Ar K Ca Sc Ti V Cr Mn Fe "
    "Co Ni Cu Zn Ga Ge As Se Br Kr Rb Sr Y Zr Nb Mo Tc Ru Rh Pd Ag Cd In "
    "Sn Sb Te I Xe Cs Ba La Ce Pr Nd Pm Sm Eu Gd Tb Dy Ho Er Tm Yb Lu Hf "
    "Ta W Re Os Ir Pt Au Hg Tl Pb Bi Po At Rn"
).split()

ATOMIC_NUMBERS = {symbol: z + 1 for z, symbol in enumerate(ELEMENTS)}

# Methods offered in the dialog. "MP2" is .HF + .MP2 in Dalton input;
# "CC" is .CC in **WAVE FUNCTIONS plus a model keyword in *CC INPUT.
METHODS = ("HF", "DFT", "MP2", "CC")

# Coupled-cluster models in *CC INPUT, spelled as in the manual's
# *CC INPUT reference (.CC(T) is the CCSD(T) keyword).
CC_MODELS = ("CC2", "CCSD", "CCSD(T)")
_CC_KEYWORDS = {"CC2": ".CC2", "CCSD": ".CCSD", "CCSD(T)": ".CC(T)"}

# DFT functionals, spelled as in the Dalton manual's "Combined
# functionals" reference (note CAMB3LYP, no hyphen). The manual's
# "B3LYP-G" is called B3LYPg in the program, which compares the whole name.
FUNCTIONALS = (
    "B3LYP",
    "B3LYPg",
    "BLYP",
    "BP86",
    "B3P86",
    "BPW91",
    "PBE",
    "PBE0",
    "KT1",
    "KT2",
    "KT3",
    "OLYP",
    "CAMB3LYP",
)

# Names written by earlier versions -> the name that Dalton reads.
_RENAMED_FUNCTIONALS = {"B3LYP-G": "B3LYPg"}

# Basis sets from the Dalton basis-set library list in the manual.
BASES = (
    "STO-3G",
    "3-21G",
    "6-31G",
    "6-31G*",
    "6-31G**",
    "6-31+G*",
    "6-31++G**",
    "6-311G",
    "6-311G**",
    "6-311++G**",
    "cc-pVDZ",
    "cc-pVTZ",
    "cc-pVQZ",
    "cc-pV5Z",
    "cc-pCVTZ",
    "cc-pCVQZ",
    "aug-cc-pVDZ",
    "aug-cc-pVTZ",
    "aug-cc-pVQZ",
    "aug-cc-pV5Z",
    "Ahlrichs-VDZ",
    "Ahlrichs-VTZ",
    "Sadlej-pVTZ",
)

# Job types: single point, geometry optimization, vibrational
# frequencies, optimization followed by frequencies.
JOBS = ("sp", "opt", "freq", "optfreq")

# Optional **PROPERTIES keywords (manual, **PROPERTIES reference).
# VIBANA is not listed here: it is driven by the job type.
PROPERTIES = (
    "SHIELD",
    "SPIN-S",
    "MAGNET",
    "POLARI",
    "ALPHA",
    "QUADRU",
    "NQCC",
    "DIPGRA",
)
_PROPERTY_KEYWORDS = {
    "SHIELD": ".SHIELD",
    "SPIN-S": ".SPIN-S",
    "MAGNET": ".MAGNET",
    "POLARI": ".POLARI",
    "ALPHA": ".ALPHA",
    "QUADRU": ".QUADRU",
    "NQCC": ".NQCC",
    "DIPGRA": ".DIPGRA",
}

# PCM solvents: display name -> Dalton *PCM .SOLVNT keyword
# (Dalton2018 manual, section 25.1.5).
PCM_SOLVENTS = {
    "Water": "WATER",
    "Methanol": "METHANOL",
    "Ethanol": "ETHANOL",
    "Chloroform": "CLFORM",
    "Dichloromethane": "METHYLCL",
    "1,2-Dichloroethane": "12DICLET",
    "Carbon tetrachloride": "TETRACLC",
    "Benzene": "BENZENE",
    "Toluene": "TOLUENE",
    "Chlorobenzene": "CLBENZ",
    "Nitromethane": "NITROMET",
    "n-Heptane": "N-EPTANE",
    "Cyclohexane": "CYCLOHEX",
    "Aniline": "ANILINE",
    "Acetone": "ACETONE",
    "THF": "TETHYDFU",
    "DMSO": "DIMETSOX",
    "Acetonitrile": "ACETONIT",
}


def default_settings():
    """Return the default settings as a plain dict (house convention)."""
    return {
        "method": "DFT",
        "functional": "B3LYP",
        "cc_model": "CCSD",
        "basis": "cc-pVDZ",
        "job": "sp",
        "charge": 0,
        "multiplicity": 1,
        "properties": [],
        "direct": False,
        "parallel": False,
        "solvent": "",
        "solvent_eps": 0.0,
        "solvent_eps_inf": 0.0,
        "solvent_radius": 0.0,
        "excitations": 0,
        "triplet_excitations": False,
        "title": "",
    }


def suggested_filename(settings=None):
    """Suggested output file name for the save dialog."""
    return "dalton.dal"


@dataclass
class DaltonSettings:
    """Settings for one Dalton calculation."""

    method: str = "DFT"
    functional: str = "B3LYP"
    cc_model: str = "CCSD"
    basis: str = "cc-pVDZ"
    job: str = "sp"
    charge: int = 0
    multiplicity: int = 1
    properties: tuple = ()
    direct: bool = False
    parallel: bool = False
    solvent: str = ""
    solvent_eps: float = 0.0  # the next three are for solvent "Custom"
    solvent_eps_inf: float = 0.0  # optical dielectric constant
    solvent_radius: float = 0.0  # Angstrom
    excitations: int = 0
    triplet_excitations: bool = False
    title: str = ""


@dataclass
class Atom:
    """One atom with Cartesian coordinates in Angstrom."""

    symbol: str
    x: float
    y: float
    z: float


def settings_from_dict(data):
    """Build DaltonSettings from a plain dict (unknown keys ignored)."""
    defaults = default_settings()
    merged = {**defaults, **{k: v for k, v in (data or {}).items()
                              if k in defaults}}
    merged["properties"] = tuple(merged["properties"] or ())
    merged["functional"] = _RENAMED_FUNCTIONALS.get(
        merged["functional"], merged["functional"]
    )
    return DaltonSettings(**merged)


def _normalize_atom(atom):
    """Accept Atom, dict, or (symbol, x, y, z) sequence; return Atom."""
    if isinstance(atom, Atom):
        return atom
    if isinstance(atom, dict):
        return Atom(
            str(atom["symbol"]),
            float(atom["x"]),
            float(atom["y"]),
            float(atom["z"]),
        )
    symbol, x, y, z = atom
    return Atom(str(symbol), float(x), float(y), float(z))


def is_ghost_label(label):
    """True for the XYZ Editor's ghost labels: ``H:``, ``H-Bq``, ``Bq``."""
    label = str(label).strip().upper()
    return label == "BQ" or label.endswith((":", "-BQ"))


def refuse_ghosts(symbols):
    """Raise ValueError when *symbols* has a ghost atom, which is not written."""
    ghosts = [str(symbol) for symbol in symbols if is_ghost_label(symbol)]
    if ghosts:
        raise ValueError(
            f"The molecule has {len(ghosts)} ghost atom(s) ({ghosts[0]}), which this "
            "plugin cannot write. Remove them in the XYZ Editor."
        )


def _canonical_symbol(symbol):
    refuse_ghosts([symbol])
    symbol = symbol.strip()
    canon = symbol[:1].upper() + symbol[1:2].lower()
    if canon not in ATOMIC_NUMBERS:
        raise ValueError(f"Unknown element symbol: {symbol!r}")
    return canon


def _electron_count(atoms, settings):
    """Number of electrons of the molecule with its charge."""
    return (
        sum(ATOMIC_NUMBERS[_canonical_symbol(a.symbol)] for a in atoms)
        - settings.charge
    )


def _check_frequencies(settings):
    """Refuse frequencies where Dalton has no analytic Hessian.

    MP2 ends normally without any frequency; the others stop, for
    "optfreq" only after the whole optimization.
    """
    if settings.job not in ("freq", "optfreq"):
        return
    if settings.method not in ("HF", "DFT"):
        reason = f"for {settings.method}"
    elif settings.solvent:
        reason = "with a PCM solvent"
    elif settings.multiplicity != 1:
        reason = "for open shells"
    elif settings.method == "DFT" and settings.functional == "CAMB3LYP":
        reason = "for CAMB3LYP"
    else:
        return
    raise ValueError(
        f"Dalton cannot calculate frequencies {reason}: it has no analytic "
        "Hessian there. Closed-shell HF and DFT without a solvent are possible"
    )


def validate(atoms, settings):
    """Raise ValueError on any unsupported or inconsistent request."""
    if settings.method not in METHODS:
        raise ValueError(f"Unsupported method: {settings.method!r}")
    if settings.method == "DFT" and settings.functional not in FUNCTIONALS:
        raise ValueError(f"Unsupported functional: {settings.functional!r}")
    if settings.method == "CC" and settings.cc_model not in CC_MODELS:
        raise ValueError(f"Unsupported CC model: {settings.cc_model!r}")
    if settings.basis not in BASES:
        raise ValueError(f"Unsupported basis set: {settings.basis!r}")
    if settings.job not in JOBS:
        raise ValueError(f"Unsupported job type: {settings.job!r}")
    if settings.multiplicity < 1:
        raise ValueError("Multiplicity must be >= 1")
    if settings.multiplicity != 1 and settings.method in ("MP2", "CC"):
        # CC stops for open shells. MP2 runs, but freezes the singly
        # occupied orbitals, which is not the usual open-shell MP2.
        raise ValueError(
            f"{settings.method} is offered for closed shells "
            "(multiplicity 1) only. Use HF or DFT for open shells"
        )
    for prop in settings.properties:
        if prop not in PROPERTIES:
            raise ValueError(f"Unsupported property: {prop!r}")
    if settings.properties and settings.method not in ("HF", "DFT"):
        raise ValueError(
            "**PROPERTIES options other than frequencies require HF or DFT"
        )
    if settings.properties and settings.job not in ("sp", "freq"):
        raise ValueError(
            "**PROPERTIES options require a single-point or frequency job"
        )
    if settings.solvent:
        if settings.solvent not in PCM_SOLVENTS and settings.solvent != "Custom":
            raise ValueError(f"Unsupported PCM solvent: {settings.solvent!r}")
        if settings.solvent == "Custom" and settings.solvent_eps <= 1.0:
            raise ValueError(
                "A custom PCM solvent needs a dielectric constant > 1"
            )
        if settings.solvent == "Custom" and settings.solvent_eps_inf < 1.0:
            raise ValueError(
                "A custom PCM solvent needs an optical dielectric constant "
                ">= 1 (the square of the refractive index)"
            )
        if settings.solvent == "Custom" and settings.solvent_radius <= 0.0:
            raise ValueError(
                "A custom PCM solvent needs a solvent radius > 0 (Angstrom)"
            )
        if settings.method == "CC":
            raise ValueError("PCM is implemented for HF/DFT/MCSCF, not CC")
    _check_frequencies(settings)
    if settings.excitations < 0:
        raise ValueError("Number of excitations must be >= 0")
    if settings.excitations:
        if settings.job != "sp":
            raise ValueError("Excitation energies require a single-point job")
        if settings.method not in ("HF", "DFT"):
            raise ValueError(
                "Linear-response excitations are offered for HF/DFT only"
            )
        if settings.properties:
            raise ValueError(
                "Excitations use **RESPONSE; do not combine with "
                "**PROPERTIES options"
            )
    if not atoms:
        raise ValueError("At least one atom is required")
    electrons = _electron_count(atoms, settings)
    unpaired = settings.multiplicity - 1
    if electrons - unpaired < 0 or (electrons - unpaired) % 2:
        raise ValueError(
            f"Charge {settings.charge} and multiplicity "
            f"{settings.multiplicity} are inconsistent with "
            f"{electrons} electrons"
        )


def generate_dal(settings, atoms=()):
    """Return the text of the .dal (DALTON.INP) file.

    An open shell needs *atoms*: its occupation is written out.
    """
    lines = ["**DALTON INPUT"]
    if settings.excitations:
        # Manual example for excitation energies (linear response).
        lines.append(".RUN RESPONSE")
    elif settings.job in ("opt", "optfreq"):
        # Manual example: .OPTIMIZE in **DALTON INPUT starts a geometry
        # optimization (no .RUN WAVE FUNCTIONS line in that example).
        lines.append(".OPTIMIZE")
    elif settings.job == "freq" or settings.properties:
        # Manual examples for vibrational frequencies and for
        # **PROPERTIES runs (e.g. nuclear shieldings).
        lines.append(".RUN PROPERTIES")
    else:
        lines.append(".RUN WAVE FUNCTIONS")
    if settings.direct:
        lines.append(".DIRECT")
    if settings.parallel:
        lines.append(".PARALLEL")
    if settings.solvent:
        # PCM input lives in the **DALTON INPUT module (Dalton2018
        # manual ch. 14): *PCM with .SOLVNT (or the constants of a custom
        # solvent), followed directly by *PCMCAV (default cavity).
        lines.append("*PCM")
        if settings.solvent == "Custom":
            lines.append(".EPS")
            lines.append(f" {settings.solvent_eps:g}")
            lines.append(".EPSINF")
            lines.append(f" {settings.solvent_eps_inf:g}")
            lines.append(".RSOLV")
            lines.append(f" {settings.solvent_radius:g}")
        else:
            lines.append(".SOLVNT")
            # Dalton reads exactly the first 8 characters of this line,
            # so the name must start in column 1.
            lines.append(PCM_SOLVENTS[settings.solvent])
        if settings.excitations:
            # A vertical excitation: only the electrons of the solvent follow.
            lines.append(".NEQRSP")
        lines.append("*PCMCAV")
    lines.append("**WAVE FUNCTIONS")
    if settings.method == "DFT":
        lines.append(".DFT")
        lines.append(f" {settings.functional}")
    elif settings.method == "CC":
        lines.append(".CC")
        lines.append("*CC INPUT")
        lines.append(_CC_KEYWORDS[settings.cc_model])
    else:
        lines.append(".HF")
        if settings.method == "MP2":
            lines.append(".MP2")
    if settings.multiplicity != 1:
        # High-spin restricted open shell. One number each, because the
        # .mol file has Nosymmetry. Both are needed: with .SINGLY OCCUPIED
        # alone Dalton takes the number of doubly occupied orbitals as 0.
        atoms = [_normalize_atom(a) for a in atoms]
        if not atoms:
            raise ValueError("An open shell needs the atoms to count electrons")
        unpaired = settings.multiplicity - 1
        doubly = (_electron_count(atoms, settings) - unpaired) // 2
        lines.append("*SCF INPUT")
        lines.append(".DOUBLY OCCUPIED")
        lines.append(f" {doubly}")
        lines.append(".SINGLY OCCUPIED")
        lines.append(f" {unpaired}")
    if settings.excitations:
        lines.append("**RESPONSE")
        if settings.triplet_excitations:
            lines.append(".TRPFLG")
        lines.append("*LINEAR")
        lines.append(".SINGLE RESIDUE")
        lines.append(".DIPLEN")
        lines.append(".ROOTS")
        lines.append(f" {settings.excitations}")
    elif settings.job in ("freq", "optfreq") or settings.properties:
        # **PROPERTIES is evaluated at the (optimized) geometry.
        lines.append("**PROPERTIES")
        if settings.job in ("freq", "optfreq"):
            lines.append(".VIBANA")
        for prop in settings.properties:
            lines.append(_PROPERTY_KEYWORDS[prop])
    lines.append("**END OF DALTON INPUT")
    return "\n".join(lines) + "\n"


def generate_mol(atoms, settings):
    """Return the text of the .mol (MOLECULE) file."""
    atoms = [_normalize_atom(a) for a in atoms]
    validate(atoms, settings)
    # Group atoms by element, preserving first-appearance order, as the
    # MOLECULE format requires one block per atom type.
    groups = {}
    order = []
    for atom in atoms:
        symbol = _canonical_symbol(atom.symbol)
        if symbol not in groups:
            groups[symbol] = []
            order.append(symbol)
        groups[symbol].append(atom)
    title = settings.title or "Generated by MoleditPy Dalton Input Generator"
    lines = [
        "BASIS",
        settings.basis,
        title,
        "Generated by MoleditPy Dalton Input Generator",
        f"Atomtypes={len(order)} Charge={settings.charge} "
        "Nosymmetry Angstrom",
    ]
    for symbol in order:
        members = groups[symbol]
        lines.append(
            f"Charge={ATOMIC_NUMBERS[symbol]:.1f} Atoms={len(members)}"
        )
        for atom in members:
            lines.append(
                f"{symbol:<2} {atom.x:12.6f} {atom.y:12.6f} {atom.z:12.6f}"
            )
    return "\n".join(lines) + "\n"


def generate_inputs(atoms, settings, basename="dalton"):
    """Return {filename: text} for the .dal/.mol pair."""
    atoms = [_normalize_atom(a) for a in atoms]
    validate(atoms, settings)
    return {
        f"{basename}.dal": generate_dal(settings, atoms),
        f"{basename}.mol": generate_mol(atoms, settings),
    }
