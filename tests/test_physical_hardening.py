"""Physical & thermodynamic regression tests for aska-physical/funi-frame.

Covers:
  1. Exact parabolic arch-tie virtual-work crown deflection (replacing the legacy 0.18 beam factor):
     includes dead load, arch shortening, and tie elongation, proves virtual-work invariance, emits
     exact tie elongations (4.05 / 37.86 / 31.90 mm), and certifies net cambered total-load sag
     (34.96 mm, L/686.4) alongside honest live-load L/360 failure (128.18 mm, L/187.2) and
     un-prestressed failure (152.15 mm, L/157.7).
  2. Film-convection-limited mPCM wall ride-through ODE (q = h*(T - T_pc)) and isothermal finite-NTU
     PCM skid heat-transfer rate (Q = eps * flow_factor * mdot*c_p*dT): proves passive natural
     convection at h = 8 W/(m^2*K) hits 35 C in 2.08 min (1.14% sensible+latent utilization; needs
     h >= 20.55 W/(m^2*K)), that nominal 1.0x flow at NTU = 1.5 caps heat rejection at 7.769 MW < 10 MW,
     that 1.30x sized flow delivers 10.099 MW >= 10.0 MW for 15.00 min full-load ride-through, and that
     improving NTU or flow factor passes every gate monotonically (zero inverted controls).
  3. State-dependent sorption COP_ads(T_a) = eta_II * COP_rev(T_h, T_a, T_c): proves COP collapses
     from 0.620 at 30 C to 0.2174 at 40 C (alpha* = 0.8214, Q_drive = 6.900 MW) and 0.1279 at 45 C
     (fails self-cooling at alpha = 0.85; ceiling T_a <= 42.04 C at fixed eta_II = 0.3022).
  4. Carbon against steel wall connectors in the same wall (4.88x thick, 2.74x thin), and rejection of a
     comparison that mixes two insulation build-ups (the 17.5x published before v0.1.3).

Runs stdlib-only across ``-I -B``, ``-I -O -B``, and ``-I -B -W error`` (zero bare ``assert``s).
"""

from __future__ import annotations

import ast
import importlib
import math
import sys
import types
import unittest
from pathlib import Path
from unittest import mock

REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))


def _import_verify():
    if "verify" in sys.modules:
        return sys.modules["verify"]
    try:
        return importlib.import_module("verify")
    except ModuleNotFoundError as exc:
        if exc.name != "sympy":
            raise
        stub = types.ModuleType("sympy")
        with mock.patch.dict(sys.modules, {"sympy": stub}):
            return importlib.import_module("verify")


