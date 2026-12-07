# Tự đánh giá (Reflection)

## Dùng AI

| Công cụ | Dùng cho việc gì | Chỗ AI gợi ý sai và cách bạn phát hiện |
|---|---|---|
| ChatGPT | Hỗ trợ giải thích thuật toán CP1 và quan hệ giữa bias gia tốc, sai số vận tốc bt và sai số vị trí ½bt²; hỗ trợ tổng hợp số liệu CP1 và soạn mục 2 từ JSON. | Chưa ghi nhận gợi ý sai trong phần công việc CP1 đã thực hiện; không có lỗi AI cụ thể để mô tả. |
| Codex CLI | Đọc docstring và hợp đồng repository; triển khai bốn TODO CP1 trong `starter/sensors.py`; chạy sáu unit test, `check CP1`, `run.py all`; đọc JSON, mở hình drift và cập nhật báo cáo CP1 cùng nhật ký này. | Chưa ghi nhận gợi ý sai trong phần triển khai CP1. `run.py all` trả mã 1 vì CP2–CP5 chưa làm; cảnh báo cache Matplotlib không ngăn sinh hình CP1. |
| Codex CLI | Đọc yêu cầu CP2 trong `CHECKPOINTS.md`, `GUIDE.md`, `docs/CONTRACTS.md` và `starter/camera.py`; triển khai năm TODO `project`, `backproject`, `ray`, `depth_from_ground`, `reprojection_rmse`; chạy test trước khi sửa B1, lưu bằng chứng, phân tích và sửa `normalize`; chạy lại tám test CP2, `check CP2`, regression `check CP1` và `run.py all`; kiểm tra JSON CP2, frozen files và cập nhật dòng B1 cùng nhật ký AI. | Chưa ghi nhận gợi ý sai trong phần công việc CP2 đã thực hiện. B1 là lỗi cài sẵn của repository: cx và cy bị hoán đổi, được phát hiện bằng `test_normalize_b1`; trước sửa có 5 test đạt, 3 test lỗi (`test_normalize_b1`, `test_backproject_roundtrip`, `test_ray_slide21`). Sau sửa cả 8 test CP2 đạt. |
| Codex CLI | Đọc yêu cầu CP3 trong `CHECKPOINTS.md`, `GUIDE.md`, `docs/CONTRACTS.md`, `docs/FRAMES.md` và `starter/frames.py`; triển khai bốn TODO `make_T`, `rot_z`, `inv_T`, `lidar_to_camera_T`; chạy tám test trước khi sửa B2–B3, phân tích bằng chứng rồi sửa `chain` và `R_B_from_C`; chạy `check CP3`, regression CP1–CP2 và `run.py all`; kiểm tra sản phẩm CP3, frozen files, hash dữ liệu cá nhân; cập nhật hai dòng B2–B3 và nhật ký AI. | Chưa ghi nhận gợi ý sai trong phần công việc CP3 đã thực hiện. B2 và B3 là lỗi cài sẵn của repository: thứ tự nhân ma trận bị đảo và dấu y_B bị sai. Trước sửa: 4 passed, 4 failed; sau sửa: 8/8 test CP3 PASS; regression CP1–CP2: 14/14 PASS. |

Bằng chứng kiểm tra đã có trong phiên làm việc do Codex thực thi: `python -m pytest tests/test_cp1_sensors.py -v` đạt 6/6 test; `python run.py check CP1` báo `CP1: ĐẠT`; `python run.py all` báo CP1 đạt và sinh `results/cp1_sensors.json`, `results/fig_cp1_drift.png`. Codex đã đọc JSON và mở hình để kiểm tra sản phẩm. Nhật ký này không khẳng định học viên đã tự chạy lại lệnh hoặc tự kiểm chứng độc lập; chưa có ghi nhận việc đó trong phiên làm việc.

Bằng chứng CP2 do Codex thực thi: log trước sửa B1 lưu tại `/tmp/day21_cp2_before_b1_fix.log` ghi thông báo “normalize sai với ảnh 1280×720: kiểm lại cx, cy lấy từ đâu trong K (lỗi cài sẵn B1)”, Actual `[0.45, -0.3]`, Expected `[0.1, 0.05]`. Sau sửa, `python -m pytest -v -p no:cacheprovider tests/test_cp2_camera.py` đạt 8/8 test; `python run.py check CP2` báo `CP2: ĐẠT`; regression `python run.py check CP1` đạt 6/6 test. `python run.py all` báo CP1 và CP2 đạt, sinh `results/cp2_camera.json`, trả mã 1 vì CP3–CP5 chưa làm. Codex đã đọc JSON CP2, kiểm tra 43/43 frozen files nguyên vẹn và đối chiếu hash dữ liệu cá nhân không đổi; không đọc nội dung fixture để tìm đáp án. Nhật ký CP2 này cũng không khẳng định học viên đã tự chạy lại lệnh hoặc kiểm chứng độc lập.

Bằng chứng CP3 do Codex thực thi trong phiên làm việc: `python -m pytest -q -p no:cacheprovider -rfE tests/test_cp3_frames.py` trước sửa B2–B3 ghi nhận bốn test thất bại: `test_chain_order_b2`, `test_R_B_from_C_slide29_b3`, `test_lidar_to_camera_slide36`, `test_lidar_to_camera_random`. B2 cho tịnh tiến `(1, 2, 0)` thay vì `(-1, 0, 0)`; B3 cho `(10, 1, -0.5)` thay vì `(10, -1, -0.5)`. Thông báo test và cách sửa ghi tại mục 5 của báo cáo. Sau sửa, `python run.py check CP3` đạt 8/8 test; `python -m pytest -q -p no:cacheprovider -rfE tests/test_cp1_sensors.py tests/test_cp2_camera.py` đạt 14/14 test. `python run.py all` báo CP1–CP3 đạt, sinh `results/cp3_frames.json` và trả mã 1 vì CP4–CP5 còn TODO. Codex đã đọc JSON CP3, đối chiếu các ví dụ slide 29, 32, 34, 36, kiểm tra frozen files nguyên vẹn, hash dữ liệu cá nhân hợp lệ và hash mã nguồn khớp kết quả; không đọc trực tiếp nội dung fixture để tìm đáp án. Nhật ký CP3 này không khẳng định học viên đã tự chạy lại lệnh hoặc kiểm chứng độc lập; chưa có ghi nhận việc đó trong phiên làm việc.

## Việc tốn nhiều thời gian nhất

_(điền)_

## Một điều bạn sẽ kiểm tra ngay khi làm với robot thật

_(điền)_
