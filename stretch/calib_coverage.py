"""ST3: paired planar calibration with NumPy; /tmp by default, results/ with --submission.
The submission workflow has NOT been confirmed by the instructor.

Reproduce: .venv/bin/python -B stretch/calib_coverage.py --output /tmp/day21_st3 --seed 21 --trials 30
Smoke: add --smoke (runs validation and one paired trial per mode).
No real log, fixture, camera stream or ST2 artifact is read by this script.
"""
from __future__ import annotations

import argparse
import hashlib
import inspect
import json
import os
from pathlib import Path
import platform
import time

# Small dense systems are faster and reproducible without BLAS oversubscription.
os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
os.environ.setdefault("OMP_NUM_THREADS", "1")
import numpy as np


CONFIG = {
    "image_size": [1280, 960], "camera_ground_truth": {"f": 800.0, "cx": 640.0, "cy": 480.0},
    "modes": {"radial": {"true_k1": -0.15, "estimate_k1": True},
              "pinhole": {"true_k1": 0.0, "estimate_k1": False}},
    "board": {"columns": 9, "rows": 6, "square_m": 0.03}, "views": 12,
    "noise_sigma_px_per_coordinate": 0.3,
    "depth_range_m": [1.1, 1.5], "tilt_xy_deg": [-25.0, 25.0], "roll_deg": [-15.0, 15.0],
    "A_center_jitter_fraction": 0.035,
    "B_centers_fraction": [[x, y] for y in (0.18, 0.50, 0.82) for x in (0.14, 0.38, 0.62, 0.86)],
    "optimizer": {"max_iterations": 400, "relative_cost_tolerance": 1e-10,
                  "step_tolerance": 1e-7, "finite_difference_step": 1e-6},
}


def json_write(path, value):
    Path(path).write_text(json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False) + "\n", encoding="utf-8")


def array_hash(a):
    return hashlib.sha256(np.ascontiguousarray(a).tobytes()).hexdigest()


def rotations(v):
    """Batched Rodrigues exponential, including the zero-angle limit."""
    v = np.atleast_2d(v)
    theta = np.linalg.norm(v, axis=1)
    skew = np.zeros((len(v), 3, 3))
    skew[:, 0, 1], skew[:, 0, 2] = -v[:, 2], v[:, 1]
    skew[:, 1, 0], skew[:, 1, 2] = v[:, 2], -v[:, 0]
    skew[:, 2, 0], skew[:, 2, 1] = -v[:, 1], v[:, 0]
    a = np.sinc(theta / np.pi)
    b = 0.5 * np.sinc(theta / (2 * np.pi)) ** 2
    return np.eye(3)[None] + a[:, None, None] * skew + b[:, None, None] * (skew @ skew)


def rotation_vector(r):
    theta = np.arccos(np.clip((np.trace(r) - 1) / 2, -1, 1))
    antisymmetric = np.array([r[2, 1] - r[1, 2], r[0, 2] - r[2, 0], r[1, 0] - r[0, 1]])
    return antisymmetric / 2 if theta < 1e-7 else theta / (2 * np.sin(theta)) * antisymmetric


def project(points, camera, poses):
    """camera = [f,cx,cy,k1], poses = M x [rotation vector, translation]."""
    pc = np.einsum("mij,nj->mni", rotations(poses[:, :3]), points) + poses[:, None, 3:]
    if not np.all(np.isfinite(pc)) or np.any(pc[:, :, 2] <= 1e-6):
        raise ValueError("Nonpositive or invalid depth")
    xy = pc[:, :, :2] / pc[:, :, 2, None]
    radius2 = np.sum(xy * xy, axis=2)
    scale = 1 + camera[3] * radius2
    if np.any(scale <= 0):
        raise ValueError("Invalid radial mapping")
    uv = camera[0] * xy * scale[:, :, None] + camera[1:3]
    if not np.all(np.isfinite(uv)):
        raise ValueError("Nonfinite projection")
    return uv


