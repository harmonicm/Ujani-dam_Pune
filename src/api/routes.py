# API Endpoints for bhima-hydro-ews
import math
from fastapi import APIRouter, Query
from typing import Dict, Any, Optional

from src.ingestion.weather_forecast import WeatherForecastService
from src.ingestion.dam_telemetry import DamTelemetryService
from src.ingestion.river_gauge import RiverGaugeService
from src.hydrology.reservoir_core import ReservoirMassBalance
from src.hydrology.scs_runoff import DynamicLULCRunoffEngine
from src.hydrodynamics.postprocess import FloodPostProcessor
from src.config import UJANI_CONFIG, STATIONS, PASSABILITY_THRESHOLDS

router = APIRouter(prefix="/api/v1")

weather_service = WeatherForecastService()
dam_service = DamTelemetryService()
gauge_service = RiverGaugeService()
reservoir_model = ReservoirMassBalance()
lulc_engine = DynamicLULCRunoffEngine()
post_processor = FloodPostProcessor()


@router.get("/status")
def get_system_health() -> Dict[str, Any]:
    return {
        "system": "Bhima-Ujani Hydrodynamic Early Warning System (BU-EWS)",
        "version": "1.1.0",
        "dam": UJANI_CONFIG["name"],
        "monitored_reach": "Ujani Dam to Pandharpur (110 km)"
    }


@router.get("/telemetry/live")
def get_live_telemetry(
    simulate: bool = Query(False, description="Simulate monsoon surge"),
    custom_outflow_cusecs: Optional[float] = Query(None, description="Override outflow for interactive slider")
) -> Dict[str, Any]:
    dam_status = dict(dam_service.fetch_live_status(simulate_flood_scenario=simulate))

    if custom_outflow_cusecs is not None:
        outflow = float(custom_outflow_cusecs)
        canal_q = float(dam_status["canal_outflow_cusecs"])
        spillway_q = max(0.0, outflow - canal_q)

        # Dynamically compute open radial gates (41 gates max, ~3,500 cusecs per gate at normal head)
        if spillway_q > 0.0:
            gates_open = min(41, max(1, math.ceil(spillway_q / 3500.0)))
            # Synchronize realistic monsoon inflow and high reservoir level when gates are open
            inflow = max(float(dam_status["inflow_cusecs"]), round(outflow * 1.12, 0))
            water_level = min(497.58, round(495.80 + (min(outflow, 125000.0) / 125000.0) * 1.70, 2))
            live_tmc = min(53.58, round(41.75 + (min(outflow, 125000.0) / 125000.0) * 11.20, 2))
        else:
            gates_open = 0
            inflow = 8500.0
            water_level = 495.80
            live_tmc = 41.75

        dam_status["total_outflow_cusecs"] = outflow
        dam_status["spillway_outflow_cusecs"] = spillway_q
        dam_status["gates_open_count"] = gates_open
        dam_status["inflow_cusecs"] = inflow
        dam_status["water_level_m"] = water_level
        dam_status["live_storage_tmc"] = live_tmc
        dam_status["live_storage_percent"] = round((live_tmc / UJANI_CONFIG["live_capacity_tmc"]) * 100.0, 2)
        dam_status["data_source"] = "INTERACTIVE_SLIDER_OVERRIDE"

    balance = reservoir_model.compute_rule_curve_status(
        current_level_m=dam_status["water_level_m"],
        current_live_storage_tmc=dam_status["live_storage_tmc"],
        inflow_cusecs=dam_status["inflow_cusecs"],
        outflow_cusecs=dam_status["total_outflow_cusecs"]
    )

    gauges = gauge_service.get_station_readings(
        current_ujani_outflow=dam_status["total_outflow_cusecs"]
    )

    return {
        "telemetry": dam_status,
        "reservoir_mass_balance": balance,
        "river_gauges": gauges
    }


