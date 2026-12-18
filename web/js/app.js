// Core Application Controller for bhima-hydro-ews
const AppState = {
  simulateSurge: false,
  customOutflow: null,
  tributaryCusecs: null,
  monthScenario: "",
  applySiltation: false,
  stormRainMm: 120.0,
  durationHours: 76.0,
  demoTimer: null
};

async function refreshDashboard() {
  try {
    const params = new URLSearchParams();
    params.set("simulate", AppState.simulateSurge);
    params.set("duration_hours", AppState.durationHours);
    params.set("storm_precip_mm", AppState.stormRainMm);

    if (AppState.customOutflow !== null) {
      params.set("custom_outflow_cusecs", AppState.customOutflow);
    }
    if (AppState.tributaryCusecs !== null) {
      params.set("tributary_cusecs", AppState.tributaryCusecs);
    }

    const queryParams = `?${params.toString()}`;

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
    renderStakeholderTriage(corridorData.stakeholder_triage);
    renderLULC(lulcData);
    window.BhimaAlerts.currentOutflow =
      corridorData.effective_corridor_discharge_cusecs ?? telemetryData.telemetry.total_outflow_cusecs;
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

function renderStakeholderTriage(st) {
  if (!st) return;
  const ag = st.agriculture;
  const ins = st.crop_insurance;
  const fi = st.fishermen;

  // 1. Agriculture & Farmers
  document.getElementById("agro-ha-val").textContent = `${ag.submerged_ha.toLocaleString()} ha`;
  document.getElementById("agro-farmers-val").textContent = `${ag.affected_farmers.toLocaleString()} farmers exposed`;
  document.getElementById("agro-sdrf-perennial").textContent = `Rs ${ag.sdrf_perennial_lakhs.toLocaleString()} L`;
  document.getElementById("agro-market-risk").textContent = `Market Risk: Rs ${ag.market_crop_risk_cr} Cr`;
  document.getElementById("agro-pumps-exposed").textContent = `${ag.exposed_lift_pumps.toLocaleString()} units`;
  document.getElementById("agro-pumps-saved").textContent =
    `${ag.pumps_saveable_with_warning.toLocaleString()} units (Rs ${ag.pump_savings_lakhs} L)`;
  document.getElementById("agro-talukas").textContent = ag.affected_talukas.length
    ? `Affected Talukas: ${ag.affected_talukas.join(", ")}`
    : "Affected Talukas: None (Flow confined to banks)";

  const hypBadge = document.getElementById("agro-hypoxia-badge");
  hypBadge.textContent = ag.root_hypoxia_triggered
    ? `HYPOXIA ACTIVE (${ag.duration_hours}h)`
    : `NO HYPOXIA (${ag.duration_hours}h)`;
  hypBadge.className = ag.root_hypoxia_triggered
    ? "px-2 py-0.5 rounded text-[10px] font-bold bg-rose-950 text-rose-300 border border-rose-700"
    : "px-2 py-0.5 rounded text-[10px] font-bold bg-emerald-950 text-emerald-300 border border-emerald-700";

  // 2. Parametric Crop Insurance
  document.getElementById("ins-tier-badge").textContent = ins.trigger_tier.replace(/_/g, " ");
  document.getElementById("ins-area-val").textContent = `${ins.estimated_insured_ha.toLocaleString()} ha`;
  document.getElementById("ins-payout-val").textContent = `Rs ${ins.indicative_parametric_payout_cr} Cr`;

  const stageTrigEl = document.getElementById("ins-stage-trig");
  stageTrigEl.textContent = ins.stage_trigger_met ? "MET (>= 443.0m)" : "NOT MET";
  stageTrigEl.className = ins.stage_trigger_met ? "text-rose-400 font-bold" : "text-slate-400";

  const durTrigEl = document.getElementById("ins-dur-trig");
  durTrigEl.textContent = ins.duration_trigger_met ? "MET (>= 72h)" : "NOT MET";
  durTrigEl.className = ins.duration_trigger_met ? "text-rose-400 font-bold" : "text-slate-400";

  document.getElementById("ins-action-note").textContent = ins.action_note;

  // 3. Fishermen & PMMSY GAIS Insurance
  const fishBadge = document.getElementById("fish-status-badge");
  fishBadge.textContent = fi.status.replace(/_/g, " ");
  fishBadge.className =
    fi.status === "SAFE_FISHING_OPERATIONS"
      ? "px-2 py-0.5 rounded text-[10px] font-bold bg-emerald-950 text-emerald-300 border border-emerald-700"
      : "px-2 py-0.5 rounded text-[10px] font-bold bg-amber-950 text-amber-300 border border-amber-700";

  document.getElementById("fish-exposed-val").textContent = `${fi.total_fishers_exposed.toLocaleString()} fishers`;
  document.getElementById("fish-split-val").textContent =
    `Bhigwan: ${fi.backwater_fishers_exposed} | D/S: ${fi.downstream_fishers_exposed}`;
  document.getElementById("fish-gear-val").textContent = `Rs ${fi.gear_at_risk_lakhs} L`;
  document.getElementById("fish-gear-saved").textContent = `Saveable: Rs ${fi.gear_saveable_lakhs} L`;
  document.getElementById("fish-advisory-text").textContent =
    `${fi.advisory} (${fi.pmmsy_gais_cover.gear_gap_note})`;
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

function stopLiveDemo() {
  if (AppState.demoTimer) {
    clearInterval(AppState.demoTimer);
    AppState.demoTimer = null;
    const btn = document.getElementById("btn-live-demo");
    if (btn) {
      btn.textContent = "Play Live Surge Demo";
      btn.className = "px-3 py-1.5 rounded-lg text-xs font-semibold bg-sky-600 hover:bg-sky-500 text-white transition";
    }
  }
}

function toggleLiveDemo() {
  if (AppState.demoTimer) {
    stopLiveDemo();
    return;
  }

  const btn = document.getElementById("btn-live-demo");
  const demoStages = [
    { label: "DEMO 1/5: Baseline (0 cusecs)", outflow: 0, trib: 0, rain: 20, dur: 24 },
    { label: "DEMO 2/5: Pre-Monsoon Ghat Alert (42k)", outflow: 42000, trib: 4000, rain: 85, dur: 48 },
    { label: "DEMO 3/5: Vyas Nagar Warning (88k)", outflow: 88000, trib: 15000, rain: 130, dur: 76 },
    { label: "DEMO 4/5: Compound Surge (125k)", outflow: 125000, trib: 25000, rain: 165, dur: 76 },
    { label: "DEMO 5/5: Extreme Release (150k)", outflow: 150000, trib: 40000, rain: 195, dur: 120 }
  ];

  let step = 0;
  btn.textContent = "Stop Live Demo";
  btn.className = "px-3 py-1.5 rounded-lg text-xs font-semibold bg-rose-600 hover:bg-rose-500 text-white transition";

  const runStep = () => {
    const s = demoStages[step];
    AppState.simulateSurge = false;
    AppState.customOutflow = s.outflow;
    AppState.tributaryCusecs = s.trib;
    AppState.stormRainMm = s.rain;
    AppState.durationHours = s.dur;

    document.getElementById("select-duration").value = String(s.dur);
    document.getElementById("slider-rain").value = s.rain;
    document.getElementById("slider-rain-val").textContent = `${s.rain} mm`;
    document.getElementById("sim-mode-tag").textContent = s.label;

    refreshDashboard();
    step = (step + 1) % demoStages.length;
  };

  runStep();
  AppState.demoTimer = setInterval(runStep, 3500);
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

  // Duration & Live Demo Controls
  document.getElementById("select-duration").addEventListener("change", (e) => {
    stopLiveDemo();
    AppState.durationHours = parseFloat(e.target.value);
    refreshDashboard();
  });

  document.getElementById("btn-live-demo").addEventListener("click", toggleLiveDemo);

  // Button Bindings
  document.getElementById("btn-live-baseline").addEventListener("click", () => {
    stopLiveDemo();
    AppState.simulateSurge = false;
    AppState.customOutflow = null;
    AppState.tributaryCusecs = null;
    document.getElementById("sim-mode-tag").textContent = "LIVE BASELINE";
    refreshDashboard();
  });

  document.getElementById("btn-sim-surge").addEventListener("click", () => {
    stopLiveDemo();
    AppState.simulateSurge = true;
    AppState.customOutflow = 98800.0;
    AppState.tributaryCusecs = 15000.0;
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
    stopLiveDemo();
    const val = parseFloat(e.target.value);
    document.getElementById("slider-outflow-val").textContent = `${val.toLocaleString()} cusecs`;
    AppState.customOutflow = val;
    document.getElementById("sim-mode-tag").textContent = "MANUAL SCRUBBING";
    refreshDashboard();
  });

  document.getElementById("slider-rain").addEventListener("input", (e) => {
    stopLiveDemo();
    const val = parseFloat(e.target.value);
    document.getElementById("slider-rain-val").textContent = `${val} mm`;
    AppState.stormRainMm = val;
    refreshDashboard();
  });
});
// END OF FILE