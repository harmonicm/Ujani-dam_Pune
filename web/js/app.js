// Core Application Controller for bhima-hydro-ews
const AppState = {
  simulateSurge: false,
  customOutflow: null,
  stormRainMm: 120.0
};

async function refreshDashboard() {
  try {
    let queryParams = `?simulate=${AppState.simulateSurge}`;
    if (AppState.customOutflow !== null) {
      queryParams += `&custom_outflow_cusecs=${AppState.customOutflow}`;
    }

    const [telemetryRes, corridorRes, alertsRes, lulcRes] = await Promise.all([
      fetch(`/api/v1/telemetry/live${queryParams}`),
      fetch(`/api/v1/hydrodynamics/corridor${queryParams}`),
      fetch(`/api/v1/alerts/civic${queryParams}`),
      fetch(`/api/v1/hydrology/urban-lulc?storm_precip_mm=${AppState.stormRainMm}&upstream_dam_release_cusecs=35000`)
    ]);

    const telemetryData = await telemetryRes.json();
    const corridorData = await corridorRes.json();
    const alertsData = await alertsRes.json();
    const lulcData = await lulcRes.json();

    renderTelemetryAndCorridor(telemetryData, corridorData);
    renderLULC(lulcData);
    window.BhimaAlerts.currentOutflow = telemetryData.telemetry.total_outflow_cusecs;
    window.BhimaAlerts.renderAlertBanner(alertsData);
    window.BhimaMap.updateCorridorLayer(corridorData.geojson);
  } catch (err) {
    console.error("Failed to fetch live EWS data:", err);
  }
}

function renderTelemetryAndCorridor(tData, cData) {
  const t = tData.telemetry;
  const mb = tData.reservoir_mass_balance;
  const g = tData.river_gauges.pandharpur_impact_station;
  const sim = cData.simulation_summary;
  const agro = cData.agronomic_triage;

  document.getElementById("system-subtitle").textContent =
    `Source: ${t.data_source} | Updated: ${new Date(t.timestamp).toLocaleTimeString()}`;

  document.getElementById("metric-level").textContent = `${t.water_level_m.toFixed(2)} m`;
  document.getElementById("metric-storage-pct").textContent = `${mb.live_storage_pct}% Live`;
  document.getElementById("metric-buffer").textContent = `Remaining Buffer: ${mb.remaining_buffer_tmc} TMC`;

  document.getElementById("metric-outflow").textContent = `${t.total_outflow_cusecs.toLocaleString()} cusecs`;
  document.getElementById("metric-inflow").textContent =
    `Inflow: ${t.inflow_cusecs.toLocaleString()} cusecs | Gates: ${t.gates_open_count}/41`;

  document.getElementById("metric-eta").textContent = `${sim.pandharpur_arrival_time_hours} hrs`;
  document.getElementById("metric-pandharpur-stage").textContent = `Stage: ${g.computed_stage_m} m`;
  document.getElementById("metric-frl-time").textContent =
    mb.hours_to_frl > 0 ? `Time to 100% FRL: ${mb.hours_to_frl} hrs` : "Time to 100% FRL: Stable";

  document.getElementById("metric-bridges").textContent =
    `${sim.severed_bridges_count} / ${sim.corridor_crossings.length} Cut`;
  document.getElementById("metric-crop-ha").textContent = `${agro.submerged_farmland_hectares.toLocaleString()} ha`;
  document.getElementById("metric-sdrf").textContent =
    `SDRF Relief Est: Rs ${agro.estimated_sdrf_compensation_lakhs_inr} Lakhs`;

  // Update Simulator Card
  document.getElementById("slider-outflow").value = t.total_outflow_cusecs;
  document.getElementById("slider-outflow-val").textContent = `${t.total_outflow_cusecs.toLocaleString()} cusecs`;
  document.getElementById("sim-channel-depth").textContent = `${sim.channel_flow_depth_m} m`;
  document.getElementById("sim-velocity").textContent = `${sim.flow_velocity_ms} m/s`;
  document.getElementById("sim-width").textContent = `${sim.total_inundation_width_m} m`;
  document.getElementById("water-quality-banner").textContent = `Water Quality: ${sim.water_quality_advisory}`;

  // Populate Bridge Crossing List
  const bridgeContainer = document.getElementById("bridge-list");
  bridgeContainer.innerHTML = "";
  sim.corridor_crossings.forEach((b) => {
    const badgeColor = b.passable
      ? "bg-emerald-950 text-emerald-300 border-emerald-700"
      : "bg-rose-950 text-rose-300 border-rose-700";

    const row = document.createElement("div");
    row.className = "p-2.5 rounded-lg bg-slate-800/80 border border-slate-700 flex items-center justify-between gap-2";
    row.innerHTML = `
      <div>
        <div class="font-semibold text-white">${b.name}</div>
        <div class="text-[11px] text-slate-400">Km ${b.distance_km} | Overtopping: ${b.depth_over_deck_m}m | ETA: +${b.wave_arrival_hours}h</div>
      </div>
      <span class="px-2 py-0.5 rounded text-[10px] font-bold border ${badgeColor}">${b.status}</span>
    `;
    bridgeContainer.appendChild(row);
  });
}

