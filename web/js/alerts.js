// Civic Alert & GPS Geolocation Risk Module for bhima-hydro-ews
window.BhimaAlerts = {
  currentLang: "en", // "en" or "mr"
  lastAlertData: null,
  currentOutflow: 2800.0,

  toggleLanguage() {
    this.currentLang = this.currentLang === "en" ? "mr" : "en";
    if (this.lastAlertData) {
      this.renderAlertBanner(this.lastAlertData);
    }
  },

  renderAlertBanner(alertPayload) {
    this.lastAlertData = alertPayload;
    if (!alertPayload || !alertPayload.alerts || alertPayload.alerts.length === 0) return;

    const topAlert = alertPayload.alerts[0];
    const banner = document.getElementById("alert-banner");
    const badge = document.getElementById("alert-badge");
    const region = document.getElementById("alert-region");
    const msg = document.getElementById("alert-message");
    const action = document.getElementById("alert-action");

    region.textContent = topAlert.region;
    msg.textContent = this.currentLang === "mr" ? topAlert.message_mr : topAlert.message_en;
    action.textContent = topAlert.action_required;
    badge.textContent = topAlert.level;

    // Style by severity level
    if (topAlert.level === "CRITICAL") {
      banner.className = "rounded-xl p-4 border border-rose-600 bg-rose-950/70 flex flex-col md:flex-row md:items-center justify-between gap-3";
      badge.className = "px-2.5 py-0.5 rounded text-xs font-bold uppercase bg-rose-600 text-white";
    } else if (topAlert.level === "WARNING") {
      banner.className = "rounded-xl p-4 border border-amber-500 bg-amber-950/60 flex flex-col md:flex-row md:items-center justify-between gap-3";
      badge.className = "px-2.5 py-0.5 rounded text-xs font-bold uppercase bg-amber-500 text-slate-950";
    } else if (topAlert.level === "ADVISORY") {
      banner.className = "rounded-xl p-4 border border-sky-500 bg-sky-950/60 flex flex-col md:flex-row md:items-center justify-between gap-3";
      badge.className = "px-2.5 py-0.5 rounded text-xs font-bold uppercase bg-sky-500 text-slate-950";
    } else {
      banner.className = "rounded-xl p-4 border border-slate-700 bg-slate-900 flex flex-col md:flex-row md:items-center justify-between gap-3";
      badge.className = "px-2.5 py-0.5 rounded text-xs font-bold uppercase bg-emerald-900 text-emerald-300";
    }
  },

  evaluateCoordinates(lat, lon) {
    const gpsBanner = document.getElementById("gps-banner");
    const gpsText = document.getElementById("gps-banner-text");
    gpsBanner.classList.remove("hidden");

    // Check if coordinate falls near the active Ujani-Pandharpur Bhima river corridor
    const inLatBounds = lat >= 17.60 && lat <= 18.12;
    const inLonBounds = lon >= 75.08 && lon <= 75.40;
    const isFloodActive = this.currentOutflow >= 40000.0;
    const isInsideRisk = inLatBounds && inLonBounds && isFloodActive;

    if (isInsideRisk) {
      gpsBanner.className = "rounded-xl p-3 border border-rose-500 bg-rose-950/80 text-rose-100 text-xs md:text-sm flex flex-wrap items-center justify-between gap-2";
      gpsText.textContent = `🚨 EVACUATION WARNING: Coordinate (${lat.toFixed(4)}, ${lon.toFixed(4)}) is INSIDE the active Bhima flood corridor at ${this.currentOutflow.toLocaleString()} cusecs!`;
    } else {
      gpsBanner.className = "rounded-xl p-3 border border-emerald-600 bg-emerald-950/80 text-emerald-100 text-xs md:text-sm flex flex-wrap items-center justify-between gap-2";
      gpsText.textContent = `✅ SAFE ZONE: Coordinate (${lat.toFixed(4)}, ${lon.toFixed(4)}) is outside the active inundation boundary.`;
    }

    window.BhimaMap.showUserLocation(lat, lon, isInsideRisk);
  },

  triggerBrowserGPS() {
    const gpsBanner = document.getElementById("gps-banner");
    const gpsText = document.getElementById("gps-banner-text");
    gpsBanner.classList.remove("hidden");
    gpsBanner.className = "rounded-xl p-3 border border-sky-600 bg-slate-900 text-sky-200 text-xs md:text-sm flex flex-wrap items-center justify-between gap-2";

    if (!navigator.geolocation) {
      gpsText.textContent = "Browser geolocation unavailable. Use the Pandharpur Ghat test button.";
      return;
    }

    gpsText.textContent = "Acquiring GPS satellite lock...";
    navigator.geolocation.getCurrentPosition(
      (pos) => {
        this.evaluateCoordinates(pos.coords.latitude, pos.coords.longitude);
      },
      () => {
        // Fallback to Pandharpur Ghat demonstration coordinate if permission denied
        this.evaluateCoordinates(17.6815, 75.3245);
      }
    );
  }
};
// END OF FILE