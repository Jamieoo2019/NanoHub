import json
import os
import subprocess
import sys
from pathlib import Path
import webview


def resource_path(relative_path: str) -> str:
    if hasattr(sys, "_MEIPASS"):
        return os.path.join(sys._MEIPASS, relative_path)
    return os.path.join(os.path.dirname(os.path.abspath(__file__)), relative_path)


def get_data_file() -> Path:
    appdata = os.environ.get("APPDATA")
    base_dir = Path(appdata) / "NanoHUB" if appdata else Path(__file__).resolve().parent
    base_dir.mkdir(parents=True, exist_ok=True)
    return base_dir / "nano_hub_library.json"


DEFAULT_STATE = {
    "library": {
        "Steam": [],
        "Epic Games": [],
        "Xbox": [],
        "Alles andere": [],
    },
    "currentTab": "Steam",
    "selectedIndex": 0,
}


class Api:
    def __init__(self):
        self.data_file = get_data_file()
        self.state = self._read_from_disk()
        if not self.data_file.exists():
            self._write_to_disk(self.state)

    def _normalize(self, raw):
        if not isinstance(raw, dict):
            return json.loads(json.dumps(DEFAULT_STATE))
        raw_lib = raw.get("library") if isinstance(raw.get("library"), dict) else {}
        library = {
            "Steam": list(raw_lib.get("Steam") or []),
            "Epic Games": list(raw_lib.get("Epic Games") or []),
            "Xbox": list(raw_lib.get("Xbox") or []),
            "Alles andere": list(raw_lib.get("Alles andere") or []),
        }
        current_tab = raw.get("currentTab")
        if current_tab not in library:
            current_tab = "Steam"
        selected_index = raw.get("selectedIndex", 0)
        if not isinstance(selected_index, int) or selected_index < 0:
            selected_index = 0
        return {
            "library": library,
            "currentTab": current_tab,
            "selectedIndex": selected_index,
        }

    def _read_from_disk(self):
        if self.data_file.exists():
            try:
                content = self.data_file.read_text(encoding="utf-8")
                return self._normalize(json.loads(content))
            except Exception as e:
                print("Lesefehler:", e)
        return json.loads(json.dumps(DEFAULT_STATE))

    def _write_to_disk(self, state_obj):
        try:
            normalized = self._normalize(state_obj)
            self.data_file.parent.mkdir(parents=True, exist_ok=True)
            self.data_file.write_text(
                json.dumps(normalized, indent=2, ensure_ascii=False),
                encoding="utf-8",
            )
            self.state = normalized
            return True
        except Exception as e:
            print("Schreibfehler:", e)
            return False

    def load_library(self):
        self.state = self._read_from_disk()
        return json.dumps(self.state, ensure_ascii=False)

    def save_library(self, data_json):
        try:
            parsed = json.loads(data_json) if isinstance(data_json, str) else data_json
            return self._write_to_disk(parsed)
        except Exception as e:
            print("Save-Fehler:", e)
            return False

    def select_file(self):
        window = webview.windows[0]
        result = window.create_file_dialog(
            webview.FileDialog.OPEN,
            file_types=("Programme (*.exe)", "Alle Dateien (*.*)"),
        )
        return result[0] if result else None

    def start_game(self, path, name, tab):
        if not path:
            return False
        if path.startswith(("steam://", "com.epicgames.launcher://", "http://", "https://")):
            os.startfile(path)
        else:
            subprocess.Popen([path], shell=False)
        return True


def on_closing(api: Api):
    api._write_to_disk(api.state)


if __name__ == "__main__":
    api = Api()
    window = webview.create_window(
        "Nano HUB - Everything in one PLACE",
        url=resource_path("index.html"),
        js_api=api,
        width=1100,
        height=700,
        min_size=(850, 550),
    )
    window.events.closing += lambda: on_closing(api)
    webview.start()