function renderLULC(lulcData) {
  const audit = lulcData.urban_core_lulc_audit;
  const attr = lulcData.flow_attribution;
  const hs = lulcData.pune_urban_hotspots;

  document.getElementById("lulc-amp-badge").textContent = `+${audit.lulc_runoff_amplification_pct}% Runoff`;
  document.getElementById("attr-pluvial").textContent =
    `${attr.urban_pluvial_runoff_cusecs.toLocaleString()} cusecs (${attr.pluvial_contribution_pct}%)`;
  document.getElementById("attr-dam").textContent =
    `${attr.upstream_dam_release_cusecs.toLocaleString()} cusecs (${attr.dam_release_contribution_pct}%)`;

  const ektaEl = document.getElementById("hotspot-ekta");
  ektaEl.textContent = `Ekta Nagar: ${hs.ekta_nagar_sinhagad_rd.depth_m} m ${hs.ekta_nagar_sinhagad_rd.evacuate ? "(EVACUATE)" : "(Safe)"}`;
  ektaEl.className = hs.ekta_nagar_sinhagad_rd.evacuate
    ? "p-2 rounded bg-rose-950/80 border border-rose-700 text-rose-200 font-semibold"
    : "p-2 rounded bg-slate-800 border border-slate-700 text-slate-300";

  const bhideEl = document.getElementById("hotspot-bhide");
  bhideEl.textContent = `Bhide Bridge: ${hs.baba_bhide_bridge.depth_m} m ${hs.baba_bhide_bridge.road_closed ? "(CLOSED)" : "(Open)"}`;
  bhideEl.className = hs.baba_bhide_bridge.road_closed
    ? "p-2 rounded bg-rose-950/80 border border-rose-700 text-rose-200 font-semibold"
    : "p-2 rounded bg-slate-800 border border-slate-700 text-slate-300";
}

async function fetch72hRainfallOnce() {
  try {
    const res = await fetch("/api/v1/forecast/rainfall-72h");
    const data = await res.json();
    document.getElementById("rain-72h-badge").innerHTML =
      `72h Open-Meteo Forecast: <span class="text-sky-400 font-semibold">${data.total_72h_precipitation_mm} mm</span>`;
  } catch (e) {
    console.warn("Rainfall forecast fetch skipped.");
  }
}

document.addEventListener("DOMContentLoaded", () => {
  window.BhimaMap.init();
  refreshDashboard();
  fetch72hRainfallOnce();

  // Button Bindings
  document.getElementById("btn-live-baseline").addEventListener("click", () => {
    AppState.simulateSurge = false;
    AppState.customOutflow = null;
    document.getElementById("sim-mode-tag").textContent = "LIVE BASELINE";
    refreshDashboard();
  });

 document.getElementById("btn-sim-surge").addEventListener("click", () => {
    AppState.simulateSurge = true;
    AppState.customOutflow = 98800.0; // Synchronize slider and physics engine
    document.getElementById("slider-outflow").value = 98800;
    document.getElementById("slider-outflow-val").textContent = "98,800 cusecs";
    document.getElementById("sim-mode-tag").textContent = "98.8K SURGE SIM";
    refreshDashboard();
  });

  document.getElementById("btn-lang-toggle").addEventListener("click", () => {
    window.BhimaAlerts.toggleLanguage();
  });

  document.getElementById("btn-gps-check").addEventListener("click", () => {
    window.BhimaAlerts.triggerBrowserGPS();
  });

  document.getElementById("btn-gps-test-pandharpur").addEventListener("click", () => {
    window.BhimaAlerts.evaluateCoordinates(17.6815, 75.3245);
  });

  document.getElementById("btn-gps-close").addEventListener("click", () => {
    document.getElementById("gps-banner").classList.add("hidden");
  });

  document.getElementById("btn-view-corridor").addEventListener("click", () => {
    window.BhimaMap.flyToCorridor();
  });

  document.getElementById("btn-view-pune").addEventListener("click", () => {
    window.BhimaMap.flyToPuneUrban();
  });

  // Sliders
  document.getElementById("slider-outflow").addEventListener("input", (e) => {
    const val = parseFloat(e.target.value);
    document.getElementById("slider-outflow-val").textContent = `${val.toLocaleString()} cusecs`;
    AppState.customOutflow = val;
    document.getElementById("sim-mode-tag").textContent = "MANUAL SCRUBBING";
    refreshDashboard();
  });

  document.getElementById("slider-rain").addEventListener("input", (e) => {
    const val = parseFloat(e.target.value);
    document.getElementById("slider-rain-val").textContent = `${val} mm`;
    AppState.stormRainMm = val;
    refreshDashboard();
  });
});
// END OF FILE