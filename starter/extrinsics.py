"""CP4 · Chẩn đoán lệch khi đứng yên (slide 37–39, 52).

Khi robot đứng yên, độ trễ thời gian không gây lệch, nên mọi lệch giữa LiDAR và camera ở đoạn S0 đều do
sai số lắp đặt. Từ dữ liệu chỉ đo được ᶜT_L, nên lab quy ước coi ᴮT_C là đúng và sửa ᴮT_L (docs/FRAMES.md):
    ᴮT_L_mới = make_T(rot_z(theta) @ R_cũ, t_cũ + (0, d, 0))
"""
from __future__ import annotations

import numpy as np

from lib.poles import scan_centers

from . import camera, frames


def pole_residuals(log, calib: dict, segment: str = "S0") -> dict:
    """Độ lệch pixel giữa tâm cọc từ LiDAR (đã chiếu lên ảnh) và vị trí cọc camera phát hiện, trung bình theo từng cọc.

    Các bước:
      1. Lấy tâm cọc trong {L} (lib.poles.scan_centers) ở các vòng quét có scan_stamp thuộc đoạn;
         lấy trung bình theo từng cọc.
      2. Lấy (u, v) của camera có t_meas thuộc đoạn; lấy trung bình theo từng cọc.
      3. Đưa tâm LiDAR sang {C} bằng frames.lidar_to_camera_T(calib["T_B_L"], calib["T_B_C"]).
      4. Chiếu lên ảnh bằng camera.project.
    Chỉ giữ các cọc có ở cả hai nguồn.

    Trả dict các mảng (theo pole_id tăng dần): pole_id, Z (độ sâu trong {C}, m), du, dv (px, LiDAR − camera),
    c_L (n, 3) tâm trung bình trong {L}, uv_cam (n, 2).
    """
    centers = scan_centers(log.lidar, calib["pole_radius"])
    t0, t1 = log.segment(segment)
    stamps = log.lidar["scan_stamp"][centers["scan_id"]]
    lidar_mask = (stamps >= t0) & (stamps <= t1)
    cam = log.camera
    camera_mask = (cam["t_meas"] >= t0) & (cam["t_meas"] <= t1)
    pole_ids = np.intersect1d(centers["pole_id"][lidar_mask],
                              cam["pole_id"][camera_mask])
    c_L = np.empty((len(pole_ids), 3))
    uv_cam = np.empty((len(pole_ids), 2))
    for i, pole_id in enumerate(pole_ids):
        c_L[i] = centers["c_L"][lidar_mask & (centers["pole_id"] == pole_id)].mean(axis=0)
        mask = camera_mask & (cam["pole_id"] == pole_id)
        uv_cam[i] = [cam["u"][mask].mean(), cam["v"][mask].mean()]
    T_C_L = frames.lidar_to_camera_T(calib["T_B_L"], calib["T_B_C"])
    p_C = frames.transform(T_C_L, c_L)
    uv, _ = camera.project(calib["K"], p_C)
    residual = uv - uv_cam
    return {"pole_id": pole_ids, "Z": p_C[:, 2],
            "du": residual[:, 0], "dv": residual[:, 1],
            "c_L": c_L, "uv_cam": uv_cam}


def classify_offset(Z, du, f: float) -> dict:
    """Phép thử slide 38: fit du = a + b/Z (bình phương tối thiểu).

    Lệch xoay θ cho Δu ≈ f·tanθ không đổi theo khoảng cách (số hạng a); lệch tịnh tiến d cho Δu ≈ f·d/Z (số hạng b).
    Trả {"a_px", "b_px_m", "theta_deg" = degrees(atan(a/f)), "d_m" = b/f,
         "kind": "rotation" nếu |d| < 0,01 m, "translation" nếu |a| < 1 px, ngược lại "both"}.
    Cần ít nhất 2 khoảng cách khác nhau; ít hơn thì ném ValueError.
    """
    Z = np.asarray(Z, float).reshape(-1)
    du = np.asarray(du, float).reshape(-1)
    if Z.size != du.size or Z.size < 2 or np.unique(Z).size < 2:
        raise ValueError("Cần ít nhất hai khoảng cách khác nhau và du cùng kích thước")
    if not (np.all(np.isfinite(Z)) and np.all(Z > 0)
            and np.all(np.isfinite(du)) and np.isfinite(f) and f > 0):
        raise ValueError("Z và f phải dương, mọi đầu vào phải hữu hạn")
    A = np.column_stack([np.ones_like(Z), 1.0 / Z])
    (a, b), _, rank, _ = np.linalg.lstsq(A, du, rcond=None)
    if rank < 2:
        raise ValueError("Cần ít nhất hai khoảng cách phân biệt được")
    theta_deg = float(np.degrees(np.arctan(a / f)))
    d_m = float(b / f)
    kind = "rotation" if abs(d_m) < 0.01 else "translation" if abs(a) < 1.0 else "both"
    return {"a_px": float(a), "b_px_m": float(b),
            "theta_deg": theta_deg, "d_m": d_m, "kind": kind}


def refine_extrinsics(log, calib: dict, init: dict | None = None,
                      span_deg: float = 0.3, span_m: float = 0.03) -> tuple[dict, dict]:
    """Ước lượng (theta, d) bằng quét lưới, cực tiểu RMS pixel trên đoạn S0.

    init: kết quả classify_offset (dùng theta_deg, d_m làm tâm lưới); None thì tự gọi pole_residuals + classify_offset.
    Lưới thô: theta trong [theta_init − span_deg, theta_init + span_deg], d trong [d_init − span_m, d_init + span_m],
    mỗi chiều 31 điểm. Sau đó quét lưới mịn 31×31 quanh điểm tốt nhất, với bước bằng 1/10 bước của lưới thô.
    Trả (calib_mới, info) với calib_mới là bản sao calib có T_B_L đã sửa theo quy ước đầu tệp,
    info = {"theta_deg", "d_m", "rms_before_px", "rms_after_px"}.
    """
    residuals = pole_residuals(log, calib, "S0")
    if init is None:
        init = classify_offset(residuals["Z"], residuals["du"], calib["K"][0, 0])
    old = np.asarray(calib["T_B_L"], float)

    def corrected_transform(theta_deg, d):
        return frames.make_T(frames.rot_z(np.radians(theta_deg)) @ old[:3, :3],
                             old[:3, 3] + np.array([0.0, d, 0.0]))

    def cost(theta_deg, d):
        T_C_L = frames.lidar_to_camera_T(corrected_transform(theta_deg, d), calib["T_B_C"])
        p_C = frames.transform(T_C_L, residuals["c_L"])
        uv, valid = camera.project(calib["K"], p_C)
        if not valid.all() or not np.isfinite(uv).all() or not len(uv):
            return float("inf")
        return camera.reprojection_rmse(residuals["uv_cam"], uv)

    theta, d = float(init["theta_deg"]), float(init["d_m"])
    before = cost(0.0, 0.0)
    # Coarse spacing is 2*span/30. The fine grid spans 15 steps
    # on either side, with spacing one tenth of the coarse spacing.
    for theta_span, d_span in ((span_deg, span_m), (span_deg / 10, span_m / 10)):
        candidates = ((cost(t, shift), t, shift)
                      for t in np.linspace(theta - theta_span, theta + theta_span, 31)
                      for shift in np.linspace(d - d_span, d + d_span, 31))
        after, theta, d = min(candidates)
    new = dict(calib)
    new["T_B_L"] = corrected_transform(theta, d)
    return new, {"theta_deg": float(theta), "d_m": float(d),
                 "rms_before_px": before, "rms_after_px": after}
