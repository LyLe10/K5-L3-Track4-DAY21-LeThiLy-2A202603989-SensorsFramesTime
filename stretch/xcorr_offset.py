"""ST2: camera-free wall/odometry normalized cross-correlation (CPU/NumPy).

Run from the repository root::
    .venv/bin/python -B stretch/xcorr_offset.py --output /tmp/day21_st2

Only reads meta.json, odom.csv and lidar.npz. The optional CP5 comparison is
read AFTER independent_result.json has been written. --submission writes only ST2 artifacts
to results/. This submission workflow has NOT been confirmed by the instructor.
Time convention: physical_time = scan_stamp + effective_t_rel - tau.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]


def save_json(path, value):
    Path(path).write_text(json.dumps(value, ensure_ascii=False, indent=2,
                                    allow_nan=False) + "\n", encoding="utf-8")


def wall_series(lidar, width=0.020, timestamp="mean"):
    """PCA wall direction, independent of odometry/calibration.

    For a slice, select the longest contiguous temporal wall component, then a
    median-centered window. This avoids joining the two sides of scan wrap.
    The optional leverage timestamp is a FIRST-ORDER pure-rotation diagnostic:
    PCA orientation perturbation weights are u * (p dot direction), not uniform.
    It is not assumed exact under acceleration or full-scan distortion.
    """
    points = lidar["points"].astype(float)
    rows = []
    rejected = 0
    for sid, stamp in enumerate(lidar["scan_stamp"]):
        p = points[(lidar["scan_id"] == sid) & (lidar["label"] == 0)]
        p = p[np.argsort(p[:, 3])]
        if len(p) < 12:
            rejected += 1
            continue
        if width is not None:
            gaps = np.diff(p[:, 3])
            positive = gaps[gaps > 1e-8]
            gap_limit = 3 * np.median(positive) if len(positive) else 0.002
            bounds = np.r_[0, np.flatnonzero(gaps > gap_limit) + 1, len(p)]
            p = max((p[a:b] for a, b in zip(bounds[:-1], bounds[1:])), key=len)
            center = np.median(p[:, 3])
            p = p[np.abs(p[:, 3] - center) <= width / 2]
        if len(p) < 12:
            rejected += 1
            continue
        xy = p[:, :2]
        q = xy - xy.mean(axis=0)
        _, singular, directions = np.linalg.svd(q, full_matrices=False)
        if singular[0] <= 0 or singular[-1] / singular[0] > 0.1:
            rejected += 1
            continue
        direction = directions[0]
        rel = float(p[:, 3].mean())
        if timestamp == "leverage":
            u = q @ direction
            rel = float(np.sum(u * (xy @ direction) * p[:, 3]) / np.sum(u * u))
        rows.append([sid, stamp + rel, np.arctan2(direction[1], direction[0]),
                     singular[-1] / np.sqrt(len(p)), len(p), np.ptp(p[:, 3]),
                     float(stamp), rel])
    if len(rows) < 10:
        raise ValueError("Too few valid wall observations")
    a = np.asarray(rows)
    # A line is invariant under a pi rotation. Unwrap BEFORE differencing.
    angle = np.unwrap(2 * a[:, 2]) / 2
    dt = np.diff(a[:, 1])
    cadence = float(np.median(np.diff(lidar["scan_stamp"])))
    valid = ((np.diff(a[:, 0]) == 1) & (dt > 0) & (dt < 2 * cadence))
    left, right = a[:-1, 1][valid], a[1:, 1][valid]
    rate = (-np.diff(angle) / np.where(dt > 0, dt, 1))[valid]
    return {"left": left, "right": right, "rate": rate,
            "mid": (left + right) / 2, "observations": a,
            "rejected_scans": rejected, "cadence": cadence}


def odom_interval_rate(left, right, tau, odom_t, yaw):
    """Same finite interval as LiDAR; reject rather than extrapolate."""
    a, b = left - tau, right - tau
    if np.any(a < odom_t[0]) or np.any(b > odom_t[-1]):
        raise ValueError("Odometry extrapolation requested")
    return (np.interp(b, odom_t, yaw) - np.interp(a, odom_t, yaw)) / (right - left)


def ncc(x, y, min_std=0.02):
    if len(x) < 12:
        raise ValueError("At least 12 common intervals required")
    if np.std(x) < min_std or np.std(y) < min_std:
        raise ValueError("Insufficient yaw-rate variance")
    a, b = x - x.mean(), y - y.mean()
    return float(np.dot(a, b) / np.sqrt(np.dot(a, a) * np.dot(b, b)))


def correlate(left, right, rate, odom_t, yaw, bounds, step=0.001):
    """One fixed intersection mask for ALL coarse and fine candidate lags."""
    lo, hi = bounds
    if not lo < hi:
        raise ValueError("Empty lag search range")
    mask = ((left - hi >= odom_t[0]) & (right - lo <= odom_t[-1]) &
            np.isfinite(rate) & (right > left))
    left, right, rate = left[mask], right[mask], rate[mask]
    if len(rate) < 12 or np.std(rate) < 0.02:
        raise ValueError("Insufficient common data or LiDAR excitation")
    grid = np.linspace(lo, hi, int(np.ceil((hi - lo) / step)) + 1)

    def score(tau):
        other = odom_interval_rate(left, right, tau, odom_t, yaw)
        try:
            return ncc(rate, other)
        except ValueError:
            return None

    scores = [score(float(t)) for t in grid]
    finite = np.array([-2.0 if s is None else s for s in scores])
    if np.all(finite == -2):
        raise ValueError("No candidate with sufficient odometry variance")
    j = int(np.argmax(finite))
    fine = np.linspace(grid[max(0, j - 1)], grid[min(len(grid) - 1, j + 1)], 21)
    fine_scores = [score(float(t)) for t in fine]
    jf = int(np.argmax([-2 if s is None else s for s in fine_scores]))
    best, peak = float(fine[jf]), float(fine_scores[jf])
    maxima = [k for k in range(1, len(grid) - 1)
              if finite[k] > finite[k - 1] and finite[k] >= finite[k + 1]]
    separated = [k for k in maxima if abs(grid[k] - best) >= 0.02]
    rivals = sorted(separated, key=lambda k: finite[k], reverse=True)
    near = grid[finite >= peak - 0.001]
    other = odom_interval_rate(left, right, best, odom_t, yaw)
    warnings = []
    if j <= 1 or j >= len(grid) - 2:
        warnings.append("peak_at_search_boundary")
    if rivals and peak - finite[rivals[0]] < 0.001:
        warnings.append("competing_peak_within_0.001_ncc")
    if peak < 0.95:
        warnings.append("weak_correlation")
    return {"tau_ms": best * 1000, "peak_ncc": peak,
            "search_bounds_ms": [lo * 1000, hi * 1000],
            "coarse_step_ms_max": step * 1000,
            "fine_step_ms": float(fine[1] - fine[0]) * 1000,
            "common_intervals": len(rate), "fixed_support_all_lags": True,
            "raw_support_s": [float(left.min()), float(right.max())],
            "lidar_std_rad_s": float(np.std(rate)),
            "odom_std_rad_s_at_peak": float(np.std(other)),
            "rmse_rad_s_at_peak": float(np.sqrt(np.mean((rate - other) ** 2))),
            "near_peak_span_ms_drop_0_001": [float(near.min() * 1000), float(near.max() * 1000)] if len(near) else [],
            "near_peak_span_is_confidence_interval": False,
            "secondary_peaks": [{"tau_ms": float(grid[k] * 1000), "ncc": float(finite[k])}
                                for k in rivals[:3]],
            "warnings": warnings,
            "curve": {"tau_ms": (grid * 1000).tolist(), "ncc": scores}}, mask


def search_bounds(series, odom_t, yaw, segments):
    """Bracket the first 20%-80% rising edge independently in each stream.

    Two scan periods of padding cover sampling/threshold interpolation. This
    event-derived bracket is not a CP5 prior. Assumes one corresponding turn
    onset after S2 and before the S3 midpoint; fails explicitly if absent.
    """
    a, b = segments["S3"]
    region = (segments["S2"][1], (a + b) / 2)
    dt = series["cadence"]
    times = odom_t[(odom_t >= odom_t[0] + dt / 2) &
                   (odom_t <= odom_t[-1] - dt / 2)]
    rate = odom_interval_rate(times - dt / 2, times + dt / 2, 0, odom_t, yaw)

    def edge(t, w):
        plateau = w[(t >= a + 0.2 * (b - a)) & (t <= b - 0.2 * (b - a))]
        if len(plateau) < 3:
            raise ValueError("Too little S3 plateau")
        level = float(np.median(plateau))
        if abs(level) < 0.1:
            raise ValueError("No substantial S3 rotation")
        v = w / level
        indices = np.flatnonzero((t >= region[0]) & (t <= region[1]))
        crossings = []
        for threshold in (0.2, 0.8):
            found = [k for k in indices if k > 0 and v[k - 1] < threshold <= v[k]]
            if not found:
                raise ValueError("Cannot bracket turn onset")
            k = found[0]
            f = (threshold - v[k - 1]) / (v[k] - v[k - 1])
            crossings.append(float(t[k - 1] + f * (t[k] - t[k - 1])))
        if crossings[1] <= crossings[0]:
            raise ValueError("Inconsistent onset crossings")
        return crossings

    oe = edge(times, rate)
    le = edge(series["mid"], series["rate"])
    padding = 2 * max(dt, float(np.max(series["right"] - series["left"])))
    bounds = (le[0] - oe[1] - padding, le[1] - oe[0] + padding)
    return bounds, {"method": "independent_20_to_80_percent_turn_onset_brackets",
                    "odom_crossings_s": oe, "lidar_raw_crossings_s": le,
                    "padding_s": padding, "event_region_s": list(region)}


def self_tests():
    """Analytic nonperiodic yaw; test positive/negative lag and SI units."""
    t = np.linspace(0, 8, 8001)

    def yaw_at(x):
        return 0.7 * x + 0.24 * np.sin(1.7 * x) + 0.11 * np.sin(3.1 * x + 0.4)

    left = np.arange(1, 6.8, 0.1)
    right = left + 0.1
    rate = (yaw_at(right) - yaw_at(left)) / 0.1
    records = []
    for lag in (0.137, -0.083, 0.0):
        result, _ = correlate(left + lag, right + lag, rate, t, yaw_at(t), (-0.4, 0.4))
        error = abs(result["tau_ms"] - lag * 1000)
        assert error < 0.2, (lag, result["tau_ms"])
        records.append({"known_tau_ms": lag * 1000, "estimated_tau_ms": result["tau_ms"],
                        "absolute_error_ms": error, "passed": True})
    alpha = np.linspace(1.4, 2.1, 50)
    wrapped = (alpha + np.pi / 2) % np.pi - np.pi / 2
    assert np.allclose(np.diff(np.unwrap(2 * wrapped) / 2), np.diff(alpha))
    checks = {"line_modulo_pi": True}
    wrapped_yaw = (yaw_at(t) + np.pi) % (2 * np.pi) - np.pi
    assert np.allclose(np.unwrap(wrapped_yaw), yaw_at(t))
    checks["odom_yaw_unwrap"] = True
    # End-to-end extraction: stationary world wall observed by a rotating sensor.
    # All points share one instant here, isolating PCA/sign/clock correctness
    # from rolling-scan approximation (assessed separately on the real log).
    stamps = np.arange(1, 6.8, 0.1)
    wall = np.column_stack((np.linspace(-8, 8, 80), np.full(80, 5.0)))
    clouds = []
    for stamp in stamps:
        theta = yaw_at(stamp - 0.137 + 0.03)
        c, s = np.cos(theta), np.sin(theta)
        xy = wall @ np.array([[c, -s], [s, c]])
        clouds.append(np.column_stack((xy, np.zeros(80), np.full(80, 0.03))))
    simulated = wall_series({"points": np.concatenate(clouds),
                             "scan_stamp": stamps,
                             "scan_id": np.repeat(np.arange(len(stamps)), 80),
                             "label": np.zeros(len(stamps) * 80, dtype=int)})
    end_to_end, _ = correlate(simulated["left"], simulated["right"], simulated["rate"],
                              t, np.unwrap(wrapped_yaw), (-0.4, 0.4))
    assert abs(end_to_end["tau_ms"] - 137) < 0.2
    checks["wall_pca_to_delay_end_to_end"] = True
    try:
        correlate(left, right, np.zeros_like(left), t, yaw_at(t), (-0.4, 0.4))
    except ValueError:
        checks["constant_rate_rejected"] = True
    else:
        raise AssertionError("Constant rate accepted")
    try:
        odom_interval_rate(np.array([-1.]), np.array([0.1]), 0, t, yaw_at(t))
    except ValueError:
        checks["extrapolation_rejected"] = True
    else:
        raise AssertionError("Extrapolation accepted")
    # Boundary and ambiguity diagnostics use the same estimator as the log.
    boundary, _ = correlate(left + 0.137, right + 0.137, rate, t, yaw_at(t), (-0.4, 0.05))
    assert "peak_at_search_boundary" in boundary["warnings"]
    checks["boundary_peak_flagged"] = True
    periodic_yaw = np.sin(2 * np.pi * t)
    periodic_rate = (np.sin(2 * np.pi * right) - np.sin(2 * np.pi * left)) / 0.1
    ambiguous, _ = correlate(left, right, periodic_rate, t, periodic_yaw, (-1.2, 1.2))
    assert "competing_peak_within_0.001_ncc" in ambiguous["warnings"]
    checks["multiple_peaks_flagged"] = True
    try:
        correlate(left[:5], right[:5], rate[:5], t, yaw_at(t), (-0.4, 0.4))
    except ValueError:
        checks["too_few_samples_rejected"] = True
    else:
        raise AssertionError("Too few samples accepted")
    return {"known_delay_cases": records, "checks": checks, "passed": True}


def estimate(series, odom_t, yaw, bounds, s3, padding):
    selection = ((series["mid"] >= s3[0] - padding) &
                 (series["mid"] <= s3[1] + padding))
    chosen = {key: series[key][selection] for key in ("left", "right", "rate", "mid")}
    result, common = correlate(chosen["left"], chosen["right"], chosen["rate"],
                               odom_t, yaw, bounds)
    return result, {key: value[common] for key, value in chosen.items()}


def make_plots(output, primary, selected, odom_t, yaw):
    os.environ.setdefault("MPLCONFIGDIR", str(output / "matplotlib_cache"))
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    left, right, raw = selected["left"], selected["right"], selected["rate"]
    tau = primary["tau_ms"] / 1000
    fig, axes = plt.subplots(2, 1, figsize=(10, 7), constrained_layout=True)
    # Before alignment, clip explicitly rather than allowing np.interp extrapolation.
    valid = (left >= odom_t[0]) & (right <= odom_t[-1])
    axes[0].plot(selected["mid"][valid], np.degrees(raw[valid]), ".-", label="LiDAR (raw clock)")
    axes[0].plot(selected["mid"][valid], np.degrees(odom_interval_rate(left[valid], right[valid], 0, odom_t, yaw)), label="Odometry")
    axes[0].set_title("Before time alignment")
    axes[1].plot(selected["mid"] - tau, np.degrees(raw), ".-", label="LiDAR (raw time - tau)")
    axes[1].plot(selected["mid"] - tau, np.degrees(odom_interval_rate(left, right, tau, odom_t, yaw)), label="Odometry, matched intervals")
    axes[1].set_title(f"After alignment: tau = {primary['tau_ms']:.3f} ms")
    for ax in axes:
        ax.set(xlabel="Time (s)", ylabel="Yaw rate (deg/s)")
        ax.grid(alpha=0.3)
        ax.legend()
    fig.savefig(output / "yaw_rate_alignment.png", dpi=160)
    plt.close(fig)
    fig, ax = plt.subplots(figsize=(10, 4), constrained_layout=True)
    ax.plot(primary["curve"]["tau_ms"], primary["curve"]["ncc"])
    ax.axvline(primary["tau_ms"], color="tab:red", linestyle="--", label=f"ST2 {primary['tau_ms']:.3f} ms")
    ax.set(xlabel="Tau (ms), subtract from LiDAR clock", ylabel="Normalized cross-correlation",
           title=f"Fixed common support: {primary['common_intervals']} intervals")
    ax.grid(alpha=0.3)
    ax.legend()
    fig.savefig(output / "normalized_cross_correlation.png", dpi=160)
    plt.close(fig)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--log", type=Path, default=ROOT / "data/my_log")
    parser.add_argument("--output", type=Path, help="Experimental output under /tmp; incompatible with --submission")
    parser.add_argument("--submission", action="store_true",
                        help="Write only ST2 submission artifacts into results/; workflow unconfirmed by instructor")
    parser.add_argument("--compare-cp5", type=Path, help="Read this JSON only AFTER independent result is saved")
    args = parser.parse_args()
    if args.submission and args.output is not None:
        parser.error("--submission cannot be combined with --output")
    if args.submission:
        results = Path(__file__).resolve().parents[1] / "results"
        output = results / "stretch_ST2"
        report_path = results / "stretch_ST2.json"
        # Fixed allowlist: no caller-controlled names and no core artifact writes.
        allowed_names = ('independent_result.json', 'yaw_rate_alignment.png', 'normalized_cross_correlation.png')
        if results.is_symlink() or output.is_symlink():
            parser.error("Submission output directories must not be symlinks")
        for target in [report_path, *(output / name for name in allowed_names)]:
            if target.is_symlink() or (target.exists() and not target.is_file()):
                parser.error(f"Unsafe submission artifact target: {target}")
        os.environ["MPLCONFIGDIR"] = "/tmp/day21_st2_submission_matplotlib"
    else:
        output = (args.output or Path("/tmp/day21_st2")).resolve()
        if not output.is_relative_to(Path("/tmp")):
            parser.error("Experimental artifacts must be under /tmp; use --submission for results/")
        report_path = output / "stretch_ST2.json"
    output.mkdir(parents=True, exist_ok=True)
    tests = self_tests()
    meta = json.loads((args.log / "meta.json").read_text(encoding="utf-8"))
    odom = np.genfromtxt(args.log / "odom.csv", delimiter=",", names=True)
    ot, yaw = odom["t"], np.unwrap(odom["yaw"])
    if np.any(np.diff(ot) <= 0) or not np.all(np.isfinite(yaw)):
        raise ValueError("Odometry timestamps/yaw invalid")
    with np.load(args.log / "lidar.npz") as archive:
        lidar = {k: archive[k] for k in ("points", "label", "scan_id", "scan_stamp")}
    s3 = meta["segments"]["S3"]
    series = wall_series(lidar)
    bounds, bracket = search_bounds(series, ot, yaw, meta["segments"])
    primary, selected = estimate(series, ot, yaw, bounds, s3, 1.0)
    # Persist the independent primary estimate BEFORE any sensitivity/CP5 reading.
    independent = {"method": "20ms_wall_slice_PCA_mean_time_interval_NCC",
                   "parameters_fixed_without_cp5": True, "search_bracket": bracket,
                   "primary": primary}
    save_json(output / "independent_result.json", independent)
    sensitivity = []
    for name, width, mode, padding in [
        ("slice_12ms_mean", 0.012, "mean", 1.0),
        ("slice_30ms_mean", 0.030, "mean", 1.0),
        ("slice_20ms_leverage_time", 0.020, "leverage", 1.0),
        ("full_scan_mean_time", None, "mean", 1.0),
        ("full_scan_leverage_time", None, "leverage", 1.0),
        ("slice_20ms_padding_0.5s", 0.020, "mean", 0.5),
        ("slice_20ms_padding_1.5s", 0.020, "mean", 1.5),
    ]:
        candidate = wall_series(lidar, width, mode)
        result, _ = estimate(candidate, ot, yaw, bounds, s3, padding)
        a = candidate["observations"]
        rotating = a[(a[:, 1] >= s3[0]) & (a[:, 1] <= s3[1])]
        sensitivity.append({"variant": name, "slice_width_ms": width * 1000 if width else None,
                            "timestamp": mode, "window_padding_s": padding,
                            **{k: v for k, v in result.items() if k != "curve"},
                            "median_wall_fit_rms_m": float(np.median(a[:, 3])),
                            "s3_median_wall_fit_rms_m": float(np.median(rotating[:, 3])),
                            "median_wall_time_span_ms": float(np.median(a[:, 5]) * 1000)})
    # Diagnostics for motion regimes, without pretending constant-rate noise is excitation.
    regimes = {}
    for name, (start, end) in meta["segments"].items():
        centers = np.arange(start + 0.05, end - 0.05, 0.05)
        rates = odom_interval_rate(centers - 0.05, centers + 0.05, 0, ot, yaw)
        regimes[name] = {"odom_mean_deg_s": float(np.degrees(rates.mean())),
                         "odom_std_deg_s": float(np.degrees(rates.std()))}
    files = ("meta.json", "odom.csv", "lidar.npz")
    report = {"schema_version": 1, "artifact_status": ("submission_workflow_unconfirmed_by_instructor" if args.submission
                                                     else "experimental_tmp_not_official_submission"),
              "submission_workflow": "Direct Stretch script generation is a learner interpretation of docs/STRETCH.md; not an instructor-confirmed exception to RULES.md or docs/CONTRACTS.md.",
              "mshv": meta["mshv"], "log_path": str(args.log.resolve()),
              "input_sha256": {f: hashlib.sha256((args.log / f).read_bytes()).hexdigest() for f in files},
              "time_convention": "t_meas = scan_stamp + effective_t_rel - tau; positive tau = delayed LiDAR stamp",
              "camera_used_for_estimation": False, "odom_deskew_used": False,
              "cp5_used_for_selection": False,
              "independent_result_sha256": hashlib.sha256((output / "independent_result.json").read_bytes()).hexdigest(),
              "method": independent["method"],
              "parameters": {"slice_width_ms": 20, "timestamp": "mean_of_selected_point_t_rel",
                             "window_padding_s": 1.0, "min_intervals": 12, "min_std_rad_s": 0.02,
                             "min_points_per_fit": 12, "max_pca_minor_major_ratio": 0.1,
                             "angle_unwrap": "unwrap(2 * line_angle) / 2",
                             "odom_rate": "difference_of_unwrapped_interpolated_yaw_over_same_shifted_interval"},
              "search_bracket": bracket, "primary": primary,
              "wall_observations": {"accepted_scans": len(series["observations"]),
                                    "rejected_scans": series["rejected_scans"],
                                    "median_selected_points": float(np.median(series["observations"][:, 4])),
                                    "median_fit_rms_m": float(np.median(series["observations"][:, 3]))},
              "synthetic_tests": tests, "sensitivity": sensitivity,
              "motion_regimes": regimes,
              "observability": {"stationary": "No yaw-rate excitation; tau unobservable by this method.",
                                "straight": "Near-zero yaw rate; tau unobservable by yaw-rate correlation.",
                                "constant_turn": "Nonzero constant yaw rate still has no timing feature; noise is not excitation.",
                                "varying_turn": "Onset/acceleration/deceleration provide timing information. Here the onset dominates because common support trims the end."},
              "limitations": ["20ms slice treats points as simultaneous at their mean t_rel; residual scan distortion remains.",
                              "First-order leverage timestamps are diagnostics, not exact corrections.",
                              "Sub-grid step and near-peak width are not statistical accuracy/confidence bounds.",
                              "Event search assumes one corresponding turn onset near S3; inspect plot and peak diagnostics.",
                              "Shared fixed support may exclude the final deceleration; onset carries most information.",
                              "No official ST2 accuracy threshold or manual grade inferred."],
              "figures": [str((Path("stretch_ST2") / name) if args.submission else Path(name))
                          for name in ['yaw_rate_alignment.png', 'normalized_cross_correlation.png']],
              "cp5_comparison": None}
    if args.compare_cp5:
        # Independent estimate and all variant choices are already final above.
        cp5 = json.loads(args.compare_cp5.read_text(encoding="utf-8"))
        reference = float(cp5["tau_ms"])
        report["cp5_comparison"] = {"source": str(args.compare_cp5.resolve()),
                                    "reference_tau_ms": reference,
                                    "st2_minus_cp5_ms": primary["tau_ms"] - reference,
                                    "read_after_independent_result_saved": True,
                                    "interpretation": "Different objectives: ST2 wall angular changes versus CP5 camera reprojection. Residual slice distortion, representative-time approximation, noisy yaw and onset-dominated support can shift ST2."}
    make_plots(output, primary, selected, ot, yaw)
    save_json(report_path, report)
    print(json.dumps({"tau_ms": primary["tau_ms"], "peak_ncc": primary["peak_ncc"],
                      "common_intervals": primary["common_intervals"], "warnings": primary["warnings"],
                      "synthetic_tests_passed": tests["passed"], "output": str(output),
                      "cp5_comparison": report["cp5_comparison"]}, indent=2))


if __name__ == "__main__":
    main()