class TestFuniFramePhysicalHardening(unittest.TestCase):
    def test_roof_virtual_work_deflection_replaces_0p18_and_exposes_tie_stretch(self) -> None:
        verify = _import_verify()
        rf = verify.solve_funicular_roof()
        # Exact virtual-work invariance between cut-tie and tied virtual force systems
        self.assertLess(rf["virtual_work_invariance_err_mm"], 1e-6)
        # Active Fe-SMA net total-load crown sag (dead + plant + hung) is 34.96 mm, NOT 11.74 mm
        self.assertAlmostEqual(rf["delta_vault_mm"], 34.96, places=2)
        self.assertGreaterEqual(rf["span_over_delta_vault"], 360.0)
        # Emitted tie elongations match exact virtual-work solution (4.05, 37.86, 31.90 mm)
        self.assertAlmostEqual(rf["tie_elongation_service_mm"], 4.05, places=2)
        self.assertAlmostEqual(rf["tie_elongation_unprestressed_mm"], 37.86, places=2)
        self.assertAlmostEqual(rf["tie_elongation_incremental_live_mm"], 31.90, places=2)
        # Exact linear-superposition camber load cases (pure prestress -117.19, dead +23.97, net dead+prestress -93.21)
        self.assertAlmostEqual(rf["delta_vault_prestress_only_mm"], -117.19, places=2)
        self.assertAlmostEqual(rf["delta_vault_dead_load_only_mm"], 23.97, places=2)
        self.assertAlmostEqual(rf["delta_vault_dead_plus_prestress_mm"], -93.21, places=2)
        # Exact unrounded superposition directly from the virtual-work solver (< 1e-9 mm)
        L_mm, f_mm = 24000.0, 1350.0
        Ec = 4700.0 * math.sqrt(55.0)
        I_ar = 4 * (75.0 * 220.0**3 / 12.0) + 3000.0 * 70.0**3 / 12.0
        A_cr = 3000.0 * 70.0 + 4 * 75.0 * (220.0 - 70.0)
        EA_tie = 4 * (780.0 * 195800.0 + 1150.0 * 165000.0)
        EA_arch, EI_arch = Ec * A_cr, Ec * I_ar
        w_dead = rf["dead_mass_kg_m2"] * 9.80665e-3 * 3.0
        w_live = (7.5 + 4.0) * 3.0
        P_sma_N = 4 * 1150.0 * 435.0 * math.tanh((175.0 - 50.0) / 58.0)
        _, d_p0, _ = verify._solve_parabolic_tied_arch_virtual_work(L_mm, f_mm, 0.0, EI_arch, EA_arch, EA_tie, P_sma_N)
        _, d_dl, _ = verify._solve_parabolic_tied_arch_virtual_work(L_mm, f_mm, w_dead, EI_arch, EA_arch, EA_tie, 0.0)
        _, d_dp, _ = verify._solve_parabolic_tied_arch_virtual_work(L_mm, f_mm, w_dead, EI_arch, EA_arch, EA_tie, P_sma_N)
        _, d_lv, _ = verify._solve_parabolic_tied_arch_virtual_work(L_mm, f_mm, w_live, EI_arch, EA_arch, EA_tie, 0.0)
        _, d_un, _ = verify._solve_parabolic_tied_arch_virtual_work(L_mm, f_mm, w_dead + w_live, EI_arch, EA_arch, EA_tie, 0.0)
        _, d_sv, _ = verify._solve_parabolic_tied_arch_virtual_work(L_mm, f_mm, w_dead + w_live, EI_arch, EA_arch, EA_tie, P_sma_N)
        self.assertAlmostEqual(d_p0 + d_dl, d_dp, delta=1e-9)
        self.assertAlmostEqual(d_dp + d_lv, d_sv, delta=1e-9)
        self.assertAlmostEqual(d_dl + d_lv, d_un, delta=1e-9)
        # Rounded certificate fields match within 2dp rounding bound (<= 0.011 mm)
        self.assertAlmostEqual(
            rf["delta_vault_prestress_only_mm"] + rf["delta_vault_dead_load_only_mm"],
            rf["delta_vault_dead_plus_prestress_mm"],
            delta=0.011,
        )
        self.assertAlmostEqual(
            rf["delta_vault_dead_plus_prestress_mm"] + rf["delta_vault_incremental_live_mm"],
            rf["delta_vault_mm"],
            delta=0.011,
        )
        self.assertAlmostEqual(
            rf["delta_vault_dead_load_only_mm"] + rf["delta_vault_incremental_live_mm"],
            rf["delta_vault_unprestressed_mm"],
            delta=0.011,
        )
        # Honest tie-stretch crown deflections: un-prestressed (152.15 mm) and post-activation live (128.18 mm) fail L/360
        self.assertAlmostEqual(rf["delta_vault_unprestressed_mm"], 152.15, places=2)
        self.assertLess(rf["span_over_delta_unprestressed"], 360.0)
        self.assertAlmostEqual(rf["delta_vault_incremental_live_mm"], 128.18, places=2)
        self.assertLess(rf["span_over_delta_incremental_live"], 360.0)
        self.assertFalse(rf["passes_live_load_L360"])
        # Turning off SMA activation reproduces unprestressed deflection identically and zeroes prestress camber
        cold = verify.solve_funicular_roof(T_sma_C=25.0)
        self.assertAlmostEqual(cold["delta_vault_mm"], rf["delta_vault_unprestressed_mm"], places=2)
        self.assertAlmostEqual(cold["delta_vault_prestress_only_mm"], 0.0, places=2)
        self.assertAlmostEqual(cold["delta_vault_dead_plus_prestress_mm"], rf["delta_vault_dead_load_only_mm"], places=2)
        for bad in (0.0, -5.0, float("nan"), float("inf"), True):
            with self.assertRaises(ValueError):
                verify.solve_funicular_roof(q_plant=bad)
            with self.assertRaises(ValueError):
                verify.solve_funicular_roof(q_hung=bad)

    def test_pcm_wall_convection_limit_and_forced_airflow_threshold(self) -> None:
        verify = _import_verify()
        wl = verify.solve_vibro_thermal_wall()
        self.assertEqual(wl["h_conv_passive_W_m2K"], 8.0)
        self.assertAlmostEqual(wl["wall_heat_flux_W_m2"], 750000.0 / 5215.0, places=2)
        self.assertAlmostEqual(wl["h_conv_min_for_35C_hold_W_m2K"], 750000.0 / (5215.0 * 7.0), places=2)
        # At h = 8 W/(m^2*K), equilibrium is ~45.98 C >> 35 C and aisle hits 35 C in ~2.08 min (~1.14% latent used)
        self.assertGreater(wl["T_aisle_equilibrium_passive_C"], 45.0)
        self.assertLess(wl["passive_ride_through_convection_limited_min"], 3.0)
        self.assertGreater(wl["passive_ride_through_convection_limited_min"], wl["passive_ride_through_air_only_min"])
        self.assertLess(wl["mpcm_latent_utilization_before_35C_pct"], 2.0)
        self.assertAlmostEqual(wl["passive_ride_through_bucket_ideal_min"], 28.30, places=2)
        # Forced convection above h_min unlocks the full bucket ceiling
        forced = verify.solve_vibro_thermal_wall(h_conv_passive_W_m2K=25.0)
        self.assertLessEqual(forced["T_aisle_equilibrium_passive_C"], 35.0)
        self.assertEqual(forced["passive_ride_through_convection_limited_min"], forced["passive_ride_through_bucket_ideal_min"])
        self.assertEqual(forced["mpcm_latent_utilization_before_35C_pct"], 100.0)
        for bad in (0.0, -8.0, float("nan"), float("inf"), True):
            with self.assertRaises(ValueError):
                verify.solve_vibro_thermal_wall(h_conv_passive_W_m2K=bad)

    def test_connector_effect_is_measured_in_the_same_wall(self) -> None:
        verify = _import_verify()
        wl = verify.solve_vibro_thermal_wall()
        rows = wl["connector_effect_same_wall"]
        # Hand calculation, written out from the build-ups: (films and faces, insulation thickness and conductivity).
        for name, r_other, t_ins, k_ins, ratio in (
            ("thick_insulation", 0.17 + 0.048 / 1.45 + 0.052 / 0.16, 0.160, 0.022, 4.88),
            ("thin_insulation", 0.17 + 0.150 / 1.80, 0.038, 0.036, 2.74),
        ):
            row = rows[name]
            u_steel = 1.0 / (r_other + t_ins / (k_ins + 0.0035 * (50.0 - k_ins)))
            u_carbon = 1.0 / (r_other + t_ins / (k_ins + 0.0008 * (5.8 - k_ins)))
            self.assertAlmostEqual(row["U_steel_W_m2K"], u_steel, places=4)
            self.assertAlmostEqual(row["U_carbon_W_m2K"], u_carbon, places=4)
            self.assertEqual(row["U_ratio_steel_over_carbon"], ratio)
            self.assertLess(row["U_ratio_by_parallel_paths"], ratio)
        self.assertAlmostEqual(wl["U_wall_cfrp_W_m2K"], 0.1530, places=4)
        self.assertEqual(wl["whole_wall_U_ratio_different_insulation"], 15.08)
        # Carbon conducts along its fibers: more conductive fiber must raise U, and the gate limit must be real.
        at = lambda k: verify.solve_vibro_thermal_wall(k_carbon_connector_W_mK=k)["U_wall_cfrp_W_m2K"]
        self.assertAlmostEqual(at(0.80), 0.1316, places=4)
        self.assertAlmostEqual(at(wl["k_carbon_connector_max_for_U_0p20_W_mK"]), 0.20, places=3)
        self.assertGreater(at(0.60 * 38.9), 0.20)
        for bad in (0.0, -5.8, float("nan"), float("inf"), True):
            with self.assertRaises(ValueError):
                verify.solve_vibro_thermal_wall(k_carbon_connector_W_mK=bad)

    def test_connector_comparison_that_mixes_insulation_is_rejected(self) -> None:
        verify = _import_verify()
        wl = verify.solve_vibro_thermal_wall()
        rows = wl["connector_effect_same_wall"]
        thick, thin = rows["thick_insulation"], rows["thin_insulation"]
        for row in (thick, thin):
            self.assertTrue(verify.connector_comparison_is_same_wall(row, wl))
        mixes = [
            {**thick, "U_steel_W_m2K": thin["U_steel_W_m2K"]},
            {**thin, "U_carbon_W_m2K": thick["U_carbon_W_m2K"]},
            {**thick, "insulation_thickness_m": thin["insulation_thickness_m"]},
            {**thick, "insulation_k_W_mK": thin["insulation_k_W_mK"]},
            {**thick, "R_films_and_faces_m2K_W": thin["R_films_and_faces_m2K_W"]},
        ]
        for mix in mixes:
            honest_ratio = round(mix["U_steel_W_m2K"] / mix["U_carbon_W_m2K"], 2)
            self.assertFalse(verify.connector_comparison_is_same_wall({**mix, "U_ratio_steel_over_carbon": honest_ratio}, wl))
        # Right U-values, but the whole-wall ratio printed as the connector effect.
        for ratio in (17.53, wl["whole_wall_U_ratio_different_insulation"]):
            self.assertFalse(verify.connector_comparison_is_same_wall({**thick, "U_ratio_steel_over_carbon": ratio}, wl))
        # A solver that mixes them again stops the certificate.
        if hasattr(verify.sp, "symbols"):
            broken = {**wl, "connector_effect_same_wall": {**rows, "thick_insulation": {
                **mixes[0], "U_ratio_steel_over_carbon": 15.08}}}
            with mock.patch.object(verify, "solve_vibro_thermal_wall", return_value=broken):
                with self.assertRaisesRegex(RuntimeError, "must_fail_17"):
                    verify.build_certificate()
        # The documents quote the same-wall ratios from the certificate.
        for rel in ("README.md", "HANDOFF.md", "docs/ENGINEERING_STUDIES.md"):
            text = (REPO_ROOT / rel).read_text(encoding="utf-8")
            for row in (thick, thin):
                self.assertIn(f"`{row['U_ratio_steel_over_carbon']}x`", text, msg=rel)
            # A line that quotes the whole-wall ratio must say that the insulation differs.
            for line in text.splitlines():
                if "`17.5x`" in line or f"`{wl['whole_wall_U_ratio_different_insulation']}x`" in line:
                    self.assertIn("insulation", line, msg=rel)

    def test_sorption_cop_recooling_dependence_and_pcm_skid_ntu(self) -> None:
        verify = _import_verify()
        base = verify.solve_three_tier_tes_and_cooling()
        self.assertAlmostEqual(base["cop_ads_operating"], 0.62, places=4)
        self.assertAlmostEqual(base["cop_ads_second_law_eta_II"], 0.3022, places=4)
        self.assertAlmostEqual(base["cop_ads_at_40C_recooling"], 0.2174, places=4)
        self.assertAlmostEqual(base["alpha_liq_critical_at_40C"], 0.8214, places=4)
        self.assertAlmostEqual(base["Q_drive_at_40C_recooling_MW"], 6.900, places=3)
        self.assertFalse(base["adsorption_self_cools_at_45C_recooling"])
        self.assertAlmostEqual(base["T_recooling_max_for_self_cooling_at_eta_II_C"], 42.04, places=2)

        # Calling solver directly at T_a = 40 C and 45 C dynamically recomputes COP, Q_drive, and self-cooling
        at40 = verify.solve_three_tier_tes_and_cooling(T_recooling_design_C=40.0)
        self.assertAlmostEqual(at40["cop_ads_operating"], base["cop_ads_at_40C_recooling"], places=4)
        self.assertAlmostEqual(at40["Q_drive_for_adsorption_MW"], base["Q_drive_at_40C_recooling_MW"], places=3)
        self.assertTrue(at40["adsorption_self_cools_air_load"])

        at45 = verify.solve_three_tier_tes_and_cooling(T_recooling_design_C=45.0)
        self.assertAlmostEqual(at45["cop_ads_operating"], base["cop_ads_at_45C_recooling"], places=4)
        self.assertFalse(at45["adsorption_self_cools_air_load"])

        # Isothermal HX NTU rate-vs-inventory physics:
        # 1) Default sized design (NTU=1.5, 1.30x flow capacity) meets full 10.0 MW IT rate (10.099 MW)
        #    for a verified 15.00 min full-load ride-through.
        expected_eps = 1.0 - math.exp(-1.5)
        self.assertAlmostEqual(base["pcm_skid_effectiveness"], round(expected_eps, 4), places=4)
        self.assertEqual(base["pcm_skid_flow_capacity_factor"], 1.30)
        self.assertAlmostEqual(base["pcm_skid_nominal_1x_flow_rate_MW"], round(10.0 * expected_eps, 3), places=3)
        self.assertAlmostEqual(base["pcm_skid_peak_cooling_rate_MW"], round(10.0 * 1.30 * expected_eps, 3), places=3)
        self.assertEqual(base["pcm_skid_rate_shortfall_MW"], 0.0)
        self.assertAlmostEqual(base["pcm_skid_full_load_ride_through_min"], 15.0, places=2)
        self.assertAlmostEqual(base["pcm_skid_discharge_duration_at_hx_rate_min"], 15.0, places=2)
        self.assertAlmostEqual(base["pcm_skid_flow_capacity_multiplier_for_full_rate"], round(1.0 / expected_eps, 4), places=4)
        self.assertTrue(base["pcm_skid_meets_full_it_rate"])

        # 2) Counterfactual nominal 1.0x flow at NTU=1.5 is rate-limited to 7.769 MW < 10.0 MW
        #    (2.231 MW shortfall, 0.0 min full-load ride-through, 19.31 min partial-rate discharge)
        nom_1x = verify.solve_three_tier_tes_and_cooling(pcm_skid_ntu=1.5, pcm_skid_flow_capacity_factor=1.0)
        self.assertAlmostEqual(nom_1x["pcm_skid_peak_cooling_rate_MW"], round(10.0 * expected_eps, 3), places=3)
        self.assertAlmostEqual(nom_1x["pcm_skid_rate_shortfall_MW"], round(10.0 * (1.0 - expected_eps), 3), places=3)
        self.assertEqual(nom_1x["pcm_skid_full_load_ride_through_min"], 0.0)
        self.assertAlmostEqual(nom_1x["pcm_skid_discharge_duration_at_hx_rate_min"], round((2.5 / (10.0 * expected_eps)) * 60.0, 2), places=2)
        self.assertFalse(nom_1x["pcm_skid_meets_full_it_rate"])
        self.assertAlmostEqual(
            nom_1x["pcm_skid_peak_cooling_rate_MW"] * (nom_1x["pcm_skid_discharge_duration_at_hx_rate_min"] / 60.0),
            2.5,
            delta=0.01,
        )

        # 3) Monotonicity (zero inverted gates): improving NTU (2, 5, 10, 12, 20, 50) or flow factor
        #    keeps peak_rate >= 10.0 MW, full_load_ride_through_min == 15.0, and meets_full_it_rate == True
        for better_ntu in (2.0, 5.0, 10.0, 12.0, 20.0, 50.0):
            better = verify.solve_three_tier_tes_and_cooling(pcm_skid_ntu=better_ntu)
            self.assertTrue(better["pcm_skid_meets_full_it_rate"], msg=f"NTU={better_ntu} failed")
            self.assertGreaterEqual(better["pcm_skid_peak_cooling_rate_MW"], better["P_it_MW"])
            self.assertAlmostEqual(better["pcm_skid_full_load_ride_through_min"], 15.0, places=2)
        # Degrading NTU below ~1.47 at 1.30x flow fails full-rate cooling cleanly
        weak = verify.solve_three_tier_tes_and_cooling(pcm_skid_ntu=1.0, pcm_skid_flow_capacity_factor=1.30)
        self.assertFalse(weak["pcm_skid_meets_full_it_rate"])
        self.assertEqual(weak["pcm_skid_full_load_ride_through_min"], 0.0)

        # Full certificate gate monotonicity when sympy is available: better NTU passes build_certificate()
        # while undersized 1.0x flow fails build_certificate() closed
        if hasattr(verify.sp, "symbols"):
            orig_ts_fn = verify.solve_three_tier_tes_and_cooling

            def _better_design(T_recooling_design_C: float = 30.0, pcm_skid_ntu: float = 12.0, pcm_skid_flow_capacity_factor: float = 1.30):
                return orig_ts_fn(T_recooling_design_C, pcm_skid_ntu, pcm_skid_flow_capacity_factor)

            with mock.patch.object(verify, "solve_three_tier_tes_and_cooling", side_effect=_better_design):
                cert_better = verify.build_certificate()
                self.assertTrue(all(cert_better["must_fail_controls"].values()))

            def _undersized_design(T_recooling_design_C: float = 30.0, pcm_skid_ntu: float = 1.5, pcm_skid_flow_capacity_factor: float = 1.0):
                return orig_ts_fn(T_recooling_design_C, pcm_skid_ntu, pcm_skid_flow_capacity_factor)

            with mock.patch.object(verify, "solve_three_tier_tes_and_cooling", side_effect=_undersized_design):
                with self.assertRaises(RuntimeError):
                    verify.build_certificate()

        # Out-of-domain temperatures, NTU & flow capacity factor fail closed
        for bad_t in (18.0, 10.0, 58.0, 70.0, float("nan"), float("inf"), True):
            with self.assertRaises(ValueError):
                verify.solve_three_tier_tes_and_cooling(T_recooling_design_C=bad_t)
        for bad_ntu in (0.0, -1.5, float("nan"), float("inf"), True):
            with self.assertRaises(ValueError):
                verify.solve_three_tier_tes_and_cooling(pcm_skid_ntu=bad_ntu)
        for bad_ff in (0.0, -1.3, float("nan"), float("inf"), True):
            with self.assertRaises(ValueError):
                verify.solve_three_tier_tes_and_cooling(pcm_skid_flow_capacity_factor=bad_ff)

    def test_zero_bare_asserts(self) -> None:
        for rel in ("verify.py", "tests/test_physical_hardening.py"):
            tree = ast.parse((REPO_ROOT / rel).read_text(encoding="utf-8"))
            self.assertEqual([n.lineno for n in ast.walk(tree) if isinstance(n, ast.Assert)], [])


if __name__ == "__main__":
    unittest.main()