def normalize_points(p):
    center = p.mean(axis=0)
    rms = np.sqrt(np.mean(np.sum((p - center) ** 2, axis=1)))
    if rms < 1e-12 or np.linalg.matrix_rank(p - center) < 2:
        raise ValueError("Degenerate point layout")
    scale = np.sqrt(2) / rms
    transform = np.array([[scale, 0, -scale * center[0]], [0, scale, -scale * center[1]], [0, 0, 1.]])
    return (p - center) * scale, transform


def homography(world_xy, uv):
    if len(world_xy) < 4 or len(world_xy) != len(uv):
        raise ValueError("Too few or mismatched homography points")
    x, tx = normalize_points(world_xy)
    u, tu = normalize_points(uv)
    a = []
    for (xx, yy), (uu, vv) in zip(x, u):
        a.extend([[-xx, -yy, -1, 0, 0, 0, uu * xx, uu * yy, uu],
                  [0, 0, 0, -xx, -yy, -1, vv * xx, vv * yy, vv]])
    # full_matrices also preserves the null vector for the four-point 8x9 case.
    _, s, vt = np.linalg.svd(a, full_matrices=len(a) < 9)
    if len(s) < 8 or s[7] < s[0] * 1e-10:
        raise ValueError("Rank-deficient homography")
    h = np.linalg.solve(tu, vt[-1].reshape(3, 3)) @ tx
    if abs(h[2, 2]) < 1e-12:
        raise ValueError("Invalid homography scale")
    return h / h[2, 2]


def initial_calibration(points, observations, image_size):
    """Constrained Zhang IAC: B11=B22, B12=0, four homogeneous unknowns.

    Image-coordinate preconditioning avoids squaring large pixel coordinates.
    Distortion is ignored ONLY for initialization, then jointly optimized.
    """
    width, height = image_size
    hs = [homography(points[:, :2], uv) for uv in observations]
    normalizer = np.array([[1 / width, 0, -0.5], [0, 1 / width, -height / (2 * width)], [0, 0, 1]])
    constraints = []

    def v(a, b):
        return np.array([a[0] * b[0] + a[1] * b[1],
                         a[0] * b[2] + a[2] * b[0],
                         a[1] * b[2] + a[2] * b[1], a[2] * b[2]])

    for h in hs:
        h = normalizer @ h
        constraints.extend([v(h[:, 0], h[:, 1]), v(h[:, 0], h[:, 0]) - v(h[:, 1], h[:, 1])])
    _, singular, vt = np.linalg.svd(constraints, full_matrices=False)
    if singular[-2] < singular[0] * 1e-6:
        raise ValueError("Degenerate calibration: insufficient orientation diversity")
    b, d, e, g = vt[-1]
    fallback = None
    f2 = g / b - (d / b) ** 2 - (e / b) ** 2 if abs(b) > 1e-12 else -1
    if f2 <= 0 or not np.isfinite(f2):
        # Same image-size-only fallback in A and B; never use simulation truth.
        camera = np.array([0.8 * width, width / 2, height / 2, 0.])
        fallback = "IAC nonphysical; image-size-only initialization"
    else:
        camera = np.array([np.sqrt(f2) * width, -d / b * width + width / 2,
                           -e / b * width + height / 2, 0.])
    k = np.array([[camera[0], 0, camera[1]], [0, camera[0], camera[2]], [0, 0, 1.]])
    poses = []
    for h in hs:
        q = np.linalg.solve(k, h)
        scale = 2 / (np.linalg.norm(q[:, 0]) + np.linalg.norm(q[:, 1]))
        if q[2, 2] < 0:
            scale = -scale
        r1, r2 = scale * q[:, 0], scale * q[:, 1]
        raw = np.column_stack((r1, r2, np.cross(r1, r2)))
        u, _, vt = np.linalg.svd(raw)
        r = u @ np.diag([1., 1., np.linalg.det(u @ vt)]) @ vt
        poses.append(np.r_[rotation_vector(r), scale * q[:, 2]])
    return camera, np.array(poses), {"method": "normalized_DLT_constrained_Zhang",
                                    "iac_singular_values": singular.tolist(), "fallback": fallback}


