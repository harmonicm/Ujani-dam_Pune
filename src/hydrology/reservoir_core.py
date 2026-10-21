"""
Reservoir Mass Balance & Dynamic Rule Curve Calculator
Project: bhima-hydro-ews
"""

from typing import Dict, Any
from src.config import UJANI_CONFIG, STATIONS

class ReservoirMassBalance:
    def __init__(self):
        self.frl = UJANI_CONFIG["frl_meters"]
        self.gross_capacity_tmc = UJANI_CONFIG["gross_capacity_tmc"]
        self.live_capacity_tmc = UJANI_CONFIG["live_capacity_tmc"]
        self.dead_storage_tmc = UJANI_CONFIG["dead_capacity_tmc"]

    def compute_rule_curve_status(
        self,
        current_level_m: float,
        current_live_storage_tmc: float,
        inflow_cusecs: float,
        outflow_cusecs: float
    ) -> Dict[str, Any]:
        """
        Evaluates Ujani storage trajectory, time to FRL, and downstream risk.
        Hydrologic baseline: 1 TMC = 11,574 cusecs flowing for 24 hours.
        """
        net_flux_cusecs = float(inflow_cusecs - outflow_cusecs)
        
        # Remaining buffer to Full Reservoir Level (FRL)
        remaining_live_storage_tmc = max(0.0, float(self.live_capacity_tmc - current_live_storage_tmc))
        live_storage_pct = round((float(current_live_storage_tmc) / self.live_capacity_tmc) * 100.0, 2)
        
        # Compute time to fill remaining buffer
        if net_flux_cusecs > 0 and remaining_live_storage_tmc > 0:
            net_flux_tmc_per_day = net_flux_cusecs / 11574.0
            net_flux_tmc_per_hour = net_flux_tmc_per_day / 24.0
            hours_to_frl = round(remaining_live_storage_tmc / net_flux_tmc_per_hour, 1)
        elif remaining_live_storage_tmc == 0:
            hours_to_frl = 0.0
        else:
            hours_to_frl = -1.0  # Buffer not filling (outflow exceeds inflow or steady)

        # Evaluate downstream risk threshold at Pandharpur (110 km reach)
        pandharpur = STATIONS["pandharpur_downstream"]
        if outflow_cusecs >= pandharpur["danger_discharge_cusecs"]:
            pandharpur_alert = "CRITICAL_DANGER"
        elif outflow_cusecs >= pandharpur["alert_discharge_cusecs"]:
            pandharpur_alert = "WARNING_EVACUATION_REQUIRED"
        elif outflow_cusecs >= pandharpur["low_level_causeway_cusecs"]:
            pandharpur_alert = "ADVISORY_GHATS_SUBMERGED"
        else:
            pandharpur_alert = "NORMAL"

        return {
            "current_level_m": current_level_m,
            "live_storage_pct": live_storage_pct,
            "remaining_buffer_tmc": round(remaining_live_storage_tmc, 2),
            "net_flux_cusecs": round(net_flux_cusecs, 2),
            "hours_to_frl": hours_to_frl,
            "pandharpur_alert_level": pandharpur_alert,
            "estimated_arrival_at_ghats_hours": pandharpur["travel_time_from_ujani_hours"]
        }

if __name__ == "__main__":
    model = ReservoirMassBalance()
    # Test case: Ujani at 96% capacity receiving heavy inflow from upstream Pune dams
    status = model.compute_rule_curve_status(
        current_level_m=497.10,
        current_live_storage_tmc=51.50,
        inflow_cusecs=85000.0,
        outflow_cusecs=45000.0
    )
    print("--- Reservoir Mass Balance Self-Check ---")
    for k, v in status.items():
        print(f"  {k}: {v}")