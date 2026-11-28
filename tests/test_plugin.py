"""Plugin entry-point tests, mirroring the sibling generators' style."""

import os
import sys

sys.path.insert(
    0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
)

import dalton_input_generator as plugin  # noqa: E402


class FakeContext:
    def __init__(self, main_window=None):
        self.main_window = main_window
        self.export_actions = []
        self.save_handlers = []
        self.load_handlers = []
        self.reset_handlers = []
        self.windows = {}
        self.current_molecule = None
        self.modified = 0

    def add_export_action(self, label, callback):
        self.export_actions.append((label, callback))

    def register_save_handler(self, callback):
        self.save_handlers.append(callback)

    def register_load_handler(self, callback):
        self.load_handlers.append(callback)

    def register_document_reset_handler(self, callback):
        self.reset_handlers.append(callback)

    def register_window(self, window_id, window):
        self.windows[window_id] = window

    def get_window(self, window_id):
        return self.windows.get(window_id)

    def get_main_window(self):
        return self.main_window

    def mark_project_modified(self):
        self.modified += 1


def test_metadata_matches_house_conventions():
    assert plugin.PLUGIN_NAME == "Dalton Input Generator"
    assert plugin.PLUGIN_VERSION == "0.1.0"
    assert plugin.PLUGIN_CATEGORY == "Export"
    assert plugin.PLUGIN_TAGS == ["DFT", "Generator"]
    assert plugin.PLUGIN_SUPPORTED_MOLEDITPY_VERSION == ">=5.0.0, <6.0.0"
    assert plugin.WINDOW_ID == "dalton_input_generator_dialog"


def test_initialize_registers_export_action_and_handlers():
    context = FakeContext()
    plugin.initialize(context)
    assert [label for label, _ in context.export_actions] == [
        "Dalton Input (.dal/.mol)..."
    ]
    assert len(context.save_handlers) == 1
    assert len(context.load_handlers) == 1
    assert len(context.reset_handlers) == 1


def test_save_and_load_state_roundtrip():
    context = FakeContext()
    plugin.initialize(context)
    plugin._dialog_opened = True
    plugin.current_settings.update({"basis": "cc-pVQZ"})
    state = context.save_handlers[0]()
    assert state["settings"]["basis"] == "cc-pVQZ"
    context.load_handlers[0]({"settings": {"basis": "aug-cc-pVTZ"}})
    assert plugin.current_settings["basis"] == "aug-cc-pVTZ"
    plugin._dialog_opened = False
