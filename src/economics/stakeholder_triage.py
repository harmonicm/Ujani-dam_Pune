# Stakeholder Triage: Agriculture, Parametric Crop Insurance, and Fishermen / PMMSY GAIS
# Project: bhima-hydro-ews

from typing import Dict, Any


class StakeholderTriageEngine:
    """Computes scenario-level agricultural, insurance, and fisheries triage from hydraulic outputs."""

    # Maharashtra SDRF Crop Relief Norms (Revised Nov 2026)
    SDRF_PERENNIAL_INR_PER_HA = 30000.0
    SDRF_IRRIGATED_INR_PER_HA = 22000.0
    SDRF_DRYLAND_INR_PER_HA = 11000.0

    # Parametric Scenario Assumptions (Provisional until cadastral & insurer overlay)
    AVG_MARKET_CROP_VALUE_INR_PER_HA = 180000.0
    AVG_FARMERS_PER_HA = 1.45
    PUMPS_PER_100_HA = 22.0
    PUMP_REWINDING_COST_INR = 15000.0
    FISHER_GEAR_VALUE_INR = 15000.0

    def evaluate(
        self,
        effective_discharge_cusecs: float,
        reservoir_level_m: float,
        pandharpur_stage_m: float,
        submerged_ha: float,
        duration_hours: float,
        wave_eta_hours: float,
        velocity_ms: float
    ) -> Dict[str, Any]:
        # 1. AGRICULTURE & FARMERS
        hypoxia_triggered = duration_hours >= 72.0 and submerged_ha > 0.0
        affected_farmers = int(round(submerged_ha * self.AVG_FARMERS_PER_HA))
        exposed_pumps = int(round((submerged_ha / 100.0) * self.PUMPS_PER_100_HA))

        # Hoistable pumps saved with >= 4h advance lead time
        hoist_rate = 0.80 if wave_eta_hours >= 6.0 else (0.40 if wave_eta_hours >= 2.0 else 0.0)
        pumps_saveable = int(round(exposed_pumps * hoist_rate))
        pump_savings_lakhs = round((pumps_saveable * self.PUMP_REWINDING_COST_INR) / 100000.0, 2)

        sdrf_perennial_lakhs = round((submerged_ha * self.SDRF_PERENNIAL_INR_PER_HA) / 100000.0, 2) if hypoxia_triggered else 0.0
        sdrf_irrigated_lakhs = round((submerged_ha * self.SDRF_IRRIGATED_INR_PER_HA) / 100000.0, 2) if hypoxia_triggered else 0.0
        market_crop_risk_cr = round((submerged_ha * self.AVG_MARKET_CROP_VALUE_INR_PER_HA) / 10000000.0, 2) if hypoxia_triggered else 0.0

        affected_talukas = (
            ["Indapur", "Madha", "Malshiras", "Pandharpur", "Mangalwedha"]
            if submerged_ha > 0 else []
        )

        # 2. CROP & PROPERTY PARAMETRIC INSURANCE (PMFBY / INDEX TRIGGERS)
        if effective_discharge_cusecs >= 125000.0 and duration_hours >= 72.0:
            ins_trigger_tier = "TIER_3_FULL_PARAMETRIC_PAYOUT"
            payout_factor = 1.0
            ins_action = "Auto-trigger Tier-3 index settlement; bypass manual crop-cut survey delay."
        elif effective_discharge_cusecs >= 80000.0 and duration_hours >= 72.0:
            ins_trigger_tier = "TIER_2_PARTIAL_PARAMETRIC_PAYOUT"
            payout_factor = 0.65
            ins_action = "Pandharpur Alert Stage (>=443m) & 72h hypoxia met; initiate fast-track PMFBY claims."
        elif effective_discharge_cusecs >= 40000.0:
            ins_trigger_tier = "TIER_1_PRE_ALERT_SURVEY"
            payout_factor = 0.0
            ins_action = "Stage rising; pre-position loss adjusters via passable high-level corridors."
        else:
            ins_trigger_tier = "NO_TRIGGER_STANDBY"
            payout_factor = 0.0
            ins_action = "Discharge within channel banks; standard underwriting monitoring."

        # Indicative insured exposure (assuming 55% PMFBY/index penetration & Rs 65,000/ha sum insured)
        insured_ha = round(submerged_ha * 0.55, 1)
        parametric_payout_cr = round((insured_ha * 65000.0 * payout_factor) / 10000000.0, 2)

        # 3. FISHERMEN & FISHERMAN INSURANCE (PMMSY GAIS + GEAR PROTECTION)
        backwater_risk = reservoir_level_m >= 496.50
        downstream_velocity_risk = effective_discharge_cusecs >= 40000.0 or velocity_ms >= 1.50

        backwater_fishers_exposed = 600 if backwater_risk else 0
        downstream_fishers_exposed = (
            450 if effective_discharge_cusecs >= 80000.0
            else (220 if downstream_velocity_risk else 0)
        )
        total_fishers_exposed = backwater_fishers_exposed + downstream_fishers_exposed
        gear_at_risk_lakhs = round((total_fishers_exposed * self.FISHER_GEAR_VALUE_INR) / 100000.0, 2)
        gear_saveable_lakhs = round(gear_at_risk_lakhs * (0.85 if wave_eta_hours >= 6.0 else 0.0), 2)

        if effective_discharge_cusecs >= 80000.0:
            fisher_status = "CRITICAL_RIVER_BAN"
            fisher_advisory = "Prohibit river entry; high velocity & sewage flush. Activate PMMSY GAIS district helpline."
        elif downstream_velocity_risk or backwater_risk:
            fisher_status = "RETRIEVE_NETS_AND_BOATS"
            fisher_advisory = "Pull stationary gillnets & beach boats in Bhigwan/Pandharpur before crest arrival."
        else:
            fisher_status = "SAFE_FISHING_OPERATIONS"
            fisher_advisory = "Normal reservoir & river fishing conditions; verify PMMSY GAIS enrolment."

        return {
            "provenance": "SCENARIO_ESTIMATE (Nov 2026 Maharashtra SDRF & PMMSY GAIS Policy Norms)",
            "agriculture": {
                "submerged_ha": submerged_ha,
                "affected_farmers": affected_farmers,
                "duration_hours": duration_hours,
                "root_hypoxia_triggered": hypoxia_triggered,
                "sdrf_perennial_lakhs": sdrf_perennial_lakhs,
                "sdrf_irrigated_lakhs": sdrf_irrigated_lakhs,
                "market_crop_risk_cr": market_crop_risk_cr,
                "exposed_lift_pumps": exposed_pumps,
                "pumps_saveable_with_warning": pumps_saveable,
                "pump_savings_lakhs": pump_savings_lakhs,
                "affected_talukas": affected_talukas
            },
            "crop_insurance": {
                "trigger_tier": ins_trigger_tier,
                "stage_trigger_met": pandharpur_stage_m >= 443.00,
                "duration_trigger_met": duration_hours >= 72.0,
                "estimated_insured_ha": insured_ha,
                "indicative_parametric_payout_cr": parametric_payout_cr,
                "action_note": ins_action
            },
            "fishermen": {
                "status": fisher_status,
                "backwater_fishers_exposed": backwater_fishers_exposed,
                "downstream_fishers_exposed": downstream_fishers_exposed,
                "total_fishers_exposed": total_fishers_exposed,
                "gear_at_risk_lakhs": gear_at_risk_lakhs,
                "gear_saveable_lakhs": gear_saveable_lakhs,
                "advisory": fisher_advisory,
                "pmmsy_gais_cover": {
                    "scheme": "PMMSY Group Accident Insurance Scheme (NFDB / OICL)",
                    "death_or_ptd_inr": 500000,
                    "partial_disability_inr": 250000,
                    "hospitalization_inr": 25000,
                    "beneficiary_premium": "Zero (60:40 Centre-State)",
                    "claim_intimation_window_days": 120,
                    "gear_gap_note": "GAIS covers life/accident only; advance EWS warning is required to save nets & boats."
                }
            }
        }
# END OF FILE