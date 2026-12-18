# Hydrodynamic Post-Processor, Meandering GeoJSON Vectorizer & Agronomic Triage
import json
from typing import Dict, Any, List, Tuple
from src.config import OUTPUTS_DIR
from src.hydrodynamics.run_solver import CorridorHydrodynamicSolver
from src.economics.stakeholder_triage import StakeholderTriageEngine

GEOJSON_OUTPUT_FILE = OUTPUTS_DIR / "vector_tiles" / "corridor_flood_map.geojson"

# True 10-point meandering centerline of the Bhima River (Ujani Spillway -> Pandharpur -> Sarkoli)
BHIMA_RIVER_CENTERLINE: List[Tuple[float, float]] = [
    (75.1200, 18.0739),  # Ujani Dam Toe
    (75.1480, 18.0150),  # Pitkeshwar / Indapur East Bend
    (75.1820, 17.9680),  # Nimgaon / Akluj North Meander
    (75.2140, 17.9210),  # Karkamb-Jeur KT Weir Crossing
    (75.2490, 17.8720),  # Velapur / Malshiras Bend
    (75.2780, 17.8150),  # Tembhurni-Pandharpur SH-141 Bridge
    (75.2960, 17.7520),  # Bohali / Pandharpur North Approach
    (75.3245, 17.6815),  # Pandharpur Chandrabhaga Causeway
    (75.3490, 17.6480),  # Gopalpur Confluence Bend
    (75.3850, 17.6120),  # Sarkoli-Mangalwedha Bridge
]


class FloodPostProcessor:
    def __init__(self):
        self.solver = CorridorHydrodynamicSolver()
        self.stakeholder_engine = StakeholderTriageEngine()
        GEOJSON_OUTPUT_FILE.parent.mkdir(parents=True, exist_ok=True)

    @staticmethod
    def get_depth_color_hex(depth_m: float) -> str:
        if depth_m >= 1.50:
            return "#991b1b"
        elif depth_m >= 0.75:
            return "#ef4444"
        elif depth_m >= 0.30:
            return "#f59e0b"
        return "#38bdf8"

    def generate_corridor_package(self, outflow_cusecs: float, duration_hours: float = 76.0) -> Dict[str, Any]:
        sim = self.solver.run_corridor_simulation(outflow_cusecs=outflow_cusecs)
        overbank_depth = sim["overbank_floodplain_depth_m"]
        color_hex = self.get_depth_color_hex(overbank_depth)

        # Convert inundation width (meters) into visual geographic buffer (degrees)
        # Minimum visual buffer of 0.0045 deg (~500m) so the river channel is clearly visible on MapLibre
        real_half_deg = (sim["total_inundation_width_m"] / 2.0) / 111000.0
        visual_half_deg = round(max(0.0045, real_half_deg * 1.8), 5)

        left_bank = [[round(lon - visual_half_deg, 5), round(lat, 5)] for lon, lat in BHIMA_RIVER_CENTERLINE]
        right_bank = [[round(lon + visual_half_deg, 5), round(lat, 5)] for lon, lat in reversed(BHIMA_RIVER_CENTERLINE)]
        polygon_ring = left_bank + right_bank + [left_bank[0]]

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
                    "fill_opacity": 0.60
                },
                "geometry": {
                    "type": "Polygon",
                    "coordinates": [polygon_ring]
                }
            },
            {
                "type": "Feature",
                "properties": {
                    "feature_type": "river_thalweg_line",
                    "name": "Bhima (Chandrabhaga) Mainstem Thalweg"
                },
                "geometry": {
                    "type": "LineString",
                    "coordinates": [[lon, lat] for lon, lat in BHIMA_RIVER_CENTERLINE]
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

        overbank_spread_m = max(0.0, sim["total_inundation_width_m"] - 220.0)
        submerged_area_hectares = round((overbank_spread_m * (110.0 * 1000.0)) / 10000.0, 1)

        hypoxia_active = duration_hours >= 72.0 and submerged_area_hectares > 0.0
        sdrf_relief_inr_lakhs = round((submerged_area_hectares * 22500.0) / 100000.0, 2) if hypoxia_active else 0.0

        pandharpur_stage = round(437.39 + (float(outflow_cusecs) / 100000.0) * 6.5, 2)
        est_reservoir_level = min(497.58, round(495.80 + (min(float(outflow_cusecs), 125000.0) / 125000.0) * 1.70, 2))

        stakeholder_triage = self.stakeholder_engine.evaluate(
            effective_discharge_cusecs=float(outflow_cusecs),
            reservoir_level_m=est_reservoir_level,
            pandharpur_stage_m=pandharpur_stage,
            submerged_ha=submerged_area_hectares,
            duration_hours=duration_hours,
            wave_eta_hours=sim["pandharpur_arrival_time_hours"],
            velocity_ms=sim["flow_velocity_ms"]
        )

        return {
            "simulation_summary": sim,
            "agronomic_triage": {
                "submerged_farmland_hectares": submerged_area_hectares,
                "inundation_duration_hours": duration_hours,
                "root_hypoxia_triggered": hypoxia_active,
                "estimated_sdrf_compensation_lakhs_inr": sdrf_relief_inr_lakhs,
                "affected_talukas": ["Madha", "Malshiras", "Pandharpur", "Mangalwedha"] if submerged_area_hectares > 0 else []
            },
            "stakeholder_triage": stakeholder_triage,
            "geojson_file_saved": str(GEOJSON_OUTPUT_FILE.relative_to(OUTPUTS_DIR.parent.parent)),
            "geojson": geojson_payload
        }


if __name__ == "__main__":
    processor = FloodPostProcessor()
    pkg = processor.generate_corridor_package(outflow_cusecs=88000.0, duration_hours=76.0)
    agro = pkg["agronomic_triage"]
    st = pkg["stakeholder_triage"]
    poly_coords = pkg["geojson"]["features"][0]["geometry"]["coordinates"][0]
    print("--- Upgraded Meandering Post-Processor Check (88,000 cusecs) ---")
    print(f"  1. Total GeoJSON Features: {len(pkg['geojson']['features'])} (Polygon + Thalweg + 4 Bridges)")
    print(f"  2. Meandering Polygon Vertices: {len(poly_coords)} vertices")
    print(f"  3. Flood Polygon Color Hex: {pkg['geojson']['features'][0]['properties']['fill_color']}")
    print(f"  4. Submerged Farmland: {agro['submerged_farmland_hectares']} ha | SDRF: Rs {agro['estimated_sdrf_compensation_lakhs_inr']} Lakhs")
    print(f"  5. Insurance Tier: {st['crop_insurance']['trigger_tier']} | Fishermen Status: {st['fishermen']['status']}")
# END OF FILE