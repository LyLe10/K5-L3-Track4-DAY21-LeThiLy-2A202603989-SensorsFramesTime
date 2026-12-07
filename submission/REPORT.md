# Báo cáo Lab Day 21: Cảm biến, hệ toạ độ và thời gian

## 1. Dự đoán

Điền mục này **trước** khi viết mã, và không sửa lại sau đó. Bạn sẽ đối chiếu dự đoán với kết quả ở mục 6.

| # | Câu hỏi | Dự đoán và lý do |
|---|---|---|
| 1 | Robot đứng yên mà điểm LiDAR vẫn lệch khỏi cọc trong ảnh. Nguyên nhân là gì? |Dự đoán do sai lệch hiệu chuẩn ngoại tại giữa LiDAR và camera, bao gồm sai góc xoay hoặc sai tịnh tiến. Khi robot và vật thể đứng yên, độ lệch thời gian không làm thay đổi vị trí tương đối của vật thể.|
| 2 | Khi robot chạy, điểm LiDAR lệch thêm theo hướng chạy. Nguyên nhân là gì? |Dự đoán do LiDAR và camera không đồng bộ thời gian. Robot đã thay đổi vị trí giữa hai thời điểm đo nên dữ liệu không còn tương ứng với cùng một pose. |
| 3 | Loại lệch nào thay đổi theo khoảng cách tới vật, và thay đổi thế nào? |Sai lệch pixel do tịnh tiến ngang giảm gần theo 1/Z khi khoảng cách Z tăng. Sai lệch do góc xoay nhỏ gần như không đổi theo khoảng cách đối với các điểm gần trục quang học.|
| 4 | Loại lệch nào thay đổi theo vận tốc, và thay đổi thế nào? |Sai lệch do không đồng bộ thời gian tăng theo vận tốc khi độ lệch thời gian không đổi. Khi chạy thẳng đều, độ dịch chuyển gần đúng bằng vận tốc nhân với độ lệch thời gian.|
| 5 | Đoạn nào (S0 đứng yên, S1 chạy 1,5 m/s, S2 chạy 0,75 m/s, S3 quay 90°/s) đo độ lệch thời gian rõ nhất? |Dự đoán S3 vì vận tốc góc lớn làm thay đổi hướng quan sát nhanh, khiến độ lệch thời gian dễ được phát hiện. S0 không quan sát được độ lệch thời gian; S1 dự kiến rõ hơn S2.|
| 6 | Khi mất GNSS 30 s, nguồn nào đáng tin nhất: IMU, encoder hay giữ nguyên mẫu GNSS cuối? |Dự đoán encoder đáng tin nhất trong điều kiện mô phỏng. IMU tích lũy sai số do tích phân gia tốc, còn giữ nguyên mẫu GNSS cuối không phản ánh chuyển động của robot.|

## 2. Cảm biến (CP1)

Số liệu từ `results/cp1_sensors.json`, làm tròn đến 6 chữ số thập phân. Thời điểm bắt đầu và độ dài gap tính bằng giây; độ cũ p95 tính bằng ms tại thời điểm camera đo (`t_meas`).

| Luồng | Tần số đo được (Hz) | Khoảng mất mẫu (thời điểm, độ dài) | Độ cũ p95 của mẫu khi có ảnh (ms) |
|---|---|---|---|
| camera | 29.986806 | Bắt đầu 3.273673 s, dài 0.066942 s; bắt đầu 13.873875 s, dài 0.066317 s | — |
| LiDAR | 9.999858 | Không có | 84.277270 |
| odom | 100.000000 | Không có | 9.813000 |
| GNSS | 10.000000 | Bắt đầu 11.950000 s, dài 3.100000 s | 2051.970950 |

Sai số vị trí tuyệt đối sau 30 s mất GNSS (m): IMU **28.800413**, encoder **0.647321**, giữ mẫu GNSS cuối **45.000000**. Trong log này, encoder có sai số nhỏ nhất; giữ mẫu GNSS cuối không phản ánh quãng đường 45 m robot đã đi.

Với bias gia tốc không đổi b (m/s²), thành phần sai số vận tốc do bias là Δv(t) = ∫₀ᵗ b dτ = bt. Tích phân lần nữa cho thành phần sai số vị trí Δp(t) = ∫₀ᵗ bτ dτ = ½bt². Vì vậy, thành phần sai số vị trí do bias tăng theo t²: Δp(2t) = 4Δp(t). Công thức này xét riêng ảnh hưởng của bias với sai số vị trí và vận tốc ban đầu bằng 0; sai số tổng trong log còn có thể chịu ảnh hưởng của nhiễu và các nguồn sai số khác.

Hình dẫn chứng: `results/fig_cp1_drift.png`. Kiểm tra CP1 đã chạy: `python -m pytest tests/test_cp1_sensors.py -v` đạt 6/6 test; `python run.py check CP1` báo `CP1: ĐẠT`. Lệnh `python run.py all` sinh hai sản phẩm CP1 và báo CP2–CP5 chưa làm.

## 3. Bảng chẩn đoán (CP4, CP5)