def calibrate(points, observations, image_size, estimate_k1=True, max_iterations=400):
    """Estimator inputs contain NO ground truth, RNG seed or simulated poses.

    Shared intrinsics + per-view poses optimized with LM and a block Schur solve.
    Central finite differences perturb all independent pose blocks in parallel.
    """
    start = time.perf_counter()
    result = {"status": "failed", "converged": False, "camera": None, "poses": None,
              "rms_px": None, "iterations": 0, "accepted_steps": 0, "initialization": None}
    try:
        if len(observations) < 3 or observations.shape[1:] != (len(points), 2):
            raise ValueError("Need at least three compatible views")
        if not np.all(np.isfinite(observations)):
            raise ValueError("Nonfinite observations")
        camera, poses, init = initial_calibration(points, observations, image_size)
        result["initialization"] = init
        width, height = image_size
        shared = np.array([np.log(camera[0]), camera[1] / width, camera[2] / height, 0.])
        if not estimate_k1:
            shared = shared[:3]

        def unpack(x):
            if abs(x[0]) > 20:
                raise ValueError("Invalid focal scale")
            return np.array([np.exp(x[0]), x[1] * width, x[2] * height,
                             x[3] if estimate_k1 else 0.])

        def residual(x, p):
            return (project(points, unpack(x), p) - observations).reshape(len(p), -1)

        r = residual(shared, poses)
        cost = float(np.sum(r * r))
        damping = 1e-3
        final_step = None
        for iteration in range(max_iterations):
            result["iterations"] = iteration + 1
            eps = 1e-6
            js, jp = [], []
            for j in range(len(shared)):
                delta = np.zeros_like(shared)
                delta[j] = eps
                js.append((residual(shared + delta, poses) - residual(shared - delta, poses)) / (2 * eps))
            for j in range(6):
                delta = np.zeros_like(poses)
                delta[:, j] = eps
                jp.append((residual(shared, poses + delta) - residual(shared, poses - delta)) / (2 * eps))
            js, jp = np.stack(js, axis=2), np.stack(jp, axis=2)
            a = np.einsum("mni,mnj->ij", js, js)
            b = np.einsum("mni,mnj->mij", js, jp)
            c = np.einsum("mni,mnj->mij", jp, jp)
            gs = np.einsum("mni,mn->i", js, r)
            gp = np.einsum("mni,mn->mi", jp, r)
            if cost < 1e-16 or max(np.max(np.abs(gs)), np.max(np.abs(gp))) < 1e-7:
                result.update(status="converged_gradient", converged=True)
                break
            ad = a + damping * np.diag(np.maximum(np.diag(a), 1e-12))
            cd = c + damping * np.eye(6)[None] * np.maximum(np.diagonal(c, axis1=1, axis2=2), 1e-12)[:, None, :]
            cb = np.linalg.solve(cd, np.swapaxes(b, 1, 2))
            cg = np.linalg.solve(cd, gp[:, :, None])[:, :, 0]
            schur = ad - np.einsum("mij,mjk->ik", b, cb)
            rhs = -gs + np.einsum("mij,mj->i", b, cg)
            ds = np.linalg.solve(schur, rhs)
            dp = -cg - np.einsum("mij,j->mi", cb, ds)
            final_step = float(max(np.max(np.abs(ds)), np.max(np.abs(dp))))
            try:
                new_r = residual(shared + ds, poses + dp)
                new_cost = float(np.sum(new_r * new_r))
            except ValueError:
                new_cost = float("inf")
            if new_cost < cost:
                relative = (cost - new_cost) / max(cost, 1e-20)
                shared, poses, r, cost = shared + ds, poses + dp, new_r, new_cost
                result["accepted_steps"] += 1
                damping = max(damping / 3, 1e-12)
                if relative < 1e-10 and final_step < 1e-7:
                    result.update(status="converged_step_and_cost", converged=True)
                    break
            else:
                # Tiny rejected steps at a numerical minimum also need small gradient.
                scaled_gradient = max(np.max(np.abs(gs) / np.sqrt(np.maximum(np.diag(a), 1e-12))),
                                      np.max(np.abs(gp) / np.sqrt(np.maximum(np.diagonal(c, axis1=1, axis2=2), 1e-12))))
                if final_step < 1e-7 and scaled_gradient < 1e-6:
                    result.update(status="converged_stationary", converged=True)
                    break
                damping *= 10
                if damping > 1e14:
                    result["status"] = "stalled"
                    break
        else:
            result["status"] = "max_iterations"
        result.update(camera=unpack(shared).tolist(), poses=poses.tolist(),
                      rms_px=float(np.sqrt(cost / (len(points) * len(poses)))),
                      final_step_max=final_step)
    except (ValueError, np.linalg.LinAlgError, FloatingPointError) as error:
        result.update(status="failed", reason=str(error))
    result["elapsed_s"] = time.perf_counter() - start
    return result