@router.get("/hydrodynamics/corridor")
def get_corridor_hydrodynamics(
    simulate: bool = Query(False, description="Simulate monsoon surge"),
    custom_outflow_cusecs: Optional[float] = Query(None, description="Custom discharge in cusecs"),
    duration_hours: float = Query(76.0, description="Flood duration in hours for crop hypoxia audit")
) -> Dict[str, Any]:
    if custom_outflow_cusecs is not None:
        outflow = float(custom_outflow_cusecs)
    else:
        dam_status = dam_service.fetch_live_status(simulate_flood_scenario=simulate)
        outflow = float(dam_status["total_outflow_cusecs"])

    return post_processor.generate_corridor_package(
        outflow_cusecs=outflow,
        duration_hours=duration_hours
    )


@router.get("/hydrology/urban-lulc")
def get_urban_lulc_attribution(
    storm_precip_mm: float = Query(120.0, description="Storm rainfall depth over Pune-PCMC in mm"),
    upstream_dam_release_cusecs: float = Query(35000.0, description="Upstream Khadakwasla/Mulshi release in cusecs")
) -> Dict[str, Any]:
    return lulc_engine.evaluate_lulc_and_urban_flood(
        storm_precip_mm=storm_precip_mm,
        upstream_dam_release_cusecs=upstream_dam_release_cusecs
    )


@router.get("/forecast/rainfall-72h")
def get_rainfall_forecast() -> Dict[str, Any]:
    return weather_service.fetch_72h_precipitation()


@router.get("/alerts/civic")
def get_civic_alerts(
    simulate: bool = Query(False),
    custom_outflow_cusecs: Optional[float] = Query(None)
) -> Dict[str, Any]:
    if custom_outflow_cusecs is not None:
        outflow = float(custom_outflow_cusecs)
    else:
        dam_status = dam_service.fetch_live_status(simulate_flood_scenario=simulate)
        outflow = float(dam_status["total_outflow_cusecs"])

    pandharpur_cfg = STATIONS["pandharpur_downstream"]

    alerts = []
    if outflow >= pandharpur_cfg["danger_discharge_cusecs"]:
        alerts.append({
            "level": "CRITICAL",
            "region": "Pandharpur & Solapur Rural",
            "message_en": f"Discharge at {outflow:.0f} cusecs exceeds danger threshold. 8 KT-weirs submerged. Evacuate low-lying riverside wards immediately.",
            "message_mr": f"उजनी धरणातून विसर्ग {outflow:.0f} क्युसेक झाला आहे. पंढरपुरातील नदीकाठच्या नागरिकांनी तात्काळ सुरक्षित स्थळी स्थलांतर करावे.",
            "action_required": "CIVILIAN_EVACUATION"
        })
    elif outflow >= pandharpur_cfg["alert_discharge_cusecs"]:
        alerts.append({
            "level": "WARNING",
            "region": "Pandharpur Chandrabhaga Basin",
            "message_en": f"Spillway release ({outflow:.0f} cusecs) reaching temple perimeters and Vyas Narayan Nagar. Caution advised.",
            "message_mr": "चंद्रभागा वाळवंट आणि मंदिर परिसरात पाणी शिरण्याची शक्यता. प्रशासनाकडून सतर्कतेचा इशारा.",
            "action_required": "RELOCATE_RIVERBED_VENDORS"
        })
    elif outflow >= pandharpur_cfg["low_level_causeway_cusecs"]:
        alerts.append({
            "level": "ADVISORY",
            "region": "Downstream Causeways",
            "message_en": "Low-level causeways and ghat steps submerged. Prohibit swimming and riverbed crossings.",
            "message_mr": "नदीपात्रातील पायऱ्या व बंधारे पाण्याखाली. नागरिकांनी नदीपात्रात जाणे टाळावे.",
            "action_required": "CLOSE_LOW_LEVEL_BRIDGES"
        })
    else:
        alerts.append({
            "level": "NORMAL",
            "region": "Entire Basin",
            "message_en": "Discharge within safe channel carrying capacity.",
            "message_mr": "नदीपात्रातील विसर्ग सुरक्षित मर्यादेत आहे.",
            "action_required": "MONITOR"
        })

    return {
        "active_discharge_cusecs": outflow,
        "passability_depth_m": PASSABILITY_THRESHOLDS["light_vehicle_flotation_depth_m"],
        "alerts": alerts
    }
# END OF FILE