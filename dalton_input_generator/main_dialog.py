"""Main dialog for the Dalton Input Generator plugin.

Follows the house conventions of the other non-Pro input generator
plugins (CP2K / Quantum ESPRESSO / VASP): the dialog is constructed
with ``persistent_settings`` (a dict shared with the plugin module),
a ``get_molecule`` callback and a ``mark_modified`` callback, is shown
non-modally, keeps its settings through ``apply_settings()``, and uses
a QDialogButtonBox with "Save Input...", "Copy" and Close buttons.
"""

import logging
import os

from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QFileDialog,
    QFormLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QMessageBox,
    QPlainTextEdit,
    QSpinBox,
    QVBoxLayout,
)
from PySide6.QtCore import QEvent, Qt

from . import writer
from .writer import Atom, DaltonSettings

_JOB_LABELS = {
    "Single point": "sp",
    "Geometry optimization": "opt",
    "Vibrational frequencies": "freq",
    "Optimization + frequencies": "optfreq",
}


def atom_symbol(atom):
    """Element of an RDKit atom, or its label when it is a ghost atom."""
    if atom.HasProp("custom_symbol"):
        label = atom.GetProp("custom_symbol").strip()
        if writer.is_ghost_label(label):
            return label
    return atom.GetSymbol()


def _atoms_from_rdkit(molecule):
    """Atoms of an RDKit molecule; empty without 3D coordinates."""
    try:
        conformer = molecule.GetConformer()
        atoms = []
        for atom in molecule.GetAtoms():
            pos = conformer.GetAtomPosition(atom.GetIdx())
            atoms.append(
                Atom(atom_symbol(atom), float(pos.x), float(pos.y),
                     float(pos.z))
            )
        return atoms
    except Exception as exc:
        logging.warning("Dalton Input Generator: no coordinates: %s", exc)
        return []


def charge_and_multiplicity(molecule):
    """(charge, multiplicity) of an RDKit molecule, or None if unreadable.

    The multiplicity comes from the radical electrons; the electron count
    settles what they leave open.
    """
    try:
        charge = electrons = unpaired = 0
        for atom in molecule.GetAtoms():
            if writer.is_ghost_label(atom_symbol(atom)):
                continue  # neither nucleus nor electrons
            charge += atom.GetFormalCharge()
            electrons += atom.GetAtomicNum()
            unpaired += atom.GetNumRadicalElectrons()
        electrons -= charge
        if (electrons - unpaired) % 2:
            unpaired = unpaired - 1 if unpaired else 1
        return int(charge), int(unpaired) + 1
    except Exception:
        return None


def charge_signature(molecule):
    """What the charge and multiplicity depend on; None if unreadable.

    Lists, not tuples, so that it compares equal after a project was
    saved and loaded.
    """
    try:
        return [
            [
                0 if writer.is_ghost_label(atom_symbol(atom))
                else int(atom.GetAtomicNum()),
                int(atom.GetFormalCharge()),
                int(atom.GetNumRadicalElectrons()),
            ]
            for atom in molecule.GetAtoms()
        ]
    except Exception:
        return None


def atoms_from_molecule(molecule):
    """Extract a list of Atom (Angstrom) from a host molecule object."""
    if molecule is None:
        return []
    if hasattr(molecule, "GetAtoms"):
        # MoleditPy hands over an RDKit molecule.
        return _atoms_from_rdkit(molecule)
    raw_atoms = getattr(molecule, "atoms", None)
    if raw_atoms is None and isinstance(molecule, dict):
        raw_atoms = molecule.get("atoms", [])
    atoms = []
    for raw in raw_atoms or []:
        if isinstance(raw, dict):
            symbol = raw.get("symbol") or raw.get("element")
            coords = raw.get("position") or raw.get("coords") or (
                raw.get("x"),
                raw.get("y"),
                raw.get("z"),
            )
        else:
            symbol = getattr(raw, "symbol", None) or getattr(
                raw, "element", None
            )
            coords = (
                getattr(raw, "position", None)
                or getattr(raw, "coords", None)
                or (getattr(raw, "x"), getattr(raw, "y"), getattr(raw, "z"))
            )
        if symbol is None or coords is None:
            continue
        atoms.append(
            Atom(str(symbol), float(coords[0]), float(coords[1]),
                 float(coords[2]))
        )
    return atoms


