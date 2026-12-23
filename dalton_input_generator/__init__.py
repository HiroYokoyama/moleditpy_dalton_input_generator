"""Dalton Input Generator plugin for MoleditPy."""

import logging
import os

from .writer import default_settings

PLUGIN_NAME = "Dalton Input Generator"
PLUGIN_VERSION = "0.1.3"
PLUGIN_AUTHOR = "HiroYokoyama"
PLUGIN_DESCRIPTION = (
    "Generate Dalton inputs (.dal + .mol) from the current molecule: "
    "HF, DFT, MP2 and CC energies, geometry optimizations, frequencies, "
    "properties, PCM solvent and linear-response excitation energies."
)
PLUGIN_CATEGORY = "Export"
PLUGIN_TAGS = ["DFT", "Generator"]
PLUGIN_DEPENDENCIES = ["numpy", "pyvista", "rdkit"]
PLUGIN_SUPPORTED_MOLEDITPY_VERSION = ">=5.0.0, <6.0.0"
PLUGIN_SUPPORTED_PYTHON_VERSION = ">=3.9"
PLUGIN_LICENSE = "LGPL-3.0-or-later"

SETTINGS_FILE = os.path.join(os.path.dirname(__file__), "settings.json")
WINDOW_ID = "dalton_input_generator_dialog"

# The dialog reads the plugin metadata when it is imported.
from . import main_dialog  # noqa: E402

_context = None
_dialog_opened = False


def get_default_settings():
    return default_settings()


current_settings = get_default_settings()


def _open_dialog(mw):
    """Open the dialog (singleton through the context window registry)."""
    global _dialog_opened

    if _context is not None:
        mw = _context.get_main_window()

    if _context is not None:
        existing = _context.get_window(WINDOW_ID)
        if existing is not None and existing.isVisible():
            # Raising an active window is no event that would make it look.
            existing.follow_molecule()
            existing.raise_()
            existing.activateWindow()
            return

    def _get_molecule():
        try:
            if _context is not None:
                return _context.current_molecule
        except Exception as exc:  # pragma: no cover - host API guard
            logging.warning(
                "%s: could not read the molecule: %s", PLUGIN_NAME, exc
            )
        return getattr(mw, "current_mol", None)

    def _mark_modified():
        if _context is not None:
            try:
                _context.mark_project_modified()
            except Exception:  # pragma: no cover - host API guard
                pass

    _dialog_opened = True
    dlg = main_dialog.DaltonInputDialog(
        parent=mw,
        persistent_settings=current_settings,
        get_molecule=_get_molecule,
        mark_modified=_mark_modified,
        context=_context,
    )
    if _context is not None:
        _context.register_window(WINDOW_ID, dlg)
    dlg.show()


def run(main_window):
    """Entry point for the host's automatic Plugins-menu item (manual 7.1).

    Safe alongside the entry registered in initialize(): that one goes to
    the Export menu, while a module exposing ``run`` is listed under
    Plugins, so the two do not collide.
    """
    _open_dialog(main_window)


def initialize(context):
    global _context
    _context = context

    def show_dialog():
        _open_dialog(context.get_main_window())

    context.add_export_action("Dalton Input (.dal/.mol)...", show_dialog)

    def save_state():
        if not _dialog_opened:
            return {}
        return {"settings": dict(current_settings)}

    def load_state(data):
        global _dialog_opened
        if not isinstance(data, dict):
            return
        saved = data.get("settings")
        if isinstance(saved, dict):
            # Nothing of the previous project may stay behind.
            current_settings.clear()
            current_settings.update(get_default_settings())
            current_settings.update(saved)
            # Saving the project again must write these settings back.
            _dialog_opened = True
            dlg = context.get_window(WINDOW_ID)
            # A closed dialog is never shown again.
            if dlg is not None and dlg.isVisible():
                try:
                    dlg.project_loaded(dict(current_settings))
                except Exception as exc:  # pragma: no cover - host guard
                    logging.warning(
                        "%s: could not apply loaded state: %s",
                        PLUGIN_NAME,
                        exc,
                    )

    def handle_reset():
        global _dialog_opened
        dlg = context.get_window(WINDOW_ID)
        if dlg is not None and dlg.isVisible():
            # Leave an open dialog alone: the user may still be editing.
            return
        current_settings.clear()
        current_settings.update(get_default_settings())
        _dialog_opened = False

    context.register_save_handler(save_state)
    context.register_load_handler(load_state)
    context.register_document_reset_handler(handle_reset)
