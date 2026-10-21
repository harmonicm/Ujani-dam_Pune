"""
Complete API Endpoint Verification Suite
Tests telemetry, 2D corridor hydrodynamics, urban LULC attribution, and civic alerts.
Project: bhima-hydro-ews
"""

import sys
import asyncio
import httpx
from src.api.main import app

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")


async def run_api_checks() -> None:
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        r_status = await client.get("/api/v1/status")
        r_telemetry = await client.get("/api/v1/telemetry/live")
        r_sim = await client.get("/api/v1/telemetry/live?simulate=true")
        r_corridor = await client.get("/api/v1/hydrodynamics/corridor?simulate=true")
        r_lulc = await client.get("/api/v1/hydrology/urban-lulc?storm_precip_mm=120&upstream_dam_release_cusecs=35000")
        r_alerts = await client.get("/api/v1/alerts/civic?custom_outflow_cusecs=130000")

        corridor_data = r_corridor.json()
        lulc_data = r_lulc.json()

        print("--- Complete Backend API Self-Check ---")
        print("1. Status Endpoint HTTP:", r_status.status_code, "|", r_status.json()["system"])
        print("2. Live Baseline Outflow:", r_telemetry.json()["telemetry"]["total_outflow_cusecs"], "cusecs")
        print("3. Simulated Surge Outflow:", r_sim.json()["telemetry"]["total_outflow_cusecs"], "cusecs")
        print(
            "4. Corridor Hydrodynamics:",
            corridor_data["simulation_summary"]["channel_flow_depth_m"], "m depth |",
            corridor_data["simulation_summary"]["severed_bridges_count"], "bridges severed |",
            "GeoJSON features:", len(corridor_data["geojson"]["features"])
        )
        print(
            "5. Agronomic Triage:",
            corridor_data["agronomic_triage"]["submerged_farmland_hectares"], "ha |",
            "SDRF Rs", corridor_data["agronomic_triage"]["estimated_sdrf_compensation_lakhs_inr"], "Lakhs"
        )
        print(
            "6. Urban LULC Attribution:",
            f"+{lulc_data['urban_core_lulc_audit']['lulc_runoff_amplification_pct']}% runoff |",
            f"Pluvial Share: {lulc_data['flow_attribution']['pluvial_contribution_pct']}%"
        )
        print("7. Custom Slider Alert (130k cusecs):", r_alerts.json()["alerts"][0]["level"])
        print("8. Marathi Emergency Dispatch:", r_alerts.json()["alerts"][0]["message_mr"])


if __name__ == "__main__":
    asyncio.run(run_api_checks())