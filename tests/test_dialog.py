"""Smoke tests for the Dalton dialog (offscreen Qt)."""

import pytest

pytest.importorskip("PySide6")

from PySide6.QtWidgets import QApplication  # noqa: E402

from dalton_input_generator.main_dialog import (  # noqa: E402
    DaltonInputDialog,
    atoms_from_molecule,
)
from dalton_input_generator.writer import Atom  # noqa: E402


@pytest.fixture(scope="module")
def app():
    return QApplication.instance() or QApplication([])


class _FakeAtom:
    def __init__(self, symbol, x, y, z):
        self.symbol = symbol
        self.position = (x, y, z)


class _FakeMolecule:
    atoms = [_FakeAtom("H", 0, 0, 0), _FakeAtom("H", 0, 0, 0.74)]


def test_dialog_defaults_and_preview(app):
    dialog = DaltonInputDialog(get_molecule=lambda: _FakeMolecule())
    settings = dialog.settings()
    assert settings.method == "DFT"
    assert settings.functional == "B3LYP"
    assert settings.job == "sp"
    preview = dialog._preview.toPlainText()
    assert ".DFT" in preview
    assert "===== dalton.mol =====" in preview


def test_dialog_functional_disabled_for_hf(app):
    dialog = DaltonInputDialog()
    dialog._method.setCurrentText("HF")
    assert not dialog._functional.isEnabled()
    assert not dialog._cc_model.isEnabled()


def test_dialog_cc_model_enabled_for_cc(app):
    dialog = DaltonInputDialog(get_molecule=lambda: _FakeMolecule())
    dialog._method.setCurrentText("CC")
    assert dialog._cc_model.isEnabled()
    assert ".CCSD" in dialog._preview.toPlainText()


def test_dialog_persistent_settings_roundtrip(app):
    shared = {}
    dialog = DaltonInputDialog(persistent_settings=shared)
    dialog._basis.setCurrentText("cc-pVTZ")
    assert shared["basis"] == "cc-pVTZ"
    dialog2 = DaltonInputDialog(persistent_settings=shared)
    assert dialog2.settings().basis == "cc-pVTZ"


def test_atoms_from_molecule_variants():
    assert atoms_from_molecule(None) == []
    atoms = atoms_from_molecule(_FakeMolecule())
    assert [a.symbol for a in atoms] == ["H", "H"]
    assert atoms[1].z == pytest.approx(0.74)
    dict_atoms = atoms_from_molecule(
        {"atoms": [{"element": "O", "x": 0, "y": 0, "z": 0}]}
    )
    assert dict_atoms == [Atom("O", 0.0, 0.0, 0.0)]