| Triệu chứng | Nguyên nhân | Phép thử để phân biệt | Số đo trên log của bạn | Cách sửa | Sửa ở đâu |
|---|---|---|---|---|---|
| Đứng yên: lệch _(điền)_ px | _(điền)_ | _(điền)_ | θ = _(điền)_°, d = _(điền)_ cm; RMS tái chiếu trước/sau khi sửa: _(điền)_ px | _(điền)_ | _(điền)_ |
| Khi chạy: lệch _(điền)_ m | _(điền)_ | _(điền)_ | τ = _(điền)_ ms; độ dịch ở S1/S2 = _(điền)_ | _(điền)_ | _(điền)_ |

Hình dẫn chứng: `results/fig_cp4_du_vs_Z.png`, `results/fig_cp5_cost.png`.

## 4. Đo được và không đo được

1. Vì sao từ dữ liệu này chỉ xác định được ᶜT_L, mà không tách được lỗi của ᴮT_L với lỗi của ᴮT_C? _(điền)_
2. Vì sao đường cost theo τ phẳng ở S0, đáy thoải ở S2 và đáy nhọn ở S3? Dẫn đường `curves.S0`–`curves.S3` trong `results/cp5_time.json` và hình cost. _(điền)_
3. Nếu chỉ có log đứng yên thì tìm được gì, không tìm được gì? Muốn hiệu chuẩn lại sau va chạm thì log cần có những đoạn chuyển động nào? _(điền)_
4. Trong `results/cp5_time.json`, τ theo calib ban đầu (`tau_initial_calib_ms`) là _(điền)_ ms. Chênh lệch ban đầu trừ đã sửa (`tau_delta_initial_minus_corrected_ms`) là _(điền)_ ms. Giải thích kết quả: _(điền)_

## 5. Bốn lỗi cài sẵn

| Lỗi | Triệu chứng (thông báo của test trước khi sửa) | Nguyên nhân | Cách sửa |
|---|---|---|---|
| B1 `camera.normalize` | `test_normalize_b1` thất bại trước khi sửa: “normalize sai với ảnh 1280×720: kiểm lại cx, cy lấy từ đâu trong K (lỗi cài sẵn B1)”. Actual: `[0.45, -0.3]`; Expected: `[0.1, 0.05]`. | Hoán đổi cx và cy khi chuẩn hoá pixel. Ảnh có cx == cy có thể che giấu lỗi vì hoán đổi hai giá trị bằng nhau không làm thay đổi kết quả. | Lấy cx = `K[0,2]`, cy = `K[1,2]`; tính x = (u − cx)/fx, y = (v − cy)/fy. Sau sửa: 8/8 test CP2 PASS; `python run.py check CP2` báo `CP2: ĐẠT`. |
| B2 `frames.chain` | `test_chain_order_b2` thất bại trước khi sửa: “chain(A, B) phải bằng A @ B: phép bên phải (B) được áp dụng trước (lỗi cài sẵn B2)”. Actual (tịnh tiến): `(1, 2, 0)`; Expected: `(-1, 0, 0)` (thành phần y xấp xỉ 0 do sai số số thực). Hai test `test_lidar_to_camera_slide36` và `test_lidar_to_camera_random` cũng thất bại do B2. | Nhân ma trận sai thứ tự: `T @ out` tạo tích đảo thứ tự truyền vào. | Đổi thành `out @ T` để `chain(A, B)` bằng `A @ B`. Hai test LiDAR → camera đạt sau sửa. Trước sửa B2–B3: 4 passed, 4 failed; sau sửa: 8/8 test CP3 PASS, `python run.py check CP3` báo `CP3: ĐẠT`; regression CP1–CP2: 14/14 PASS. |
| B3 `frames.R_B_from_C` | `test_R_B_from_C_slide29_b3` thất bại trước khi sửa: “(1; 0,5; 10) trong {C} = (10; −1; −0,5) trong {B}: kiểm lại bảng đổi trục (lỗi cài sẵn B3)”. Actual: `(10, 1, -0.5)`; Expected: `(10, -1, -0.5)`. | Sai dấu trục y_B: dùng y_B = x_C thay vì y_B = −x_C. | Đổi phần tử hàng 2, cột 1 của ma trận từ +1 thành −1 để y_B = −x_C. Sau sửa, test đổi trục và kiểm tra định thức +1 đều đạt trong bộ 8/8 test CP3 PASS. |
| B4 `timing.camera_time` | _(điền)_ | _(điền)_ | _(điền)_ |

## 6. Đối chiếu dự đoán

Với từng dự đoán ở mục 1: đúng hay sai, và vì sao (dẫn số đo). _(điền)_

## 7. Deskew

RMS khoảng cách từ điểm tường tới đường thẳng, trước/sau deskew: _(điền)_ / _(điền)_ m (`results/cp5_deskew.json`).

Deskew sửa được gì, không sửa được gì: _(điền)_

## 8. Giới hạn

Log mô phỏng này khác robot thật ở những điểm nào, và các khác biệt đó ảnh hưởng thế nào tới kết luận của bạn? _(điền)_
