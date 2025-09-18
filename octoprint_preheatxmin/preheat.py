import threading
import time
from typing import Optional


class PreheatWorker(threading.Thread):
    """Background worker that preheats bed then starts the job.

    Phases:
      - warming_up: send M140 Sx and wait for bed to reach x (M190)
      - holding: countdown for specified seconds
    """

    def __init__(
        self,
        plugin,
        target_temp: float,
        hold_seconds: int,
        start_behavior: str,
        first_layer_temp: Optional[float],
    ) -> None:
        super().__init__(daemon=True)
        self._plugin = plugin
        self._target_temp = float(target_temp)
        self._hold_seconds = int(hold_seconds)
        self._start_behavior = start_behavior
        self._first_layer_temp = first_layer_temp
        self._cancel = threading.Event()

    def cancel(self) -> None:
        self._cancel.set()

    def run(self) -> None:  # noqa: D401
        try:
            # Phase 1: Set bed temp and wait to reach
            self._plugin._update_remaining(self._hold_seconds, phase="warming_up")
            self._plugin._printer.commands([f"M140 S{int(self._target_temp)}"])

            if self._cancel.is_set():
                return

            self._plugin._printer.commands([f"M190 S{int(self._target_temp)}"])  # wait until reached

            if self._cancel.is_set():
                return

            # Phase 2: Hold for countdown
            self._plugin._update_remaining(self._hold_seconds, phase="holding")
            start = time.time()
            while not self._cancel.is_set():
                elapsed = int(time.time() - start)
                remaining = self._hold_seconds - elapsed
                self._plugin._update_remaining(remaining)
                if remaining <= 0:
                    break
                time.sleep(1)

            if self._cancel.is_set():
                return

            # Optionally set bed to job first layer temp before starting
            if self._start_behavior == "preset_bed_temp" and self._first_layer_temp is not None:
                try:
                    self._plugin._printer.commands([f"M140 S{int(self._first_layer_temp)}"])
                except Exception:  # noqa: BLE001
                    pass

            # Start the selected print
            started = False
            try:
                self._plugin._printer.start_print()
                started = True
            except Exception:  # noqa: BLE001
                started = False

            self._plugin._worker_finished(started_job=started)
        finally:
            pass