def board_points():
    x, y = np.meshgrid(np.arange(9) - 4, np.arange(6) - 2.5)
    return np.column_stack((x.ravel(), y.ravel(), np.zeros(x.size))) * 0.03


def simulate(seed, k1):
    """Paired physical rotations/depths/noise; only tx/ty differ."""
    width, height = CONFIG["image_size"]
    truth = CONFIG["camera_ground_truth"]
    camera = np.array([truth["f"], truth["cx"], truth["cy"], k1])
    geometry_rng, noise_rng = [np.random.default_rng(s) for s in np.random.SeedSequence(seed).spawn(2)]
    rvecs = np.deg2rad(geometry_rng.uniform([-25, -25, -15], [25, 25, 15], (12, 3)))
    depth = geometry_rng.uniform(1.1, 1.5, 12)
    centers_a = np.array([0.5, 0.5]) + geometry_rng.uniform(-0.035, 0.035, (12, 2))
    centers_b = np.asarray(CONFIG["B_centers_fraction"])
    # These are nominal UNDISTORTED center targets; radial distortion shifts them.
    noise = noise_rng.normal(0, 0.3, (12, 54, 2))
    cases = {}
    for name, centers in (("A", centers_a), ("B", centers_b)):
        xy = (centers * [width, height] - camera[1:3]) / camera[0] * depth[:, None]
        poses = np.column_stack((rvecs, xy, depth))
        clean = project(board_points(), camera, poses)
        if np.any(clean < 0) or np.any(clean >= [width, height]):
            raise ValueError("Predeclared design puts corners outside the image")
        noisy = clean + noise
        if np.any(noisy < 0) or np.any(noisy >= [width, height]):
            raise ValueError("Noisy corners outside image; do not drop or replace this trial")
        cases[name] = {"clean": clean, "noisy": noisy, "poses": poses}
    assert np.array_equal(cases["A"]["poses"][:, :3], cases["B"]["poses"][:, :3])
    assert np.array_equal(cases["A"]["poses"][:, 5], cases["B"]["poses"][:, 5])
    return cases, noise


def coverage(uv, poses):
    width, height = CONFIG["image_size"]
    flat = uv.reshape(-1, 2)
    low, high = flat.min(axis=0), flat.max(axis=0)
    cells = np.floor(flat / [width, height] * [8, 6]).astype(int)
    occupied = len(np.unique(cells, axis=0))
    radius = np.linalg.norm((flat - [width / 2, height / 2]) / [width / 2, height / 2], axis=1)
    wh = np.ptp(uv, axis=1)
    return {"bbox_px": [low.tolist(), high.tolist()],
            "bbox_fraction": float(np.prod(high - low) / (width * height)),
            "occupied_grid_fraction_8x6": occupied / 48,
            "normalized_radius_quantiles_10_50_90": np.percentile(radius, [10, 50, 90]).tolist(),
            "board_width_px_median": float(np.median(wh[:, 0])),
            "board_height_px_median": float(np.median(wh[:, 1])),
            "board_width_px_range": [float(wh[:, 0].min()), float(wh[:, 0].max())],
            "board_height_px_range": [float(wh[:, 1].min()), float(wh[:, 1].max())],
            "tz_m_quantiles": np.percentile(poses[:, 5], [0, 50, 100]).tolist(),
            "rotation_vector_deg_mean": np.degrees(poses[:, :3].mean(axis=0)).tolist(),
            "rotation_vector_deg_std": np.degrees(poses[:, :3].std(axis=0)).tolist()}


