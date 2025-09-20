import re
import threading
from typing import Any, Dict, Optional

import octoprint.plugin
from flask import jsonify

from .preheat import PreheatWorker


class PreheatXminPlugin(
    octoprint.plugin.StartupPlugin,
    octoprint.plugin.TemplatePlugin,
    octoprint.plugin.AssetPlugin,
    octoprint.plugin.SettingsPlugin,
    octoprint.plugin.SimpleApiPlugin,
    octoprint.plugin.EventHandlerPlugin,
):
    def __init__(self) -> None:
        self._worker: Optional[PreheatWorker] = None
        self._state_lock = threading.Lock()
        self._detected_bed_temp: Optional[float] = None
        self._remaining_seconds: int = 0
        self._phase: str = "idle"  # idle | warming_up | holding

    # --- OctoPrint hooks ---
    def on_after_startup(self) -> None:
        # Log identifier to help frontend message routing debugging
        plugin_id = getattr(self, "_identifier", None) or "unknown"
        self._logger.info("PreheatXmin plugin started (id=%s)", plugin_id)
        # Push initial state so UI binds get ranges/defaults immediately
        try:
            self._broadcast_state()
        except Exception:  # noqa: BLE001
            pass

    # Settings
    def get_settings_defaults(self) -> Dict[str, Any]:
        return {
            "default_temp": 55,
            "default_minutes": 10,
            "remember_last_values": True,
            "temp_min": 0,
            "temp_max": 120,
            "time_min": 0,
            "time_max": 120,
            "language": "de",  # de | en
            # 'start_gcode' starts job and lets start gcode handle temps (default)
            # 'preset_bed_temp' will set bed to job's first-layer temp before starting
            "start_behavior": "start_gcode",
        }

    def get_template_configs(self):
        return [
            dict(
                type="sidebar",
                name="Vorheizen",
                icon="fire",
                template="preheatxmin_sidebar.jinja2",
                # Use our JS-provided selector bindings
                custom_bindings=True,
            ),
            dict(
                type="settings",
                name="Preheat X Minuten",
                template="preheatxmin_settings.jinja2",
                custom_bindings=False,
            ),
        ]

    def get_assets(self):
        return {
            "js": ["js/preheatxmin.js"],
            "css": ["css/preheatxmin.css"],
        }

    # Software Update integration
    def get_update_information(self):
        return {
            "preheatxmin": {
                "displayName": "Preheat X Minuten",
                "displayVersion": "0.1.3",
                "type": "github_release",
                "user": "yourname",
                "repo": "OctoPrint_PreheatXmin",
                "current": "0.1.3",
                "pip": "https://github.com/yourname/OctoPrint_PreheatXmin/archive/{target_version}.zip",
            }
        }

    # API
    def get_api_commands(self) -> Dict[str, Any]:
        return {
            "start_preheat": ["temp", "minutes"],
            "cancel_preheat": [],
        }

    # Explicitly declare Simple API protection status (OctoPrint >= 1.11.2)
    def is_api_protected(self) -> bool:
        return True

    def on_api_get(self, request):
        self._logger.debug("Simple API GET state requested")
        return jsonify(self._current_state_payload())

    def on_api_command(self, command: str, data: Dict[str, Any]):
        self._logger.info("Simple API command received: %s, data=%r", command, data)
        if command == "start_preheat":
            try:
                target_temp = float(data.get("temp"))
                minutes = int(data.get("minutes"))
            except Exception:  # noqa: BLE001
                self._logger.warning("start_preheat rejected: invalid parameters: %r", data)
                return jsonify({"ok": False, "error": "invalid parameters"}), 400

            temp_min = int(self._settings.get_int(["temp_min"]))
            temp_max = int(self._settings.get_int(["temp_max"]))
            time_min = int(self._settings.get_int(["time_min"]))
            time_max = int(self._settings.get_int(["time_max"]))

            target_temp = max(temp_min, min(temp_max, target_temp))
            minutes = max(time_min, min(time_max, minutes))

            if self._printer.is_printing() or self._printer.is_paused():
                self._logger.info("start_preheat rejected: printer busy")
                return jsonify({"ok": False, "error": "printer busy"}), 409

            if not self._printer.is_operational():
                self._logger.info("start_preheat rejected: printer not operational")
                return jsonify({"ok": False, "error": "printer not operational"}), 409

            job = self._printer.get_current_job()
            # Only allow if a file is selected
            if not job or not job.get("file") or not job["file"].get("name"):
                self._logger.info("start_preheat rejected: no file selected")
                return jsonify({"ok": False, "error": "no file selected"}), 409

            self._start_worker(target_temp=target_temp, minutes=minutes)

            # Persist last values if configured
            if self._settings.get_boolean(["remember_last_values"]):
                self._settings.set(["default_temp"], int(target_temp))
                self._settings.set(["default_minutes"], int(minutes))
                self._settings.save()

            self._logger.info("start_preheat accepted: target=%s, minutes=%s", target_temp, minutes)
            return jsonify({"ok": True})

        if command == "cancel_preheat":
            self._cancel_worker()
            self._logger.info("cancel_preheat accepted")
            return jsonify({"ok": True})

        return jsonify({"ok": False, "error": "unknown command"}), 400

    # Events
    def on_event(self, event: str, payload: Dict[str, Any]):
        # Reset UI if print starts or finishes or is cancelled
        if event in {"PrintStarted", "PrintDone", "PrintFailed", "PrintCancelled"}:
            self._cancel_worker(reset_only=True)
            self._broadcast_state()
            return

        if event in {"FileSelected", "FileAdded"}:
            try:
                storage = payload.get("storage") or payload.get("origin") or "local"
                path = payload.get("path") or payload.get("file") or payload.get("name")
                self._logger.info("File event %s: storage=%s, path=%s", event, storage, path)
                if path:
                    file_path = self._file_manager.path_on_disk(storage, path)
                    self._logger.info("Checking file for bed temp: %s", file_path)
                    detected = self._detect_first_bed_temp(file_path)
                    if detected is not None:
                        self._detected_bed_temp = detected
                        self._logger.info("Detected bed temp %s°C from G-code", detected)
                        self._broadcast_state()
                    else:
                        self._logger.info("No bed temp found in G-code file")
            except Exception as exc:  # noqa: BLE001
                self._logger.warning("Failed to detect bed temp from G-code: %s", exc)

    # Worker management
    def _start_worker(self, target_temp: float, minutes: int) -> None:
        with self._state_lock:
            if self._worker and self._worker.is_alive():
                self._logger.info("Preheat already running; ignoring new request")
                return

            self._remaining_seconds = int(minutes * 60)
            self._phase = "warming_up"
            self._logger.info(
                "Starting PreheatWorker: target=%s°C, minutes=%s", int(target_temp), int(minutes)
            )
            self._worker = PreheatWorker(
                plugin=self,
                target_temp=target_temp,
                hold_seconds=int(minutes * 60),
                start_behavior=self._settings.get(["start_behavior"]) or "start_gcode",
                first_layer_temp=self._detected_bed_temp,
            )
            self._worker.start()
            # Log thread status for debugging
            self._logger.info("PreheatWorker thread started, alive=%s", self._worker.is_alive())
        
        # Broadcast state immediately after starting worker (outside lock to avoid deadlock)
        self._broadcast_state()

    def _cancel_worker(self, reset_only: bool = False) -> None:
        with self._state_lock:
            self._logger.info("Cancel requested (reset_only=%s)", reset_only)
            if self._worker:
                self._worker.cancel()
                self._worker = None
            self._phase = "idle"
            self._remaining_seconds = 0
            
        # Send commands outside of lock
        if not reset_only:
            # Explicit cancel should set bed to 0
            try:
                if self._printer.is_operational():
                    self._printer.commands(["M140 S0"])
            except Exception as e:  # noqa: BLE001
                self._logger.debug("Failed to set bed temp to 0: %s", e)
        
        # Broadcast state change immediately
        self._logger.info("Broadcasting idle state after cancel")
        self._broadcast_state()

    # Utilities
    def _detect_first_bed_temp(self, file_path: str) -> Optional[float]:
        try:
            pattern = re.compile(r"(?:M190|M140)\s+S(\d+(?:\.\d+)?)", re.IGNORECASE)
            with open(file_path, "r", encoding="utf-8", errors="ignore") as fh:
                for _ in range(1000):  # scan first ~1000 lines for speed
                    line = fh.readline()
                    if not line:
                        break
                    code = line.split(";")[0].strip()
                    if not code:
                        continue
                    m = pattern.search(code)
                    if m:
                        try:
                            return float(m.group(1))
                        except Exception:  # noqa: BLE001
                            continue
        except Exception as exc:  # noqa: BLE001
            self._logger.debug("G-code parse failed: %s", exc)
        return None

    def _current_state_payload(self) -> Dict[str, Any]:
        with self._state_lock:
            return {
                # Consider preheating active as long as our phase isn't idle
                # to avoid races with thread start timing
                "isPreheating": self._phase in ("warming_up", "holding"),
                "phase": self._phase,
                "remainingSeconds": int(self._remaining_seconds),
                "detectedBedTemp": self._detected_bed_temp,
                "defaults": {
                    "temp": int(self._settings.get_int(["default_temp"])),
                    "minutes": int(self._settings.get_int(["default_minutes"]))
                },
                "ranges": {
                    "temp": [
                        int(self._settings.get_int(["temp_min"])),
                        int(self._settings.get_int(["temp_max"]))
                    ],
                    "minutes": [
                        int(self._settings.get_int(["time_min"])),
                        int(self._settings.get_int(["time_max"]))
                    ],
                },
                "language": self._settings.get(["language"]) or "de",
                "startBehavior": self._settings.get(["start_behavior"]) or "start_gcode",
            }

    def _broadcast_state(self) -> None:
        try:
            # Always use a consistent channel to match frontend listener
            plugin_id = "preheatxmin"
            payload = self._current_state_payload()
            self._logger.debug("Broadcasting state via plugin_id=%s: %r", plugin_id, payload)
            self._plugin_manager.send_plugin_message(plugin_id, payload)
        except Exception as exc:  # noqa: BLE001
            self._logger.debug("broadcast failed: %s", exc)

    # Called by worker
    def _update_remaining(self, seconds: int, phase: Optional[str] = None) -> None:
        with self._state_lock:
            self._remaining_seconds = max(0, int(seconds))
            if phase:
                self._phase = phase
        self._broadcast_state()

    def _worker_finished(self, started_job: bool) -> None:
        with self._state_lock:
            self._worker = None
            self._phase = "idle"
            self._remaining_seconds = 0
        self._logger.info("PreheatWorker finished (started_job=%s)", started_job)
        self._broadcast_state()


__plugin_name__ = "Preheat X Minuten"
# IMPORTANT: Python compatibility for OctoPrint 1.11.x supports up to 3.13
__plugin_pythoncompat__ = ">=3.8,<4"


def __plugin_load__():
    global __plugin_implementation__
    __plugin_implementation__ = PreheatXminPlugin()

    global __plugin_hooks__
    __plugin_hooks__ = {
        "octoprint.plugin.softwareupdate.check_config": __plugin_implementation__.get_update_information
    }


def __plugin_unload__():  # optional cleanup
    try:
        impl = globals().get("__plugin_implementation__")
        if impl:
            impl._cancel_worker(reset_only=True)
    except Exception:  # noqa: BLE001
        pass


