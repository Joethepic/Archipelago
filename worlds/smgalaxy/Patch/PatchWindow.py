import asyncio
import logging
import os
from typing import Callable, ClassVar

import Utils
from kvui import ThemedApp, MainLayout, UILog
from kivymd.uix.button import MDButton, MDButtonText
from kivymd.uix.label import MDLabel
from kivymd.uix.screen import MDScreen

from .SMGRandomizer import SuperMarioGalaxyRandomiser
from ..Constants.constants import PATCH_LOGGER, \
    DEFAULT_PATCH_MESSAGE, DEFAULT_BASE_MESSAGE, DEFAULT_DESTINATION_MESSAGE, DEFAULT_PATCHING_MESSAGE
from ..SMGSettings import get_base_rom_path, get_modded_rom_dir, set_base_rom_path, set_modded_rom_dir


logger: logging.Logger = logging.getLogger(PATCH_LOGGER)

class PathButton(MDButton):
    title: str
    filetype: str
    callback: Callable[[str], None]

    def __init__(self, title: str, filetype: str, callback: Callable[[str], None], *args, **kwargs):
        self.title = title
        self.filetype = filetype
        self.callback = callback

        super().__init__(*args, **kwargs)

    def on_press(self, *args) -> None:
        super().on_press(*args)

        if self.filetype:
            path = Utils.open_filename("Select File", ((self.title, (self.filetype,)),))
        else:
            path = Utils.open_directory("Select Directory")

        self.callback(path)

class PatchButton(MDButton):
    window: "PatchWindow"

    def __init__(self, window: "PatchWindow", *args, **kwargs):
        self.window = window

        super().__init__(*args, **kwargs)

    def on_press(self, *args) -> None:
        super().on_press(*args)

        logger.info("Starting patching...")

        self.window.hide_patch_button()

        task = asyncio.create_task(asyncio.to_thread(self.window.start_patching))
        task.add_done_callback(self.window.show_patch_button)

class ProgressUILog(UILog):
    def on_log(self, record: str):
        super().on_log(record)
        
        if record.startswith("Progress: "):
            # Remove the "Progress: " log
            self.data.pop()

            if self.data:
                # Remove the previous progress bar
                self.data.pop()

            progress = int(record.removeprefix("Progress: "))
            logger.info("|" * (progress + 1) + "." * (100 - progress) + f"| {progress:2}%")

class PatchWindow(ThemedApp):
    base_title: ClassVar[str] = "Super Mario Galaxy AP ISO Creator"
    success: ClassVar[bool] = False

    patch_path: str

    buttons: MainLayout
    patch_label: MDLabel
    base_iso_label: MDLabel
    modded_iso_label: MDLabel
    destination_label: MDLabel

    patch_button: PatchButton
    empty_button: MDLabel
    log_info: ProgressUILog

    def __init__(self, patch_path: str):
        super().__init__()
        
        self.patch_path = patch_path

        self.title = self.base_title
        self.icon = r"data/icon.png"

        self.buttons = None
        self.patch_label = None
        self.base_iso_label = None
        self.modded_iso_label = None
        self.destination_label = None

        self.patch_button = None
        self.empty_button = None
        self.log_info = None

    def set_patch_path(self, path: str) -> None:
        if not path:
            return
        self.patch_label.text = path

    def get_patch_path(self) -> str:
        if self.patch_label.text == DEFAULT_PATCH_MESSAGE:
            return ""
        return self.patch_label.text

    def set_base_iso_path(self, path: str) -> None:
        if not path or path == "" or not os.path.isfile(path):
            return
        
        self.base_iso_label.text = path
        if path != get_base_rom_path():
            set_base_rom_path(path)

    def get_base_iso_path(self) -> str:
        if self.base_iso_label.text == DEFAULT_BASE_MESSAGE:
            return ""
        return self.base_iso_label.text

    def set_destination_dir(self, path: str) -> None:
        if not path or path == "":
            return

        if not os.path.isdir(path):
            logger.error(f"{path} is not a valid directory.")
            return
        
        self.destination_label.text = path

        if path != get_modded_rom_dir():
            set_modded_rom_dir(path)

    def get_destination_path(self) -> str:
        if self.destination_label.text == DEFAULT_DESTINATION_MESSAGE:
            return ""
        return self.destination_label.text

    def hide_patch_button(self) -> None:
        logger.debug("Hiding patch button")

        self.patch_button.opacity = 0
        self.patch_button.disabled = True

        self.log_info.size_hint = (1, 0.6)

    def show_patch_button(self, *args) -> None:
        logger.debug("Showing patch button")

        self.patch_button.opacity = 1
        self.patch_button.disabled = False

        self.log_info.size_hint = (1, 0.5)

        if PatchWindow.success:
            self.stop()

    def start_patching(self) -> None:
        if SuperMarioGalaxyRandomiser.try_patch(self.get_patch_path(),
                                                self.get_base_iso_path(),
                                                self.get_destination_path()):
            PatchWindow.success = True

    def on_start(self):
        self.set_patch_path(self.patch_path)
        self.set_base_iso_path(get_base_rom_path())
        
        modded_rom_dir: str = get_modded_rom_dir()
        if modded_rom_dir != "/":
            self.set_destination_dir(modded_rom_dir)
        else:
            self.set_destination_dir(os.path.split(self.patch_path)[0])

    def build(self):
        # Use the main AP theme
        self.set_colors()

        # Create the main canvas
        screen = MDScreen()

        # Section top-half for buttons
        self.buttons = MainLayout(rows=4, padding=10, spacing=10, pos_hint={"x": 0, "y": 0.5}, size_hint=(1, 0.5))
        screen.add_widget(self.buttons)

        self.patch_label = MDLabel(text=DEFAULT_PATCH_MESSAGE, pos_hint={"center_x": 0.5, "center_y": 0.5}, size_hint=(3/4, 1))
        self.base_iso_label = MDLabel(text=DEFAULT_BASE_MESSAGE, pos_hint={"center_x": 0.5, "center_y": 0.5}, size_hint=(3/4, 1))
        self.destination_label = MDLabel(text=DEFAULT_DESTINATION_MESSAGE, pos_hint={"center_x": 0.5, "center_y": 0.5}, size_hint=(3/4, 1))

        # Alternatively add the path/dir and select buttons
        self.buttons.add_widget(self.patch_label)
        self.buttons.add_widget(PathButton("Patch file", ".apsmg", self.set_patch_path,
                                             MDButtonText(text="Select patch file"), pos_hint={"center_x": 0.5}, size_hint=(1/4, 1)))
        
        self.buttons.add_widget(self.base_iso_label)
        self.buttons.add_widget(PathButton("Base ISO file", ".iso", self.set_base_iso_path,
                                             MDButtonText(text="Select base ISO file"), pos_hint={"center_x": 0.5}, size_hint=(1/4, 1)))
        
        self.buttons.add_widget(self.destination_label)
        self.buttons.add_widget(PathButton("Destination", "", self.set_destination_dir,
                                             MDButtonText(text="Select destination directory"), pos_hint={"center_x": 0.5}, size_hint=(1/4, 1)))

        self.patch_button = PatchButton(self, MDButtonText(text=DEFAULT_PATCHING_MESSAGE), pos_hint={"center_x": 0.5, "center_y": 0.5})
        self.buttons.add_widget(self.patch_button)

        # Section bottom-half to logger
        ProgressUILog.messages = 1000
        self.log_info = ProgressUILog(logger, size_hint=(1, 0.5))
        screen.add_widget(self.log_info)
        
        return screen
