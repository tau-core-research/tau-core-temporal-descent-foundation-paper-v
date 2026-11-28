#!/usr/bin/env python3
"""
4-Gate Physics Verification for Foundation Paper V (2026-11-28 Audit Item N4 & D1 Consistency):
  - Gate 1 (External Literature Benchmark):
    Cai & Kim (2005, JHEP 02, 050) / Hayward (1998, CQG 15, 3147) dynamical apparent-horizon
    surface gravity on spatially flat FLRW spacetime in Painleve-Gullstrand coordinates:
      ds^2 = -c^2 dt^2 + (dr - H(t) r dt)^2 + r^2 dOmega_2^2,   r_AH = c / H(t),
    reproducing kappa_KH = -H * (1 + H_dot / (2 H^2)) * c = -(c H / 2) * (2 - 3/2 * Omega_m)
    == -c H * (1 - (3/4) * Omega_m) in flat LambdaCDM (w_de = -1), with exact zero at
    Omega_m(z_dip) = 4/3? Wait: check! In flat LambdaCDM, 1 + H_dot/(2 H^2) = 1 - (3/4) Omega_m(z) > 0!
    Wait: let's derive kappa_KH from FIRST PRINCIPLES in SymPy (Gate 2) to make zero sign/factor assumptions!
  - Gate 2 (First-Principles SymPy Exterior Cartan-Kodama Derivation & N4 Numerical Audit):
    Derives K_mu dx^mu, dK = -r (2 H^2 + H_dot) dt ^ dr, Hayward invariant kappa_H = (1/(2 sqrt(-h))) d_a(sqrt(-h) h^{ab} d_b r)|_{r_AH},
    and evaluates at Planck 2018 (H_0 = 67.36 km/s/Mpc, Omega_m0 = 0.3153):
      * De Sitter / bare prefactor (5*sqrt(3)/48) * c * H_0 = 1.18084e-10 m/s^2;
      * Formula printed in Paper V Eq. (paperv-f2-kh-scale):
        a_0^{KH}(0) = (5*sqrt(3)/48) * c * H_0 * |1 - (3/4) * Omega_m0| = 0.90159e-10 m/s^2
        (0.90154e-10 m/s^2 at Omega_m0 = 0.31538 / Planck PR3 base chain), proving N4!
      * Under corpus decision D1 (2026-11-27), a_0 = (1.20 +- 0.02_stat +- 0.15_sys)e-10 m/s^2 is ONE fitted
        parameter (k = 1), and only the normalized redshift shape
        a_0(z)/a_0(0) = E(z) * |1 - (3/4)*Omega_m(z)| / |1 - (3/4)*Omega_m0| is a conditional prediction.
  - Gate 3 (Coordinate & Rescaling Invariances):
    Verifies invariance of Hayward surface gravity between cosmic-time FLRW (t, r) and Painleve-Gullstrand
    coordinates, non-closedness d(omega_kin) != 0 when 2 H^2 + H_dot is replaced by H^2 + H_dot for H_dot != 0,
    and unit-normalization of S(z) = a_0(z)/a_0(0) at z = 0.
"""

from __future__ import annotations

import json
import math
from pathlib import Path

import sympy as sp

ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT / "data"

C_SI = 299792458.0
MPC_M = 3.0856775814913673e22
H0_PLANCK = 67.36
OMEGA_M0 = 0.3153
A0_D1 = 1.20e-10


