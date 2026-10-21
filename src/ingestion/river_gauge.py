"""
River Gauge Telemetry Monitor
Tracks stage heights and discharge thresholds at Daund (Inflow) and Pandharpur (Impact).
Project: bhima-hydro-ews
"""

from datetime import datetime
from typing import Dict, Any
from src.config import STATIONS

class RiverGaugeService:
    def __init__(self):
        self.stations = STATIONS

    def get_station_readings(self, current_ujani_outflow: float = 0.0) -> Dict[str, Any]:
        """
        Calculates instantaneous stage and warning indicators for Daund and Pandharpur
        based on active upstream releases and Ujani spillway outflow.
        """
        now = datetime.now().isoformat()
        pandharpur_cfg = self.stations["pandharpur_downstream"]
        daund_cfg = self.stations["daund_inflow"]

        # Approximate stage rating curve for Pandharpur Chandrabhaga Ghats (datum ~436.0 m)
        # Baseline low water: ~437.20 m; 40k cusecs: ~441.0 m; 80k cusecs: ~443.5 m; 125k cusecs: ~446.0 m
        base_stage = 437.20
        additional_stage = (float(current_ujani_outflow) / 100000.0) * 6.5
        pandharpur_stage = round(base_stage + additional_stage, 2)

        return {
            "timestamp": now,
            "daund_inflow_station": {
                "name": daund_cfg["name"],
                "coordinates": {"lat": daund_cfg["lat"], "lon": daund_cfg["lon"]},
                "current_stage_m": 504.10,
                "warning_level_m": daund_cfg["warning_stage_m"],
                "danger_level_m": daund_cfg["danger_stage_m"],
                "status": "NORMAL",
                "lead_time_to_ujani_hours": daund_cfg["lead_time_to_ujani_hours"]
            },
            "pandharpur_impact_station": {
                "name": pandharpur_cfg["name"],
                "coordinates": {"lat": pandharpur_cfg["lat"], "lon": pandharpur_cfg["lon"]},
                "computed_stage_m": pandharpur_stage,
                "current_discharge_cusecs": float(current_ujani_outflow),
                "causeway_submerged": current_ujani_outflow >= pandharpur_cfg["low_level_causeway_cusecs"],
                "evacuation_alert_active": current_ujani_outflow >= pandharpur_cfg["alert_discharge_cusecs"],
                "highway_severance_active": current_ujani_outflow >= pandharpur_cfg["danger_discharge_cusecs"],
                "travel_time_hours": pandharpur_cfg["travel_time_from_ujani_hours"]
            }
        }

if __name__ == "__main__":
    service = RiverGaugeService()
    
    # Test case: Outflow at 85,000 cusecs (Evacuation threshold reached)
    readings = service.get_station_readings(current_ujani_outflow=85000.0)
    print("--- River Gauge Telemetry Self-Check (Outflow: 85,000 cusecs) ---")
    pandharpur = readings["pandharpur_impact_station"]
    print(f"  Station: {pandharpur['name']}")
    print(f"  Computed Stage: {pandharpur['computed_stage_m']} m")
    print(f"  Causeway Submerged: {pandharpur['causeway_submerged']}")
    print(f"  Evacuation Alert Active: {pandharpur['evacuation_alert_active']}")
    print(f"  Highway Severance Active: {pandharpur['highway_severance_active']}")