def _without_suffix(name):
    """Drop .dal or .mol only: any other dot belongs to the name."""
    base, suffix = os.path.splitext(name)
    return base if suffix.lower() in (".dal", ".mol") else name


def _number(edit):
    """Number typed in a line edit, 0 if there is none."""
    try:
        return float(edit.text().strip() or 0.0)
    except ValueError:
        return 0.0


class DaltonInputDialog(QDialog):
    """Dialog that previews and saves a Dalton .dal/.mol pair."""

    def __init__(
        self,
        parent=None,
        persistent_settings=None,
        get_molecule=None,
        mark_modified=None,
        context=None,
    ):
        super().__init__(parent)
        self.setWindowTitle("Dalton Input Generator")
        self.resize(900, 700)
        self.persistent_settings = (
            persistent_settings if persistent_settings is not None else {}
        )
        self._get_molecule = get_molecule
        self._mark_modified = mark_modified
        self._context = context
        molecule = get_molecule() if get_molecule is not None else None
        self._atoms = atoms_from_molecule(molecule)
        self._loaded_state = (self._atoms, charge_signature(molecule))
        self._charge_signature = None
        self._new_project = False

        self._method = QComboBox()
        self._method.addItems(list(writer.METHODS))
        self._functional = QComboBox()
        self._functional.addItems(list(writer.FUNCTIONALS))
        self._cc_model = QComboBox()
        self._cc_model.addItems(list(writer.CC_MODELS))
        self._basis = QComboBox()
        self._basis.addItems(list(writer.BASES))
        self._basis.setEditable(True)
        self._job = QComboBox()
        self._job.addItems(list(_JOB_LABELS))
        self._charge = QSpinBox()
        self._charge.setRange(-10, 10)
        self._multiplicity = QSpinBox()
        self._multiplicity.setRange(1, 10)
        self._properties = QListWidget()
        for prop in writer.PROPERTIES:
            item = QListWidgetItem(prop)
            item.setFlags(item.flags() | Qt.ItemFlag.ItemIsUserCheckable)
            item.setCheckState(Qt.CheckState.Unchecked)
            self._properties.addItem(item)
        self._properties.setMaximumHeight(110)
        self._direct = QCheckBox("Direct SCF (.DIRECT)")
        self._parallel = QCheckBox("Parallel (.PARALLEL)")
        self._solvent = QComboBox()
        self._solvent.addItems(["(none)", *writer.PCM_SOLVENTS, "Custom"])
        self._solvent_eps = QLineEdit()
        self._solvent_eps.setPlaceholderText("dielectric constant, e.g. 78.5")
        self._solvent_eps_inf = QLineEdit()
        self._solvent_eps_inf.setPlaceholderText(
            "square of the refractive index, e.g. 1.78"
        )
        self._solvent_radius = QLineEdit()
        self._solvent_radius.setPlaceholderText(
            "solvent radius in Angstrom, e.g. 1.385"
        )
        self._excitations = QSpinBox()
        self._excitations.setRange(0, 50)
        self._triplet = QCheckBox("Triplet excitations (.TRPFLG)")
        self._basename = QLineEdit("dalton")
        self._preview = QPlainTextEdit()
        self._preview.setReadOnly(True)
        self._status = QLabel()
        self._molecule_note = QLabel()
        self._molecule_note.setWordWrap(True)
        self._molecule_note.setStyleSheet("color: #b35900;")
        self._molecule_note.hide()

        form = QFormLayout()
        form.addRow("Method", self._method)
        form.addRow("Functional", self._functional)
        form.addRow("CC model", self._cc_model)
        form.addRow("Basis set", self._basis)
        form.addRow("Job type", self._job)
        form.addRow("Charge", self._charge)
        form.addRow("Multiplicity", self._multiplicity)
        form.addRow("Properties", self._properties)
        form.addRow("Run mode", self._direct)
        form.addRow("", self._parallel)
        form.addRow("PCM solvent", self._solvent)
        form.addRow("Custom epsilon", self._solvent_eps)
        form.addRow("Custom optical epsilon", self._solvent_eps_inf)
        form.addRow("Custom solvent radius", self._solvent_radius)
        form.addRow("Excitations (roots)", self._excitations)
        form.addRow("", self._triplet)
        form.addRow("File name", self._basename)

        buttons = QDialogButtonBox()
        self.save_button = buttons.addButton(
            "Save Input...", QDialogButtonBox.ButtonRole.AcceptRole
        )
        self.copy_button = buttons.addButton(
            "Copy", QDialogButtonBox.ButtonRole.ActionRole
        )
        buttons.addButton(QDialogButtonBox.StandardButton.Close)
        self.save_button.clicked.connect(self._save)
        self.copy_button.clicked.connect(self._copy)
        buttons.rejected.connect(self.reject)

        layout = QVBoxLayout(self)
        layout.addLayout(form)
        layout.addWidget(QLabel("Preview"))
        layout.addWidget(self._preview)
        layout.addWidget(self._status)
        layout.addWidget(self._molecule_note)
        layout.addWidget(buttons)

        for widget in (
            self._method,
            self._functional,
            self._cc_model,
            self._basis,
            self._job,
            self._solvent,
        ):
            widget.currentTextChanged.connect(self._refresh)
        for widget in (self._charge, self._multiplicity, self._excitations):
            widget.valueChanged.connect(self._refresh)
        for widget in (self._direct, self._parallel, self._triplet):
            widget.stateChanged.connect(self._refresh)
        self._properties.itemChanged.connect(self._refresh)
        self._solvent_eps.textChanged.connect(self._refresh)
        self._solvent_eps_inf.textChanged.connect(self._refresh)
        self._solvent_radius.textChanged.connect(self._refresh)
        self._basename.textChanged.connect(self._refresh)
        self._solvent.currentTextChanged.connect(self._sync_controls)
        self._method.currentTextChanged.connect(self._sync_controls)
        self.apply_settings(self.persistent_settings)
        self._take_charge(molecule)
        self._sync_controls()
        self._refresh()

    # -- molecule ----------------------------------------------------

    def _take_charge(self, molecule):
        """Set charge and multiplicity unless they were set for these atoms.

        The values in the dialog belong to the molecule they were last used
        for, and are kept for that one only.
        """
        signature = charge_signature(molecule) if self._atoms else None
        if signature is not None and signature != self._charge_signature:
            derived = charge_and_multiplicity(molecule)
            if derived is not None:
                self._charge.setValue(derived[0])
                self._multiplicity.setValue(derived[1])
        self._charge_signature = signature

    def follow_molecule(self):
        """Take over the editor's molecule if it is not the one shown any more.

        Nothing tells the dialog about an edit in the main window, so this
        runs when the window becomes active, from the menu and before saving.
        """
        if self._get_molecule is None:
            return
        molecule = self._get_molecule()
        state = (atoms_from_molecule(molecule), charge_signature(molecule))
        gone = not state[0] and bool(self._atoms) and not self._new_project
        self._molecule_note.setText(
            "MoleditPy has no 3D molecule now. The input still has the earlier one."
            if gone
            else ""
        )
        self._molecule_note.setVisible(gone)
        if gone or (state == self._loaded_state and not self._new_project):
            return
        self._loaded_state = state
        self._new_project = False
        self._atoms = state[0]
        self._take_charge(molecule)
        self._refresh()

    def project_loaded(self, settings):
        """Show the settings of a project whose molecule is still to come."""
        self.apply_settings(settings)
        self._new_project = True

    def event(self, event):
        """Coming back from the main window: show the molecule as it is now."""
        handled = super().event(event)
        if (
            event.type() == QEvent.Type.WindowActivate
            and hasattr(self, "_new_project")
            and self.isVisible()
        ):
            self.follow_molecule()
        return handled

    # -- settings ----------------------------------------------------

    def apply_settings(self, settings) -> None:
        """Apply a settings dict (merged over the writer defaults)."""
        # The atoms that the charge and multiplicity below were set for.
        self._charge_signature = (settings or {}).get("charge_mult_atoms")
        merged = writer.settings_from_dict(
            {**writer.default_settings(), **(settings or {})}
        )
        self._method.setCurrentText(merged.method)
        self._functional.setCurrentText(merged.functional)
        self._cc_model.setCurrentText(merged.cc_model)
        self._basis.setCurrentText(merged.basis)
        label = next(
            text for text, value in _JOB_LABELS.items()
            if value == merged.job
        )
        self._job.setCurrentText(label)
        self._charge.setValue(merged.charge)
        self._multiplicity.setValue(merged.multiplicity)
        for index in range(self._properties.count()):
            item = self._properties.item(index)
            item.setCheckState(
                Qt.CheckState.Checked
                if item.text() in merged.properties
                else Qt.CheckState.Unchecked
            )
        self._direct.setChecked(merged.direct)
        self._parallel.setChecked(merged.parallel)
        self._solvent.setCurrentText(merged.solvent or "(none)")
        for edit, value in (
            (self._solvent_eps, merged.solvent_eps),
            (self._solvent_eps_inf, merged.solvent_eps_inf),
            (self._solvent_radius, merged.solvent_radius),
        ):
            edit.setText(str(value) if value else "")
        self._excitations.setValue(merged.excitations)
        self._triplet.setChecked(merged.triplet_excitations)
        self._refresh()

    def collect_settings(self):
        """Return the current settings as a plain dict."""
        solvent = self._solvent.currentText()
        return {
            "method": self._method.currentText(),
            "functional": self._functional.currentText(),
            "cc_model": self._cc_model.currentText(),
            "basis": self._basis.currentText().strip(),
            "job": _JOB_LABELS[self._job.currentText()],
            "charge": self._charge.value(),
            "multiplicity": self._multiplicity.value(),
            "properties": [
                self._properties.item(i).text()
                for i in range(self._properties.count())
                if self._properties.item(i).checkState()
                == Qt.CheckState.Checked
            ],
            "direct": self._direct.isChecked(),
            "parallel": self._parallel.isChecked(),
            "solvent": "" if solvent == "(none)" else solvent,
            "solvent_eps": _number(self._solvent_eps),
            "solvent_eps_inf": _number(self._solvent_eps_inf),
            "solvent_radius": _number(self._solvent_radius),
            "excitations": self._excitations.value(),
            "triplet_excitations": self._triplet.isChecked(),
            "title": "",
        }

    def settings(self):
        """Return the DaltonSettings currently shown in the dialog."""
        return writer.settings_from_dict(self.collect_settings())

    # -- behaviour ---------------------------------------------------

    def _sync_controls(self):
        method = self._method.currentText()
        self._functional.setEnabled(method == "DFT")
        self._cc_model.setEnabled(method == "CC")
        custom = self._solvent.currentText() == "Custom"
        for edit in (self._solvent_eps, self._solvent_eps_inf, self._solvent_radius):
            edit.setEnabled(custom)

    def _file_base(self):
        """Name in the "File name" box, without an ending."""
        return _without_suffix(self._basename.text().strip()) or "dalton"

    def _refresh(self):
        self.persistent_settings.update(self.collect_settings())
        if self._charge_signature is not None:
            self.persistent_settings["charge_mult_atoms"] = (
                self._charge_signature
            )
        else:
            self.persistent_settings.pop("charge_mult_atoms", None)
        try:
            files = writer.generate_inputs(
                self._atoms, self.settings(), self._file_base()
            )
        except ValueError as exc:
            self._preview.setPlainText("")
            self._status.setText(str(exc))
            return
        text = "\n".join(
            f"===== {name} =====\n{content}" for name, content in files.items()
        )
        self._preview.setPlainText(text)
        self._status.setText(f"{len(self._atoms)} atoms")

    def _copy(self):
        from PySide6.QtWidgets import QApplication

        QApplication.clipboard().setText(self._preview.toPlainText())

    def _save(self):
        self.follow_molecule()
        path, _ = QFileDialog.getSaveFileName(
            self,
            "Save Dalton input",
            f"{self._file_base()}.dal",
            "Dalton input (*.dal);;All files (*)",
        )
        if not path:
            return
        base = _without_suffix(path)
        basename = os.path.basename(base)
        try:
            files = writer.generate_inputs(
                self._atoms, self.settings(), basename
            )
        except ValueError as exc:
            QMessageBox.warning(self, "Dalton Input Generator", str(exc))
            return
        directory = os.path.dirname(base)
        # The file dialog has asked about the name that was typed there only.
        # MoleditPy saves molecules as .mol too.
        existing = [
            name
            for name in files
            if os.path.exists(os.path.join(directory, name))
            and os.path.basename(path) != name
        ]
        if existing and QMessageBox.question(
            self,
            "Dalton Input Generator",
            f"{' and '.join(existing)} already exists in this folder. "
            "Replace it?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        ) != QMessageBox.StandardButton.Yes:
            return
        for name, text in files.items():
            with open(
                os.path.join(directory, name), "w", encoding="utf-8", newline="\n"
            ) as handle:
                handle.write(text)
        if self._mark_modified is not None:
            try:
                self._mark_modified()
            except Exception:  # host API differences: ignore
                pass
        self._status.setText(f"Wrote {basename}.dal / {basename}.mol")