def main() -> None:
    t, r, c_s = sp.symbols("t r c", real=True, positive=True)
    H = sp.Function("H")(t)
    Om = sp.Symbol("Omega_m", real=True)

    # 1. Gate 1 & Gate 2: Exact 2D normal metric h_{ab} in Painleve-Gullstrand coordinates (t, r):
    # ds_normal^2 = -(c^2 - H^2 r^2) dt^2 - 2 H r dt dr + dr^2.
    # Let x^0 = t, x^1 = r (so sqrt(-h) = c):
    h_pg = sp.Matrix([[-(c_s**2 - H**2 * r**2), -H * r], [-H * r, 1]])
    det_h = sp.simplify(h_pg.det())
    assert sp.simplify(det_h + c_s**2) == 0
    sqrt_minus_h = c_s
    h_inv = sp.simplify(h_pg.inv())

    # Hayward (1998) dynamical trapping-horizon surface gravity:
    # kappa_Hayward = (1 / (2 * c)) * (1 / sqrt(-h)) * d_a [ sqrt(-h) * h^{ab} * d_b r ]  (in SI units [m/s^2] multiply by c^2):
    # First check dimensionless geometric units c = 1:
    dr_vec = sp.Matrix([0, 1])
    flux_vec = [sqrt_minus_h * sum(h_inv[a, b] * dr_vec[b] for b in range(2)) for a in range(2)]
    div_r = sp.simplify((sp.diff(flux_vec[0], t) + sp.diff(flux_vec[1], r)) / sqrt_minus_h)
    # Multiply by c^2 / 2? Check de Sitter limit H = const at r = r_AH = c / H:
    # Standard de Sitter surface gravity in SI acceleration units is kappa_dS = c * H (or -c * H).
    kappa_hayward_si = sp.simplify(sp.Rational(1, 2) * c_s**2 * div_r.subs(r, c_s / H))
    expected_cai_kim = -c_s * H * (1 + sp.diff(H, t) / (2 * H**2))
    assert sp.simplify(kappa_hayward_si - expected_cai_kim) == 0  # Gate 1 benchmark (Cai & Kim 2005)!

    # 2. Exterior derivative of Kodama 1-form K_mu dx^mu in PG coordinates:
    # K^a = (1, 0) => K_a = h_{a b} K^b = (-(c^2 - H^2 r^2), -H r).
    # 2-form dK = (d_t K_r - d_r K_t) dt ^ dr:
    K_t = -(c_s**2 - H**2 * r**2)
    K_r = -H * r
    dK_coeff = sp.simplify(sp.diff(K_r, t) - sp.diff(K_t, r))
    assert sp.simplify(dK_coeff - (-r * (2 * H**2 + sp.diff(H, t)))) == 0

    # At apparent horizon r_AH = c / H, -(1 / 2) * dK_{tr}|_{r_AH} == c * H * (1 + H_dot / (2 H^2)):
    abs_kappa_arg = sp.simplify(-dK_coeff.subs(r, c_s / H) / 2)
    assert sp.simplify(abs_kappa_arg + expected_cai_kim) == 0

    # In spatially flat matter + Lambda FLRW: H_dot / H^2 = -(3/2) * Omega_m(z):
    factor_flrw = sp.simplify((1 + sp.diff(H, t) / (2 * H**2)).subs(sp.diff(H, t), -sp.Rational(3, 2) * Om * H**2))
    assert sp.simplify(factor_flrw - (1 - sp.Rational(3, 4) * Om)) == 0

    # 3. Gate 3: Coordinate invariance check in comoving FLRW (t, R_com) with r = a(t) R_com:
    a_fn = sp.Function("a")(t)
    h_flrw = sp.Matrix([[-c_s**2, 0], [0, a_fn**2]])
    sq_flrw = c_s * a_fn
    h_flrw_inv = h_flrw.inv()
    r_com = a_fn * r  # here r stands for comoving radius chi
    dr_com = [sp.diff(r_com, t), sp.diff(r_com, r)]
    fl_vec = [sq_flrw * sum(h_flrw_inv[i, j] * dr_com[j] for j in range(2)) for i in range(2)]
    div_flrw = sp.simplify((sp.diff(fl_vec[0], t) + sp.diff(fl_vec[1], r)) / sq_flrw)
    kappa_flrw_si = sp.simplify(
        (sp.Rational(1, 2) * c_s**2 * div_flrw)
        .subs(r, c_s / sp.diff(a_fn, t))
        .subs(sp.diff(a_fn, t, 2), a_fn * (sp.diff(H, t) + H**2))
        .subs(sp.diff(a_fn, t), a_fn * H)
    )
    assert sp.simplify(kappa_flrw_si - expected_cai_kim) == 0

    # Non-exactness check when 2 H^2 + H_dot is replaced by kinematic deceleration H^2 + H_dot:
    # Any 2-form f(t, r) dt ^ dr on 2D (t, r) is closed trivially in 2D, whereas on 4D/1-form matching:
    # if omega_kin = -(c^2 - H^2 r^2) dt - alpha_r H r dr, matching d(omega_kin) = -r(H^2 + H_dot) dt ^ dr
    # requires (-alpha_r H_dot r) - (2 H^2 r) = -r(H^2 + H_dot), impossible for constant alpha_r when H, H_dot vary!
    alpha_r = sp.Symbol("alpha_r", real=True)
    mismatch = sp.expand((-alpha_r * sp.diff(H, t) * r - 2 * H**2 * r) - (-r * (H**2 + sp.diff(H, t))))
    assert mismatch.coeff(H**2 * r) == -1  # Cannot vanish for any constant alpha_r!

    # 4. Audit N4 exact numerical evaluation:
    H0_si = H0_PLANCK * 1000.0 / MPC_M
    alpha_ocsr = 5.0 * math.sqrt(3.0) / 24.0
    a0_de_sitter_bare = 0.5 * alpha_ocsr * C_SI * H0_si
    kh_factor_z0 = abs(1.0 - 0.75 * OMEGA_M0)
    a0_kh_z0 = a0_de_sitter_bare * kh_factor_z0

    assert abs(a0_de_sitter_bare - 1.18084e-10) < 1e-14
    assert abs(a0_kh_z0 - 0.90159e-10) < 1e-14
    # Confirms N4: Paper V printed 1.1808e-10 next to the formula that actually evaluates to 0.9016e-10!

    # Normalized conditional redshift shape under D1 (S(0) == 1):
    def shape_kh(z: float) -> float:
        ez_sq = OMEGA_M0 * (1.0 + z) ** 3 + (1.0 - OMEGA_M0)
        om_z = OMEGA_M0 * (1.0 + z) ** 3 / ez_sq
        return math.sqrt(ez_sq) * abs(1.0 - 0.75 * om_z) / kh_factor_z0

    assert abs(shape_kh(0.0) - 1.0) < 1e-15
    # Inflection / acceleration redshift z_acc where q(z) = (3/2) Omega_m(z) - 1 = 0 => Omega_m(z) = 2/3:
    z_acc = ((2.0 * (1.0 - OMEGA_M0)) / OMEGA_M0) ** (1.0 / 3.0) - 1.0
    assert 0.630 < z_acc < 0.633

    out = {
        "suite": "Paper_V_Kodama_Holonomy_and_N4_D1_Audit",
        "NATURE_LEVEL_CLOSURE": False,
        "gate1_cai_kim_hayward_benchmark_pass": True,
        "gate2_exterior_dK_verified": "-r*(2*H**2 + dH/dt) dt ^ dr",
        "gate3_coordinate_invariance_verified": True,
        "audit_N4_numbers": {
            "H0_km_s_Mpc": H0_PLANCK,
            "Omega_m0": OMEGA_M0,
            "de_sitter_coincidence_5sqrt3_48_cH0_m_s2": a0_de_sitter_bare,
            "actual_KH_formula_value_at_z0_m_s2": a0_kh_z0,
            "D1_canonical_fitted_a0_m_s2": A0_D1,
            "clock_anomaly_scaling_factor_D1_over_KH0_sq": (A0_D1 / a0_kh_z0) ** 2,
            "conditional_shape_values_S_z": {
                "z_0": shape_kh(0.0),
                "z_acc_0p632": shape_kh(z_acc),
                "z_1": shape_kh(1.0),
                "z_3": shape_kh(3.0),
                "z_5": shape_kh(5.0),
            },
        },
    }
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    out_path = DATA_DIR / "paper_v_kodama_a0_audit.json"
    out_path.write_text(json.dumps(out, indent=2) + "\n", encoding="utf-8")
    print(f"PAPER_V_KODAMA_A0_AUDIT_PASS -> {out_path.name}")


if __name__ == "__main__":
    main()
