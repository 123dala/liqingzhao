"""
Application entrypoint.

Responsible for constructing the Qt application and launching the desktop pet
after the character chooser completes.
"""

from __future__ import annotations

import multiprocessing
import sys

from PySide6.QtWidgets import QApplication

from desktop_pet.core import config
from desktop_pet.core.utils import setup_dummy_stdout_stderr
from desktop_pet.ui.ui_character_select import CharacterSelectWindow
from desktop_pet.ui.ui_pet import PetWidget


setup_dummy_stdout_stderr()


app = None
pet_widget = None
select_window = None


def on_character_selected(character_id: str):
    """Handle character selection completion."""
    global pet_widget

    config.set_character(character_id)
    pet_widget = PetWidget()

    # Warm the ASR worker in the background so voice input feels instant later.
    from desktop_pet.services.audio_recorder import ASRManager

    ASRManager.get_instance()

    pet_widget.show()
    pet_widget.play_switch_quote()


def main():
    global app, select_window
    app = QApplication(sys.argv)
    app.setQuitOnLastWindowClosed(False)

    select_window = CharacterSelectWindow()
    select_window.character_selected.connect(on_character_selected)
    select_window.show()

    sys.exit(app.exec())


if __name__ == "__main__":
    multiprocessing.freeze_support()
    main()