def stats(values):
    if not values:
        return {"n": 0, "median": None, "q25": None, "q75": None, "iqr": None}
    q25, median, q75 = np.percentile(values, [25, 50, 75])
    return {"n": len(values), "median": float(median), "q25": float(q25),
            "q75": float(q75), "iqr": float(q75 - q25)}


def summarize(trials):
    summary = {}
    for mode in CONFIG["modes"]:
        subset = [t for t in trials if t["mode"] == mode]
        per_case = {}
        for case in ("A", "B"):
            results = [t["cases"][case] for t in subset]
            converged = [r for r in results if r["calibration"]["converged"]]
            metrics = ("rms_px", "f_estimated_px", "f_absolute_error_px", "f_relative_error_percent")
            per_case[case] = {"runs": len(results), "converged": len(converged),
                              "failures": len(results) - len(converged),
                              "convergence_rate": len(converged) / len(results),
                              "all_finite_runs": {m: stats([r[m] for r in results if r[m] is not None]) for m in metrics},
                              "converged_only": {m: stats([r[m] for r in converged if r[m] is not None]) for m in metrics},
                              "coverage": {m: stats([r["coverage"][m] for r in results]) for m in
                                           ("bbox_fraction", "occupied_grid_fraction_8x6", "board_width_px_median", "board_height_px_median")}}
        paired = {}
        for metric in ("rms_px", "f_absolute_error_px", "f_relative_error_percent"):
            differences = [t["cases"]["B"][metric] - t["cases"]["A"][metric] for t in subset
                           if t["cases"]["A"][metric] is not None and t["cases"]["B"][metric] is not None]
            paired[metric] = {**stats(differences), "B_lower_count": sum(x < 0 for x in differences)}
        summary[mode] = {"cases": per_case, "paired_B_minus_A_all_finite": paired}
    return summary


