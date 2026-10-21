"""
Hydrodynamic Post-Processor, GeoJSON Vectorizer & Agronomic Triage
Converts corridor solver output into MapLibre GeoJSON layers and calculates
submerged crop area and SDRF relief compensation estimates.
Project: bhima-hydro-ews
"""

import json
from typing import Dict, Any
from src.config import OUTPUTS_DIR, UJANI_CONFIG, STATIONS
from src.hydrodynamics.run_solver import CorridorHydrodynamicSolver

GEOJSON_OUTPUT_FILE = OUTPUTS_DIR / "vector_tiles" / "corridor_flood_map.geojson"

class FloodPostProcessor:
    def __init__(self):
        self.solver = CorridorHydrodynamicSolver()
        GEOJSON_OUTPUT_FILE.parent.mkdir(parents=True, exist_ok=True)

    @staticmethod
    def get_depth_color_hex(depth_m: float) -> str:
        """
        Maps water depth (m) to accessible high-contrast UI color ramp:
        0.05 to 0.30 m: Sky Cyan (#38bdf8)
        0.30 to 0.75 m: Amber Warning (#f59e0b)
        0.75 to 1.50 m: Orange-Red (#ef4444)
        Above 1.50 m:   Deep Crimson (#991b1b)
        """
        if depth_m >= 1.50:
            return "#991b1b"
        elif depth_m >= 0.75:
            return "#ef4444"
        elif depth_m >= 0.30:
            return "#f59e0b"
        return "#38bdf8"

    def generate_corridor_package(self, outflow_cusecs: float, duration_hours: float = 76.0) -> Dict[str, Any]:
        """
        Runs the hydrodynamic corridor solver, writes GeoJSON features for MapLibre GL,
        and computes agricultural crop hypoxia loss & SDRF relief estimates.
        """
        sim = self.solver.run_corridor_simulation(outflow_cusecs=outflow_cusecs)
        overbank_depth = sim["overbank_floodplain_depth_m"]
        color_hex = self.get_depth_color_hex(overbank_depth)

        # Half-width offset in degrees latitude/longitude (~111,000 m per degree)
        half_width_deg = round((sim["total_inundation_width_m"] / 2.0) / 111000.0, 5)

        u_lat, u_lon = UJANI_CONFIG["coordinates"]["lat"], UJANI_CONFIG["coordinates"]["lon"]
        p_lat = STATIONS["pandharpur_downstream"]["lat"]
        p_lon = STATIONS["pandharpur_downstream"]["lon"]

        # Construct dynamic flood corridor polygon + bridge crossing point features
        features = [
            {
                "type": "Feature",
                "properties": {
                    "feature_type": "flood_corridor_polygon",
                    "outflow_cusecs": sim["outflow_cusecs"],
                    "channel_depth_m": sim["channel_flow_depth_m"],
                    "overbank_depth_m": overbank_depth,
                    "inundation_width_m": sim["total_inundation_width_m"],
                    "fill_color": color_hex,
                    "fill_opacity": 0.55
                },
                "geometry": {
                    "type": "Polygon",
                    "coordinates": [[
                        [round(u_lon - half_width_deg, 5), round(u_lat, 5)],
                        [round(u_lon + half_width_deg, 5), round(u_lat, 5)],
                        [round(p_lon + half_width_deg, 5), round(p_lat, 5)],
                        [round(p_lon - half_width_deg, 5), round(p_lat, 5)],
                        [round(u_lon - half_width_deg, 5), round(u_lat, 5)]
                    ]]
                }
            }
        ]

        for node in sim["corridor_crossings"]:
            node_color = "#ef4444" if not node["passable"] else "#22c55e"
            features.append({
                "type": "Feature",
                "properties": {
                    "feature_type": "bridge_crossing",
                    "id": node["id"],
                    "name": node["name"],
                    "status": node["status"],
                    "passable": node["passable"],
                    "depth_over_deck_m": node["depth_over_deck_m"],
                    "wave_arrival_hours": node["wave_arrival_hours"],
                    "marker_color": node_color
                },
                "geometry": {
                    "type": "Point",
                    "coordinates": [node["coordinates"]["lon"], node["coordinates"]["lat"]]
                }
            })

        geojson_payload = {
            "type": "FeatureCollection",
            "features": features
        }

        with open(GEOJSON_OUTPUT_FILE, "w", encoding="utf-8") as f:
            json.dump(geojson_payload, f, indent=2)

        # Agronomic Triage: Calculate submerged agricultural area along the 110 km reach
        # Only overbank spread beyond the 220 m natural channel inundates riparian farmland
        overbank_spread_m = max(0.0, sim["total_inundation_width_m"] - 220.0)
        submerged_area_hectares = round((overbank_spread_m * (110.0 * 1000.0)) / 10000.0, 1)

        hypoxia_active = duration_hours >= 72.0 and submerged_area_hectares > 0.0
        # SDRF irrigated perennial/cash crop compensation norm: Rs 22,500 per hectare
        sdrf_relief_inr_lakhs = round((submerged_area_hectares * 22500.0) / 100000.0, 2) if hypoxia_active else 0.0

        return {
            "simulation_summary": sim,
            "agronomic_triage": {
                "submerged_farmland_hectares": submerged_area_hectares,
                "inundation_duration_hours": duration_hours,
                "root_hypoxia_triggered": hypoxia_active,
                "estimated_sdrf_compensation_lakhs_inr": sdrf_relief_inr_lakhs,
                "affected_talukas": ["Madha", "Malshiras", "Pandharpur", "Mangalwedha"] if submerged_area_hectares > 0 else []
            },
            "geojson_file_saved": str(GEOJSON_OUTPUT_FILE.relative_to(OUTPUTS_DIR.parent.parent)),
            "geojson": geojson_payload
        }

if __name__ == "__main__":
    processor = FloodPostProcessor()
    pkg = processor.generate_corridor_package(outflow_cusecs=98800.0, duration_hours=76.0)
    agro = pkg["agronomic_triage"]
    print("--- Post-Processor & Agronomic Triage Check ---")
    print(f"  1. GeoJSON Features Generated: {len(pkg['geojson']['features'])}")
    print(f"  2. Flood Polygon Color Hex: {pkg['geojson']['features'][0]['properties']['fill_color']}")
    print(f"  3. Submerged Farmland: {agro['submerged_farmland_hectares']} hectares")
    print(f"  4. Root Hypoxia Triggered (76h): {agro['root_hypoxia_triggered']}")
    print(f"  5. Estimated SDRF Relief Payout: Rs {agro['estimated_sdrf_compensation_lakhs_inr']} Lakhs")