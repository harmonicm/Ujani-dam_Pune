"""
Dynamic LULC & SCS-CN Urban/Basin Runoff Engine
Computes rainfall-runoff transformation, LULC impervious amplification (1990 vs 2026),
and physical attribution between urban pluvial sheetflow and upstream dam releases.
Project: bhima-hydro-ews
"""

from typing import Dict, Any

class DynamicLULCRunoffEngine:
    def __init__(self):
        # Sub-catchment parameterization (Sentinel-2 / Dynamic World LULC baselines)
        self.sub_basins = {
            "pune_pcmc_urban_core": {
                "name": "Pune-PCMC Metropolitan Core (Mula-Mutha-Pavana)",
                "area_km2": 1600.0,
                "cn_1990_baseline": 72.0,   # Pervious scrub, agricultural & open soil
                "cn_2026_current": 93.0,    # High-density concrete, IT parks, asphalt
                "mannings_n": 0.018
            },
            "upper_bhima_rural_belt": {
                "name": "Daund-Indapur-Baramati Agrarian Belt",
                "area_km2": 8166.0,
                "cn_1990_baseline": 68.0,
                "cn_2026_current": 78.0,    # Irrigated sugarcane & black cotton soil
                "mannings_n": 0.038
            }
        }

    @staticmethod
    def compute_scs_runoff_mm(precip_mm: float, curve_number: float) -> float:
        """
        Calculates direct surface runoff depth (mm) using USDA SCS-CN equations.
        S = (25400 / CN) - 254
        Ia = 0.2 * S
        Q = ((P - Ia)^2) / ((P - Ia) + S) for P > Ia
        """
        if precip_mm <= 0.0 or curve_number <= 0.0:
            return 0.0
        s_retention = (25400.0 / curve_number) - 254.0
        initial_abstraction = 0.2 * s_retention
        if precip_mm <= initial_abstraction:
            return 0.0
        effective_p = precip_mm - initial_abstraction
        runoff_mm = (effective_p ** 2) / (effective_p + s_retention)
        return round(runoff_mm, 2)

    def evaluate_lulc_and_urban_flood(
        self,
        storm_precip_mm: float,
        upstream_dam_release_cusecs: float = 35000.0
    ) -> Dict[str, Any]:
        """
        Evaluates LULC urbanization impacts in Pune-PCMC and attributes total flood flow
        between urban pluvial runoff and upstream Khadakwasla/Mulshi dam releases.
        """
        urban = self.sub_basins["pune_pcmc_urban_core"]
        
        # 1. Compare 1990 vs 2026 runoff depth for the same rainfall event
        q_1990_mm = self.compute_scs_runoff_mm(storm_precip_mm, urban["cn_1990_baseline"])
        q_2026_mm = self.compute_scs_runoff_mm(storm_precip_mm, urban["cn_2026_current"])
        
        if q_1990_mm > 0:
            lulc_amplification_pct = round(((q_2026_mm - q_1990_mm) / q_1990_mm) * 100.0, 2)
        else:
            lulc_amplification_pct = 0.0

        # 2. Convert 2026 urban runoff depth (mm) over area (km2) into volume and discharge
        # 1 mm over 1 km2 = 0.001 MCM; 1 TMC = 28.3168 MCM; 1 TMC/day = 11,574 cusecs
        urban_volume_mcm = round((q_2026_mm * urban["area_km2"]) / 1000.0, 2)
        urban_volume_tmc = round(urban_volume_mcm / 28.3168, 2)
        urban_pluvial_cusecs = round((urban_volume_mcm / 28.3168) * 11574.0, 0)

        # 3. Physical Attribution: Pluvial Urban Runoff vs Upstream Dam Releases
        combined_inflow_cusecs = urban_pluvial_cusecs + float(upstream_dam_release_cusecs)
        if combined_inflow_cusecs > 0:
            pluvial_share_pct = round((urban_pluvial_cusecs / combined_inflow_cusecs) * 100.0, 1)
            dam_share_pct = round(100.0 - pluvial_share_pct, 1)
        else:
            pluvial_share_pct, dam_share_pct = 0.0, 0.0

        # 4. Urban Ward Hotspot Inundation Status (Pune Municipal Core)
        ekta_nagar_depth_m = round((combined_inflow_cusecs / 100000.0) * 1.25, 2)
        bhide_bridge_depth_m = round((combined_inflow_cusecs / 100000.0) * 1.60, 2)

        return {
            "storm_precip_mm": storm_precip_mm,
            "urban_core_lulc_audit": {
                "sub_basin": urban["name"],
                "area_km2": urban["area_km2"],
                "cn_1990": urban["cn_1990_baseline"],
                "cn_2026": urban["cn_2026_current"],
                "runoff_1990_mm": q_1990_mm,
                "runoff_2026_mm": q_2026_mm,
                "lulc_runoff_amplification_pct": lulc_amplification_pct,
                "generated_volume_mcm": urban_volume_mcm,
                "generated_volume_tmc": urban_volume_tmc
            },
            "flow_attribution": {
                "urban_pluvial_runoff_cusecs": urban_pluvial_cusecs,
                "upstream_dam_release_cusecs": float(upstream_dam_release_cusecs),
                "combined_pulse_to_daund_cusecs": combined_inflow_cusecs,
                "pluvial_contribution_pct": pluvial_share_pct,
                "dam_release_contribution_pct": dam_share_pct
            },
            "pune_urban_hotspots": {
                "ekta_nagar_sinhagad_rd": {
                    "depth_m": ekta_nagar_depth_m,
                    "evacuate": ekta_nagar_depth_m >= 0.45
                },
                "baba_bhide_bridge": {
                    "depth_m": bhide_bridge_depth_m,
                    "road_closed": bhide_bridge_depth_m >= 0.30
                }
            }
        }

if __name__ == "__main__":
    engine = DynamicLULCRunoffEngine()
    # Test case: 120 mm extreme convective storm over Pune + 35,000 cusecs Khadakwasla release
    report = engine.evaluate_lulc_and_urban_flood(
        storm_precip_mm=120.0,
        upstream_dam_release_cusecs=35000.0
    )
    print("--- Dynamic LULC & Urban Pluvial Attribution Check ---")
    audit = report["urban_core_lulc_audit"]
    attr = report["flow_attribution"]
    hotspots = report["pune_urban_hotspots"]
    print(f"  1. 1990 Runoff (CN={audit['cn_1990']}): {audit['runoff_1990_mm']} mm")
    print(f"  2. 2026 Runoff (CN={audit['cn_2026']}): {audit['runoff_2026_mm']} mm (+{audit['lulc_runoff_amplification_pct']}% LULC amplification)")
    print(f"  3. Urban Runoff Volume: {audit['generated_volume_mcm']} MCM ({audit['generated_volume_tmc']} TMC)")
    print(f"  4. Attribution: {attr['urban_pluvial_runoff_cusecs']:.0f} cusecs Pluvial ({attr['pluvial_contribution_pct']}%) vs {attr['upstream_dam_release_cusecs']:.0f} cusecs Dam ({attr['dam_release_contribution_pct']}%)")
    print(f"  5. Ekta Nagar Depth: {hotspots['ekta_nagar_sinhagad_rd']['depth_m']} m (Evacuate: {hotspots['ekta_nagar_sinhagad_rd']['evacuate']})")
    print(f"  6. Bhide Bridge Depth: {hotspots['baba_bhide_bridge']['depth_m']} m (Road Closed: {hotspots['baba_bhide_bridge']['road_closed']})")