def validation():
    points = board_points()
    simple_pose = np.array([[0., 0., 0., 0., 0., 2.]])
    uv = project(np.array([[1., 0.5, 0.]]), np.array([800., 640., 480., 0.]), simple_pose)
    assert np.allclose(uv, [[[1040., 680.]]])
    rng = np.random.default_rng(5)
    xy = rng.uniform(-1, 1, (20, 2))
    h = np.array([[800, 15, 640], [10, 700, 480], [0.1, 0.05, 1.]])
    mapped = np.column_stack((xy, np.ones(20))) @ h.T
    estimated = homography(xy, mapped[:, :2] / mapped[:, 2, None])
    assert np.allclose(estimated, h, atol=1e-8)
    estimated4 = homography(xy[:4], mapped[:4, :2] / mapped[:4, 2, None])
    assert np.allclose(estimated4, h, atol=1e-8)
    cases, noise = simulate(1234, -0.15)
    repeated, repeated_noise = simulate(1234, -0.15)
    assert np.array_equal(noise, repeated_noise)
    for name in ("A", "B"):
        assert np.array_equal(cases[name]["noisy"], repeated[name]["noisy"])
    first_fit = calibrate(points, cases["A"]["noisy"], CONFIG["image_size"], True)
    repeated_fit = calibrate(points, repeated["A"]["noisy"], CONFIG["image_size"], True)
    assert first_fit["converged"] and repeated_fit["converged"]
    assert first_fit["camera"] == repeated_fit["camera"]
    assert first_fit["rms_px"] == repeated_fit["rms_px"]
    assert first_fit["poses"] == repeated_fit["poses"]
    original_truth = CONFIG["camera_ground_truth"]
    try:
        CONFIG["camera_ground_truth"] = {"f": 17., "cx": -900., "cy": 3000.}
        poison_fit = calibrate(points, cases["A"]["noisy"], CONFIG["image_size"], True)
    finally:
        CONFIG["camera_ground_truth"] = original_truth
    assert poison_fit["camera"] == first_fit["camera"]
    assert np.allclose(cases["A"]["noisy"] - cases["A"]["clean"],
                       cases["B"]["noisy"] - cases["B"]["clean"], atol=1e-12)
    assert coverage(cases["B"]["clean"], cases["B"]["poses"])["bbox_fraction"] > coverage(cases["A"]["clean"], cases["A"]["poses"])["bbox_fraction"]
    noiseless = {}
    for mode, config in CONFIG["modes"].items():
        sample, _ = simulate(1234, config["true_k1"])
        for name in ("A", "B"):
            result = calibrate(points, sample[name]["clean"], CONFIG["image_size"], config["estimate_k1"])
            assert result["converged"], (mode, name, result)
            expected = np.array([800., 640., 480., config["true_k1"]])
            error = float(np.max(np.abs(np.array(result["camera"]) - expected)))
            assert error < 0.02 and result["rms_px"] < 1e-5, (mode, name, result)
            noiseless[f"{mode}_{name}"] = {"rms_px": result["rms_px"], "max_intrinsic_absolute_error": error,
                                             "status": result["status"]}
    front = np.repeat(simple_pose, 12, axis=0)
    degenerate = calibrate(points, project(points, np.array([800., 640., 480., 0.]), front), CONFIG["image_size"], False)
    assert not degenerate["converged"] and "Degenerate" in degenerate.get("reason", "")
    limited = calibrate(points, cases["A"]["noisy"], CONFIG["image_size"], True, max_iterations=0)
    assert not limited["converged"] and limited["status"] == "max_iterations"
    parameters = list(inspect.signature(calibrate).parameters)
    assert parameters == ["points", "observations", "image_size", "estimate_k1", "max_iterations"]
    # No CONFIG access in the estimator or its initializer: truth is evaluated outside.
    assert "CONFIG" not in calibrate.__code__.co_names
    assert "CONFIG" not in initial_calibration.__code__.co_names
    return {"passed": True, "projection": True, "normalized_DLT": True, "four_point_DLT": True,
            "noiseless_calibration": noiseless, "degeneracy_rejected": True,
            "iteration_limit_reported": True, "estimator_signature_no_ground_truth": parameters,
            "estimator_and_initializer_no_global_CONFIG_access": True,
            "same_seed_simulation_exact": True, "same_seed_calibration_exact": True,
            "changing_global_truth_does_not_change_fit": True,
            "paired_rotation_depth_and_noise": True, "B_geometric_coverage_greater_in_validation": True}


