/* global OCTOPRINT_VIEWMODELS, OctoPrint, ko */

function PreheatXminViewModel(parameters) {
  const self = this;

  self.settingsViewModel = parameters[0];
  self.printerStateViewModel = parameters[1];
  self.filesViewModel = parameters[2];

  self.language = ko.observable("de");

  self.temp = ko.observable(55);
  self.minutes = ko.observable(10);
  self.isPreheating = ko.observable(false);
  self.phase = ko.observable("idle");
  self.remainingSeconds = ko.observable(0);
  self.detectedBedTemp = ko.observable(null);

  self.canEdit = ko.pureComputed(function () {
    return !self.isPreheating();
  });

  self.canToggle = ko.pureComputed(function () {
    const ps = self.printerStateViewModel;
    const isBusy = ps.isPrinting() || ps.isPaused();
    const connected = ps.isOperational && ps.isOperational();
    const hasFile = !!(ps && ps.filename && ps.filename());
    return connected && !isBusy && hasFile;
  });

  // i18n - simple dictionary
  const dict = {
    de: {
      bed: "Bett",
      time: "Zeit",
      minutesUnit: "min",
      start: "Drucken mit Vorheizen",
      cancel: "Vorheizen abbrechen",
      remaining: "Verbleibend",
    },
    en: {
      bed: "Bed",
      time: "Time",
      minutesUnit: "min",
      start: "Print with preheat",
      cancel: "Cancel preheat",
      remaining: "Remaining",
    },
  };

  self.t = function (key) {
    const lang = self.language();
    return (dict[lang] && dict[lang][key]) || (dict.de && dict.de[key]) || key;
  };

  self.countdownText = ko.pureComputed(function () {
    const secs = self.remainingSeconds();
    const mm = Math.max(0, Math.floor(secs / 60));
    const ss = Math.max(0, secs % 60);
    return `${self.t(
      "remaining"
    )}: ${String(mm).padStart(2, "0")}:${String(ss).padStart(2, "0")}`;
  });

  function clampTemp(v) {
    const ranges = self._ranges || { temp: [0, 120] };
    return Math.max(ranges.temp[0], Math.min(ranges.temp[1], Number(v)));
  }

  function clampMinutes(v) {
    const ranges = self._ranges || { minutes: [0, 120] };
    return Math.max(
      ranges.minutes[0],
      Math.min(ranges.minutes[1], parseInt(v, 10))
    );
  }

  self.incrementTemp = function () {
    self.temp(clampTemp(self.temp() + 1));
  };
  self.decrementTemp = function () {
    self.temp(clampTemp(self.temp() - 1));
  };
  self.incrementMinutes = function () {
    self.minutes(clampMinutes(self.minutes() + 1));
  };
  self.decrementMinutes = function () {
    self.minutes(clampMinutes(self.minutes() - 1));
  };

  self.togglePreheat = function () {
    if (self.isPreheating()) {
      OctoPrint.simpleApiCommand("preheatxmin", "cancel_preheat");
      return;
    }

    const payload = {
      temp: clampTemp(self.temp()),
      minutes: clampMinutes(self.minutes()),
    };
    OctoPrint.simpleApiCommand("preheatxmin", "start_preheat", payload)
      .done(function () {
        /* success - backend will push state */
      })
      .fail(function (xhr) {
        try {
          const data = xhr.responseJSON || {};
          new PNotify({
            title: "Preheat",
            text: data && data.error ? data.error : "Fehler beim Start",
            type: "error",
            hide: true,
          });
        } catch (e) {}
      });
  };

  // Receive plugin messages
  self.onDataUpdaterPluginMessage = function (plugin, data) {
    if (plugin !== "preheatxmin") return;
    if (!data) return;
    self.isPreheating(!!data.isPreheating);
    self.phase(data.phase || "idle");
    self.remainingSeconds(data.remainingSeconds || 0);
    self.detectedBedTemp(data.detectedBedTemp || null);
    self.language((data.language || "de").toLowerCase());
    self._ranges = data.ranges || self._ranges;
    if (!self._initialized) {
      const def = data.defaults || {};
      if (typeof data.detectedBedTemp === "number") {
        self.temp(clampTemp(data.detectedBedTemp));
      } else if (typeof def.temp === "number") {
        self.temp(clampTemp(def.temp));
      }
      if (typeof def.minutes === "number") {
        self.minutes(clampMinutes(def.minutes));
      }
      self._initialized = true;
    }
  };

  self.onBeforeBinding = function () {
    // Initial state
    OctoPrint.simpleApiGet("preheatxmin").done(function (data) {
      self.onDataUpdaterPluginMessage("preheatxmin", data || {});
    });
  };
}

OCTOPRINT_VIEWMODELS.push([
  PreheatXminViewModel,
  ["settingsViewModel", "printerStateViewModel", "filesViewModel"],
  ["#sidebar_plugin_preheatxmin"],
]);
