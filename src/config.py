"""
Core Configuration & Hydrologic Constants
Project: bhima-hydro-ews (Bhima Basin - Ujani Dam Early Warning System)
"""

from pathlib import Path

# Base Paths
BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
RAW_DATA_DIR = DATA_DIR / "raw"
PROCESSED_DATA_DIR = DATA_DIR / "processed"
OUTPUTS_DIR = DATA_DIR / "outputs"

# Ujani Dam Official Hydrologic Constants (CWC / WRD Maharashtra)
UJANI_CONFIG = {
    "name": "Ujani Dam (Bhima Irrigation Project)",
    "river": "Bhima River (Krishna Basin)",
    "coordinates": {"lat": 18.0739, "lon": 75.1200},  # 18°04'26"N, 75°07'12"E
    "frl_meters": 497.58,                            # Full Reservoir Level (FRL)
    "hfl_meters": 498.83,                            # High Flood Level (HFL)
    "mddl_meters": 470.00,                           # Minimum Drawdown Level (MDDL / Sill)
    "gross_capacity_tmc": 117.20,                    # Total capacity (3,320 MCM)
    "live_capacity_tmc": 53.58,                      # Live usable storage (1,517 MCM)
    "dead_capacity_tmc": 63.65,                      # Dead storage (1,802 MCM)
    "total_gates": 41,                               # Radial spillway gates (12m x 6.5m)
    "spillway_capacity_cusecs": 555000.0,            # Max design discharge (15,717 m³/s)
}

# Critical Upstream & Downstream Monitoring Nodes
STATIONS = {
    "daund_inflow": {
        "name": "Daund CWC Gauge",
        "description": "Primary inflow confluence from 22 Pune dams",
        "lat": 18.4670,
        "lon": 74.5940,
        "warning_stage_m": 506.0,
        "danger_stage_m": 508.5,
        "lead_time_to_ujani_hours": 12.0
    },
    "pandharpur_downstream": {
        "name": "Pandharpur Chandrabhaga Ghats",
        "description": "Primary high-vulnerability urban & temple node",
        "lat": 17.6778,
        "lon": 75.3278,
        "low_level_causeway_cusecs": 40000.0,   # Ghats and sand bed start submerging
        "alert_discharge_cusecs": 80000.0,      # Vyas Narayan Nagar / riverside colonies
        "danger_discharge_cusecs": 125000.0,    # Major road cuts & 8 KT-weirs submerged
        "travel_time_from_ujani_hours": 14.0    # 12 to 18 hr flood wave travel lag
    }
}

# Geographic Bounding Box: Ujani Dam Toe -> Pandharpur -> Solapur Border (Reach B)
MODEL_BBOX = {
    "min_lat": 17.50,
    "max_lat": 18.20,
    "min_lon": 75.00,
    "max_lon": 75.70
}

# API Endpoints
API_ENDPOINTS = {
    "open_meteo_forecast": "https://api.open-meteo.com/v1/forecast",
    "cwc_rsms": "https://rsms.cwc.gov.in/api/v1/reservoir-levels",
    "wrd_pravah": "https://pravah.synthesys.in/api/v1/dam-data"
}

# Physical Thresholds for Infrastructure Severance
PASSABILITY_THRESHOLDS = {
    "pedestrian_safety_depth_m": 0.15,
    "light_vehicle_flotation_depth_m": 0.30,   # Standard cars float and engine cuts
    "heavy_truck_cutoff_depth_m": 0.60,
    "crop_hypoxia_duration_hours": 72.0        # Rice/Sugarcane root death duration
}