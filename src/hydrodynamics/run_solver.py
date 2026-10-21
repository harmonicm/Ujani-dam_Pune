"""
Corridor Hydrodynamic Solver (Ujani Dam Toe to Pandharpur 110 km Reach)
Solves dynamic channel flow depth, velocity, flood wave arrival time,
road/bridge deck submergence, and effluent flush status.
Project: bhima-hydro-ews
"""

from typing import Dict, Any, List
from src.config import PASSABILITY_THRESHOLDS


class CorridorHydrodynamicSolver:
    def __init__(self):
        self.reach_length_km = 110.0
        self.channel_width_m = 220.0
        self.bed_slope = 0.00045
        self.mannings_n = 0.032
        self.bankfull_depth_m = 4.20

        self.corridor_crossings: List[Dict[str, Any]] = [
            {
                "id": "karkamb_kt_weir",
                "name": "Karkamb-Jeur KT Weir & Causeway",
                "distance_km": 32.0,
                "lat": 17.9210,
                "lon": 75.2140,
                "deck_clearance_m": 3.80,
                "road_type": "Rural Arterial / KT Bund"
            },
            {
                "id": "tembhurni_pandharpur_sh",
                "name": "Tembhurni-Pandharpur State Highway Bridge (SH-141)",
                "distance_km": 64.0,
                "lat": 17.8150,
                "lon": 75.2780,
                "deck_clearance_m": 5.20,
                "road_type": "State Highway"
            },
            {
                "id": "pandharpur_ghat_causeway",
                "name": "Pandharpur Chandrabhaga Low-Level Causeway",
                "distance_km": 108.0,
                "lat": 17.6815,
                "lon": 75.3245,
                "deck_clearance_m": 4.10,
                "road_type": "Pilgrim & Municipal Access"
            },
            {
                "id": "nh65_sarkoli_bridge",
                "name": "Sarkoli-Mangalwedha High-Level Bridge",
                "distance_km": 122.0,
                "lat": 17.6120,
                "lon": 75.3850,
                "deck_clearance_m": 6.50,
                "road_type": "National / Regional Corridor"
            }
        ]

    def run_corridor_simulation(self, outflow_cusecs: float) -> Dict[str, Any]:
        q_cms = round(float(outflow_cusecs) * 0.0283168, 2)

        if q_cms <= 0.0:
            h_m = 0.50
            velocity_ms = 0.25
        else:
            denom = self.channel_width_m * (self.bed_slope ** 0.5)
            h_m = round(((q_cms * self.mannings_n) / denom) ** 0.6, 2)
            velocity_ms = round(q_cms / (self.channel_width_m * h_m), 2)

        wave_speed_kmh = round(max(1.5, velocity_ms * 3.6), 2)
        travel_time_hours = round(self.reach_length_km / wave_speed_kmh, 1)

        overbank_depth_m = round(max(0.0, h_m - self.bankfull_depth_m), 2)
        lateral_spread_m = round(self.channel_width_m + (overbank_depth_m * 450.0), 1)

        flotation_limit = PASSABILITY_THRESHOLDS["light_vehicle_flotation_depth_m"]
        heavy_limit = PASSABILITY_THRESHOLDS["heavy_truck_cutoff_depth_m"]

        crossing_status = []
        severed_count = 0

        for node in self.corridor_crossings:
            depth_over_deck = round(max(0.0, h_m - node["deck_clearance_m"]), 2)
            arrival_hr = round(node["distance_km"] / wave_speed_kmh, 1)

            if depth_over_deck >= heavy_limit:
                status = "TOTAL_SEVERANCE"
                passable = False
                severed_count += 1
            elif depth_over_deck >= flotation_limit:
                status = "LIGHT_VEHICLE_CUTOFF"
                passable = False
                severed_count += 1
            elif depth_over_deck > 0.0:
                status = "SHALLOW_OVERTOPPING_CAUTION"
                passable = True
            else:
                status = "PASSABLE_DRY"
                passable = True

            crossing_status.append({
                "id": node["id"],
                "name": node["name"],
                "distance_km": node["distance_km"],
                "coordinates": {"lat": node["lat"], "lon": node["lon"]},
                "deck_clearance_m": node["deck_clearance_m"],
                "depth_over_deck_m": depth_over_deck,
                "wave_arrival_hours": arrival_hr,
                "status": status,
                "passable": passable
            })

        if 5000.0 <= outflow_cusecs <= 35000.0:
            water_quality_advisory = "FIRST_FLUSH_POLLUTION_HIGH (Suspend untreated drinking intake)"
        elif outflow_cusecs > 35000.0:
            water_quality_advisory = "HIGH_TURBIDITY_DILUTED_SURGE (Increase alum/chlorination dosing)"
        else:
            water_quality_advisory = "STAGNANT_BASEFLOW_MONITOR_NITRATES"

        return {
            "outflow_cusecs": float(outflow_cusecs),
            "discharge_cms": q_cms,
            "channel_flow_depth_m": h_m,
            "overbank_floodplain_depth_m": overbank_depth_m,
            "flow_velocity_ms": velocity_ms,
            "wave_speed_kmh": wave_speed_kmh,
            "pandharpur_arrival_time_hours": travel_time_hours,
            "total_inundation_width_m": lateral_spread_m,
            "severed_bridges_count": severed_count,
            "water_quality_advisory": water_quality_advisory,
            "corridor_crossings": crossing_status
        }


if __name__ == "__main__":
    solver = CorridorHydrodynamicSolver()
    sim = solver.run_corridor_simulation(outflow_cusecs=98800.0)
    print("--- 2D Corridor Hydrodynamic Solver Check (98,800 cusecs) ---")
    print(f"  1. Discharge: {sim['outflow_cusecs']} cusecs ({sim['discharge_cms']} m3/s)")
    print(f"  2. Channel Depth: {sim['channel_flow_depth_m']} m | Overbank Depth: {sim['overbank_floodplain_depth_m']} m")
    print(f"  3. Velocity: {sim['flow_velocity_ms']} m/s ({sim['wave_speed_kmh']} km/h)")
    print(f"  4. Pandharpur Wave Arrival Time: {sim['pandharpur_arrival_time_hours']} hours")
    print(f"  5. Lateral Floodplain Width: {sim['total_inundation_width_m']} m")
    print(f"  6. Severed Crossings: {sim['severed_bridges_count']} of {len(sim['corridor_crossings'])}")
    for c in sim["corridor_crossings"]:
        print(f"     - {c['name']}: Overtopping {c['depth_over_deck_m']} m [{c['status']}] (ETA: +{c['wave_arrival_hours']}h)")