def plot_results(output, example, trials):
    os.environ.setdefault("MPLCONFIGDIR", str(output / "matplotlib_cache"))
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    fig, axes = plt.subplots(1, 2, figsize=(12, 5), constrained_layout=True)
    for ax, name in zip(axes, ("A", "B")):
        for i, uv in enumerate(example[name]["clean"]):
            ax.scatter(uv[:, 0], uv[:, 1], s=5, label=f"view {i + 1}")
        ax.set(xlim=(0, 1280), ylim=(960, 0), aspect="equal", title=f"Case {name}: radial mode, first seed", xlabel="u (px)", ylabel="v (px)")
        ax.grid(alpha=0.2)
    fig.savefig(output / "coverage_AB.png", dpi=160)
    plt.close(fig)
    fig, axes = plt.subplots(1, 2, figsize=(12, 4), constrained_layout=True)
    for ax, mode in zip(axes, CONFIG["modes"]):
        for name, color in (("A", "tab:orange"), ("B", "tab:blue")):
            runs = [t["cases"][name] for t in trials if t["mode"] == mode]
            for converged, marker in ((True, "o"), (False, "x")):
                selected = [r for r in runs if r["calibration"]["converged"] == converged and r["rms_px"] is not None]
                if selected:
                    ax.scatter([r["rms_px"] for r in selected], [r["f_absolute_error_px"] for r in selected],
                               color=color, marker=marker, label=f"{name}, {'converged' if converged else 'not converged'}")
        ax.set(xlabel="Training RMS, 2D distance (px)", ylabel="Absolute focal error (px)", title=mode)
        ax.legend()
        ax.grid(alpha=0.2)
    fig.savefig(output / "rms_vs_f_error.png", dpi=160)
    plt.close(fig)
    fig, axes = plt.subplots(1, 2, figsize=(12, 4), constrained_layout=True)
    for ax, mode in zip(axes, CONFIG["modes"]):
        data = [[t["cases"][name]["f_absolute_error_px"] for t in trials if t["mode"] == mode
                 and t["cases"][name]["f_absolute_error_px"] is not None] for name in ("A", "B")]
        for x, values in enumerate(data, 1):
            ax.scatter(np.full(len(values), x), values, s=12, alpha=0.5)
        ax.boxplot(data, tick_labels=["A: center", "B: coverage"])
        ax.set(ylabel="Absolute focal error (px)", title=f"{mode}: all finite runs")
        ax.grid(alpha=0.2)
    fig.savefig(output / "f_error_distribution.png", dpi=160)
    plt.close(fig)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, help="Experimental output under /tmp; incompatible with --submission")
    parser.add_argument("--submission", action="store_true",
                        help="Write only ST3 submission artifacts into results/; workflow unconfirmed by instructor")
    parser.add_argument("--seed", type=int, default=21)
    parser.add_argument("--trials", type=int, default=30)
    parser.add_argument("--smoke", action="store_true")
    args = parser.parse_args()
    start = time.perf_counter()
    if args.submission and args.output is not None:
        parser.error("--submission cannot be combined with --output")
    if args.submission:
        results = Path(__file__).resolve().parents[1] / "results"
        output = results / "stretch_ST3"
        report_path = results / "stretch_ST3.json"
        # Fixed allowlist: no caller-controlled names and no core artifact writes.
        allowed_names = ('experiment_config.json', 'trials_checkpoint.json', 'coverage_AB.png', 'rms_vs_f_error.png', 'f_error_distribution.png')
        if results.is_symlink() or output.is_symlink():
            parser.error("Submission output directories must not be symlinks")
        for target in [report_path, *(output / name for name in allowed_names)]:
            if target.is_symlink() or (target.exists() and not target.is_file()):
                parser.error(f"Unsafe submission artifact target: {target}")
        os.environ["MPLCONFIGDIR"] = "/tmp/day21_st3_submission_matplotlib"
    else:
        output = (args.output or Path("/tmp/day21_st3")).resolve()
        if not output.is_relative_to(Path("/tmp")):
            parser.error("Experimental artifacts must be under /tmp; use --submission for results/")
        report_path = output / "stretch_ST3.json"
    if args.trials < 1:
        parser.error("Use a positive trial count")
    output.mkdir(parents=True, exist_ok=True)
    count = 1 if args.smoke else args.trials
    seeds = [int(s.generate_state(1)[0]) for s in np.random.SeedSequence(args.seed).spawn(count)]
    config = {**CONFIG, "root_seed": args.seed, "trial_seeds": seeds, "smoke": args.smoke}
    json_write(output / "experiment_config.json", config)
    print("Configuration saved BEFORE validation/experiments:", output / "experiment_config.json", flush=True)
    checks = validation()
    print("Validation PASS", flush=True)
    trials = []
    example = None
    for seed in seeds:
        for mode, settings in CONFIG["modes"].items():
            record = {"seed": seed, "mode": mode, "cases": {}, "generation_status": "valid"}
            cases, noise = simulate(seed, settings["true_k1"])
            if example is None:
                example = cases
            for name in ("A", "B"):
                sample = cases[name]
                fit = calibrate(board_points(), sample["noisy"], CONFIG["image_size"], settings["estimate_k1"], CONFIG["optimizer"]["max_iterations"])
                estimated = fit["camera"][0] if fit["camera"] is not None else None
                absolute = abs(estimated - 800) if estimated is not None else None
                record["cases"][name] = {"calibration": fit, "f_true_px": 800., "f_estimated_px": estimated,
                    "rms_px": fit["rms_px"], "f_signed_error_px": estimated - 800 if estimated is not None else None,
                    "f_absolute_error_px": absolute, "f_relative_error_percent": absolute / 8 if absolute is not None else None,
                    "coverage": coverage(sample["clean"], sample["poses"]),
                    "simulation_pose": sample["poses"].tolist(), "noise_sha256": array_hash(noise),
                    "clean_observations_sha256": array_hash(sample["clean"]),
                    "noisy_observations_sha256": array_hash(sample["noisy"])}
            record["paired_fairness"] = {"same_rotation": True, "same_tz": True, "same_noise": True,
                                           "same_corner_count": 648, "only_translation_xy_differs": True}
            trials.append(record)
            json_write(output / "trials_checkpoint.json", trials)
            print(f"seed={seed} mode={mode} " + " ".join(f"{c}: RMS={record['cases'][c]['rms_px']}, f={record['cases'][c]['f_estimated_px']}, {record['cases'][c]['calibration']['status']}" for c in ("A", "B")), flush=True)
    plot_results(output, example, trials)
    report = {"schema_version": 1, "artifact_status": ("submission_workflow_unconfirmed_by_instructor" if args.submission
                                                     else "experimental_tmp_not_official_submission"),
              "submission_workflow": "Direct Stretch script generation is a learner interpretation of docs/STRETCH.md; not an instructor-confirmed exception to RULES.md or docs/CONTRACTS.md.",
              "config": config, "config_sha256": hashlib.sha256((output / "experiment_config.json").read_bytes()).hexdigest(),
              "method": "normalized DLT, constrained Zhang, joint LM with block Schur solve; square pixels, zero skew",
              "rms_definition": "sqrt(mean(sum((observed_uv - predicted_uv)**2, axis=2))); 2D pixel distance",
              "trials": trials, "summary": summarize(trials), "validation": checks,
              "limitations": ["Synthetic matched radial model and iid pixel noise; no detection failures, blur, rolling shutter or outliers.",
                              "Translating a tilted board changes perspective footprint; rotations/tz are paired but pixel size is measured, not identical.",
                              "Coverage effects depend on distortion, nuisance parameters, pose diversity and noise; B is not guaranteed superior.",
                              "Training RMS can be low while focal and pose errors compensate; no held-out real images or statistical confidence claim.",
                              "All finite results include nonconverged runs; converged-only statistics are also provided.",
                              "A finite seed sample is not a population guarantee; seeds/config are fixed before evaluation.",
                              "Submission output follows an unconfirmed learner interpretation; instructor clarification is pending."],
              "reproducibility": {"python": platform.python_version(), "numpy": np.__version__,
                                  "blas_threads_environment": {k: os.environ.get(k) for k in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS")},
                                  "rng": "NumPy SeedSequence and default_rng/PCG64; independent geometry/noise streams",
                                  "source_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
                                  "command": f".venv/bin/python -B stretch/calib_coverage.py {'--submission' if args.submission else f'--output {output}'} --seed {args.seed} --trials {count}" + (" --smoke" if args.smoke else "")},
              "figures": [str((Path("stretch_ST3") / name) if args.submission else Path(name))
                          for name in ['coverage_AB.png', 'rms_vs_f_error.png', 'f_error_distribution.png']],
              "elapsed_s": time.perf_counter() - start}
    json_write(report_path, report)
    print("Complete:", report_path, "elapsed_s=", report["elapsed_s"], flush=True)


if __name__ == "__main__":
    main()
