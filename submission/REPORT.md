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

![Sai lệch vị trí trong 30 s mất GNSS](../results/fig_cp1_drift.png)

Bằng chứng kiểm tra CP1 đã ghi nhận ở bước trước: `python -m pytest tests/test_cp1_sensors.py -v` đạt 6/6 test; `python run.py check CP1` báo `CP1: ĐẠT`. Lượt chạy pipeline tại bước CP1 sinh hai sản phẩm CP1 và báo CP2–CP5 chưa làm; manifest hiện có ghi nhận lượt chạy hoàn tất CP1–CP5. CP6-B chỉ đối chiếu artifacts, không chạy lại các lệnh này.

## 3. Bảng chẩn đoán (CP4, CP5)

| Triệu chứng | Nguyên nhân | Phép thử để phân biệt | Số đo trên log của bạn | Cách sửa | Sửa ở đâu |
|---|---|---|---|---|---|
| Đứng yên S0: du = u_LiDAR − u_camera âm, từ −23.2306827659 px ở cọc gần (Z = 5.7150 m) đến −16.5860764943 px ở cọc xa (Z = 34.6815 m); độ lệch đứng nhỏ, max abs(dv) = 0.1364827984 px | `both`: sai lệch góc quay và tịnh tiến. Robot đứng yên nên độ trễ thời gian không gây lệch vị trí tương đối | Fit du = a + b/Z trên 6 cọc: a = −15.2583726466 px, b = −45.7234860011 px·m. Thành phần a gần như không đổi biểu thị xoay; b/Z giảm theo độ sâu biểu thị tịnh tiến. Xem `results/fig_cp4_du_vs_Z.png` | Ước lượng ban đầu từ fit: θ = −1.0926679603°, d = −0.0571543575 m (−5.7154357501 cm). Sau tối ưu: θ = −1.0926679603°, d = −0.0485543575 m (−4.8554357501 cm). RMSE tái chiếu trước/sau: 18.7043708755 / 0.0645141547 px | Giữ nguyên T_B_C; chỉ sửa T_B_L theo R_mới = rot_z(θ) @ R_cũ, t_mới = t_cũ + (0, d, 0). Quét lưới thô 31×31 rồi mịn 31×31 với bước bằng 1/10 để tối thiểu hóa RMSE S0 | `starter/extrinsics.py`; pipeline chính thức sinh `results/cp4_extrinsics.json` và `results/calib_corrected.json` |
| Khi chạy, chưa bù τ: cọc lệch dọc x trong {W} ở S1/S2 = 0.164853 / 0.081444 m so với S0 | Sai lệch timestamp LiDAR so với thời điểm đo thật. B4 là lỗi dùng nhầm thời điểm nhận ảnh camera đã được sửa trước khi sinh các số đo này | So vận tốc và độ dịch S1/S2: 1.500555 / 0.749241 m/s, tỉ số độ dịch = 2.024136 ≈ 2; đối chiếu cost S0 gần phẳng với S3 có đáy rõ trong hình CP5 | τ = 109.75 ms theo calib đã sửa. Sau bù, độ dịch S1/S2 = −0.000043753 / −0.001187306 m. RMS pixel S3 giảm 181.147308 → 1.111236 px | Camera ghép theo t_meas; LiDAR dùng t_point = scan_stamp − τ + t_rel; nội suy pose tại thời điểm đo rồi chuyển điểm về mốc camera | `starter/timing.py`: `camera_time`, `interp_pose`, `project_center_at_camera_time`, `estimate_tau`. Trên robot thật cần kiểm tra driver gắn timestamp; calibration hình học sửa riêng ở T_B_L |

![Residual ngang theo nghịch đảo độ sâu và đường fit trên S0](../results/fig_cp4_du_vs_Z.png)

Hình cost thời gian `results/fig_cp5_cost.png` được dẫn ở mục 4.

Số liệu CP4 lấy từ `results/cp4_extrinsics.json`; “ban đầu từ fit” là kết quả `classify`, còn “sau tối ưu” là kết quả `refine`, đều là tham số hiệu chỉnh so với calib gốc. Calib gốc chưa áp dụng hiệu chỉnh (θ = 0°, d = 0 m). θ âm quay theo chiều kim đồng hồ nhìn từ trên xuống; d âm dịch sang phải robot trong hệ body. Phép fit là xấp xỉ, còn tối ưu dùng phép biến đổi và chiếu camera đầy đủ. `results/calib_corrected.json` chỉ thay đổi T_B_L; T_B_C giữ nguyên. RMSE sau nhỏ hơn 1 px; chưa có kết quả chấm chính thức để kết luận sai số θ/d so với ground truth ẩn.

Nơi sửa cần phân biệt: sai lệch hình học được sửa trong extrinsics T_B_L của tệp calib (sản phẩm lab là `results/calib_corrected.json`); timestamp gắn sai cần sửa ở driver, bảo đảm dùng thời điểm đo; còn đưa hai số đo về cùng mốc cần sửa bước nội suy và chuỗi biến đổi trong pipeline. Chỉnh calib không thay thế việc sửa timestamp hoặc nội suy. Sau va chạm, kiểm lại bằng S0 rồi S1/S2 và S3 như mục 4.3.


Quan hệ vận tốc–sai lệch không gian CP5: khi chưa bù τ, Δx ≈ v·Δτ. S2 có vận tốc bằng khoảng nửa S1 nên độ dịch 0.081444 m cũng xấp xỉ nửa 0.164853 m của S1. Từ `world_shift_tau0`, Δx/v cho τ riêng S1/S2 = 109.861526 / 108.701720 ms, gần nghiệm chung 109.75 ms. Sau bù, cả hai độ dịch gần 0; tỉ số phần dư không còn có ý nghĩa kiểm chứng quy luật gấp đôi. Quy luật này xét độ dịch trong {W}, không yêu cầu tỉ số sai số pixel S1/S2 bằng 2.

## 4. Đo được và không đo được

1. Vì sao từ dữ liệu này chỉ xác định được ᶜT_L, mà không tách được lỗi của ᴮT_L với lỗi của ᴮT_C? Các cặp tâm cọc LiDAR–pixel camera ràng buộc phép biến đổi tương đối ᶜT_L = (ᴮT_C)⁻¹ @ ᴮT_L. Với cùng một phép biến đổi cứng Q, thay cả hai extrinsics bằng Q @ ᴮT_C và Q @ ᴮT_L vẫn cho (Q @ ᴮT_C)⁻¹ @ (Q @ ᴮT_L) = (ᴮT_C)⁻¹ @ ᴮT_L, nên dự đoán pixel không đổi. Vì vậy quan sát này không xác định riêng sai lệch của mỗi cảm biến so với body frame; cần thêm ràng buộc độc lập gắn với body để tách chúng. Theo quy ước đề bài trong `docs/FRAMES.md`, chọn giữ cố định T_B_C và chỉ hiệu chỉnh T_B_L. Đây là lựa chọn mốc tham chiếu, không phải bằng chứng rằng camera thực tế không có sai số lắp đặt. Kết quả CP4 tuân thủ lựa chọn này trong `results/calib_corrected.json`.
2. Vì sao đường cost theo τ phẳng ở S0, đáy thoải ở S2 và đáy nhọn ở S3? Theo `curves.S0`–`curves.S3` trong `results/cp5_time.json`, trên lưới −50…250 ms, bước 2 ms:

   | Đoạn | RMS nhỏ nhất trên lưới (px) | τ tại đáy lưới (ms) | Phân tích |
   |---|---|---|---|
   | S0 đứng yên | 0.836054 | −4 | RMS chỉ dao động 0.836054–0.960895 px trên 816 cặp hợp lệ cho toàn dải τ. Pose đứng yên không cung cấp thông tin thời gian; đáy nhỏ do nhiễu/nội suy không phải ước lượng τ đáng tin. |
   | S1 chạy 1,5 m/s | 0.994518 | 110 | Chuyển động làm cost nhạy với τ hơn S2; đáy rõ hơn. |
   | S2 chạy 0,75 m/s | 1.348928 | 96 | Đáy rộng và gợn: RMS toàn dải chỉ 1.348928–1.902019 px. Chạy chậm làm tín hiệu thời gian yếu, nên riêng đáy S2 lệch khỏi nghiệm chung. |
   | S3 quay 90°/s | 1.162672 | 110 | RMS toàn dải lên tới 267.802813 px; chuyển động quay làm hướng nhìn đổi nhanh, nên đáy nhọn và đo τ rõ nhất. |

   Ước lượng chung dùng S1–S3, tối thiểu hóa tổng `rms² · n`, không dùng S0 để chọn τ. Đường `curves.total` là RMS gộp có trọng số số cặp, đạt 1.168056 px tại 110 ms trên lưới thô; quét mịn ±3 ms, bước 0,25 ms cho **τ = 109.75 ms**. Hình hiển thị 109.8 ms do làm tròn.

   | Đoạn | RMS tại τ = 0 (px) | RMS tại τ = 109.75 ms (px) |
   |---|---|---|
   | S0 | 0.842910 | 0.878474 |
   | S1 | 10.863282 | 0.992376 |
   | S2 | 1.609345 | 1.406859 |
   | S3 | 181.147308 | 1.111236 |

   Bảng trên lấy từ `rms_px_by_segment_tau0` và `rms_px_by_segment_tau_est`; đường S0 trên lưới dùng tập cặp cố định riêng theo contract nên số tại τ = 0 hơi khác bảng. Không kỳ vọng S0 giảm sau bù thời gian.

   ![Cost RMS pixel theo τ của S0–S3 và tổng](../results/fig_cp5_cost.png)

3. Nếu chỉ có log đứng yên thì tìm được gì, không tìm được gì? Muốn hiệu chuẩn lại sau va chạm thì log cần có những đoạn chuyển động nào? Phần CP4: với các cọc ở nhiều độ sâu trong S0, ước lượng được hai tham số hiệu chỉnh yaw θ và tịnh tiến ngang d của mô hình tương đối LiDAR–camera, sau khi cố định T_B_C. Không tách riêng sai lệch từng cảm biến so với body và không xác định được độ lệch thời gian từ cảnh đứng yên vì đổi thời điểm không đổi hình học quan sát. Phần các đoạn chuyển động và kiểm chứng theo CP5: sau va chạm, thu S0 với cọc ở nhiều độ sâu để hiệu chỉnh hình học trước; thêm S1/S2 chạy thẳng ở hai vận tốc và S3 quay để đo τ. Kiểm lại residual S0 sau sửa T_B_L, rồi kiểm cost S3, quan hệ độ dịch ≈ v·Δτ ở S1/S2 và độ thẳng tường sau deskew. S2 chạy chậm đo τ kém rõ hơn S1; S3 giúp xác định τ rõ nhất.
4. Trong `results/cp5_time.json`, τ theo calib ban đầu (`tau_initial_calib_ms`) là **124.5 ms**. Chênh lệch ban đầu trừ đã sửa (`tau_delta_initial_minus_corrected_ms`) là **+14.75 ms**, so với τ = **109.75 ms** dùng `results/calib_corrected.json`. Sai lệch hình học có thể bị phép tối ưu thời gian hấp thụ một phần khi robot chuyển động, làm τ bị lệch. Đường S0 sau sửa calib gần phẳng và ở mức dưới 1 px cho thấy thay τ không tạo tín hiệu hình học có ích khi đứng yên; phải tách việc sửa calib ở S0 khỏi ước lượng τ bằng các đoạn chuyển động. Không có đường S0 theo calib ban đầu trong JSON để so trực tiếp hai đường. Chênh lệch 14.75 ms là ảnh hưởng của lựa chọn calib trong thí nghiệm, không phải sai số so với τ ground truth ẩn.

## 5. Bốn lỗi cài sẵn

| Lỗi | Triệu chứng (thông báo của test trước khi sửa) | Nguyên nhân | Cách sửa |
|---|---|---|---|
| B1 `camera.normalize` | `test_normalize_b1` thất bại trước khi sửa: “normalize sai với ảnh 1280×720: kiểm lại cx, cy lấy từ đâu trong K (lỗi cài sẵn B1)”. Actual: `[0.45, -0.3]`; Expected: `[0.1, 0.05]`. | Hoán đổi cx và cy khi chuẩn hoá pixel. Ảnh có cx == cy có thể che giấu lỗi vì hoán đổi hai giá trị bằng nhau không làm thay đổi kết quả. | Lấy cx = `K[0,2]`, cy = `K[1,2]`; tính x = (u − cx)/fx, y = (v − cy)/fy. Sau sửa: 8/8 test CP2 PASS; `python run.py check CP2` báo `CP2: ĐẠT`. |
| B2 `frames.chain` | `test_chain_order_b2` thất bại trước khi sửa: “chain(A, B) phải bằng A @ B: phép bên phải (B) được áp dụng trước (lỗi cài sẵn B2)”. Actual (tịnh tiến): `(1, 2, 0)`; Expected: `(-1, 0, 0)` (thành phần y xấp xỉ 0 do sai số số thực). Hai test `test_lidar_to_camera_slide36` và `test_lidar_to_camera_random` cũng thất bại do B2. | Nhân ma trận sai thứ tự: `T @ out` tạo tích đảo thứ tự truyền vào. | Đổi thành `out @ T` để `chain(A, B)` bằng `A @ B`. Hai test LiDAR → camera đạt sau sửa. Trước sửa B2–B3: 4 passed, 4 failed; sau sửa: 8/8 test CP3 PASS, `python run.py check CP3` báo `CP3: ĐẠT`; regression CP1–CP2: 14/14 PASS. |
| B3 `frames.R_B_from_C` | `test_R_B_from_C_slide29_b3` thất bại trước khi sửa: “(1; 0,5; 10) trong {C} = (10; −1; −0,5) trong {B}: kiểm lại bảng đổi trục (lỗi cài sẵn B3)”. Actual: `(10, 1, -0.5)`; Expected: `(10, -1, -0.5)`. | Sai dấu trục y_B: dùng y_B = x_C thay vì y_B = −x_C. | Đổi phần tử hàng 2, cột 1 của ma trận từ +1 thành −1 để y_B = −x_C. Sau sửa, test đổi trục và kiểm tra định thức +1 đều đạt trong bộ 8/8 test CP3 PASS. |
| B4 `timing.camera_time` | Tái hiện trước sửa bằng riêng hàm lỗi từ `HEAD:starter/timing.py` trong bộ nhớ, chạy `test_camera_time_b4`: FAILED, “ghép theo thời điểm đo, không theo lúc nhận (lỗi cài sẵn B4)”. Actual `[1.03, 2.03]`; Expected `[1.0, 2.0]`; chênh 0.03 s. Đây là bằng chứng tái hiện, không phải log lịch sử trước sửa. | Trả `cam["t_recv"]` thay vì `cam["t_meas"]`: dùng lúc driver nhận ảnh làm mốc ghép, đưa độ trễ truyền vào phép đo τ. | Trả `cam["t_meas"]`. Trên mã hiện tại, `test_camera_time_b4` PASS; toàn bộ `python -m pytest -v -p no:cacheprovider tests/test_cp5_timing.py` đạt 7/7 test, gồm nội suy, yaw wrap, B4, world shift, estimate_tau P1/P2 và deskew. Không sửa file mã nguồn để tái hiện B4. |

## 6. Đối chiếu dự đoán

Sáu dự đoán ở mục 1 được giữ nguyên. Đối chiếu dưới đây dùng số đo từ log MSHV `2A202603989`; kết luận chỉ áp dụng trong điều kiện mô phỏng của lab.

| # | Đánh giá dự đoán CP0 | Kết quả thực tế và lý do |
|---|---|---|
| 1 | Đúng trong mô hình của lab | Ở S0, residual ngang trước sửa là −23.230683 đến −16.586076 px. CP4 phân loại `both`; hiệu chỉnh θ = −1.092668°, d = −4.855436 cm làm RMS giảm 18.704371 → 0.064514 px. Cảnh đứng yên không cung cấp tín hiệu đo τ, nên kết quả phù hợp nguyên nhân hình học. Dữ liệu chỉ ràng buộc extrinsics tương đối; việc sửa riêng T_B_L là quy ước lab, không chứng minh lỗi chỉ thuộc LiDAR. |
| 2 | Đúng | Với calib đã sửa nhưng chưa bù τ, tâm cọc trong {W} ở S1/S2 dịch 0.164853 / 0.081444 m so với S0. Bù τ = 109.75 ms và chuyển về cùng thời điểm làm độ dịch còn −0.000043753 / −0.001187306 m; RMS pixel S3 giảm 181.147308 → 1.111236 px. Điều này phù hợp sai lệch do dùng số đo ở hai pose khác nhau. |
| 3 | Đúng với xấp xỉ góc nhỏ đã nêu | Fit trên sáu cọc cho a = −15.258373 px và b = −45.723486 px·m trong du = a + b/Z. Cọc gần Z = 5.7150 m lệch −23.230683 px, cọc xa Z = 34.6815 m lệch −16.586076 px: độ lớn phần b/Z giảm khi Z tăng, còn a không phụ thuộc Z trong mô hình fit. Đây là phép chẩn đoán xấp xỉ; tham số hiệu chỉnh cuối lấy từ phép chiếu đầy đủ của CP4. |
| 4 | Đúng cho chuyển động thẳng của log | S1/S2 có vận tốc 1.500555 / 0.749241 m/s, độ dịch khi chưa bù τ là 0.164853 / 0.081444 m, tỉ số 2.024136 ≈ 2. Các giá trị Δx/v tương ứng 109.861526 / 108.701720 ms, gần τ chung 109.75 ms, phù hợp Δx ≈ v·Δτ. Không suy rộng tỉ số này sang sai số pixel hoặc tỉ số phần dư gần 0 sau bù. |
| 5 | Đúng về khả năng quan sát τ | Đường S0 chỉ dao động 0.836054–0.960895 px, không cho nghiệm τ đáng tin. S2 dao động 1.348928–1.902019 px, đáy thoải tại 96 ms; S1 có đáy tại 110 ms và RMS toàn dải lên tới 17.018926 px. S3 có đáy tại 110 ms và RMS toàn dải lên tới 267.802813 px, nhạy với τ rõ nhất. S3 và nghiệm chung 109.75 ms phù hợp dự đoán; đáy nhỏ của S0 không phải bằng chứng đo được τ. |
| 6 | Đúng trong thí nghiệm mất GNSS 30 s | Sai số vị trí tuyệt đối của encoder là 0.647321 m, nhỏ hơn IMU 28.800413 m và giữ GNSS cuối 45.000000 m (`cp1_sensors.json`). Bias gia tốc tích lũy qua hai lần tích phân; giữ mẫu GNSS cuối không phản ánh chuyển động. Kết luận encoder tốt nhất ở đây phụ thuộc điều kiện mô phỏng, không bảo đảm khi bánh xe thật bị trượt. |

Nguồn đối chiếu: `results/cp1_sensors.json`, `results/cp4_extrinsics.json`, `results/cp5_time.json`; các hình CP1, CP4 và cost CP5 ở mục 2–4.

## 7. Deskew

RMS khoảng cách từ điểm tường tới đường thẳng, trước/sau deskew: **0.139961173 / 0.016693818 m** (13.9961 / 1.6694 cm), giảm **88.07%** (`results/cp5_deskew.json`). Đây là trung vị RMS trên **32 vòng quét S3**, không phải RMS gộp tất cả điểm. RMS sau nhỏ hơn ngưỡng 3 cm của R7 trên log cá nhân này.

Deskew bù biến dạng do các điểm trong cùng một vòng quét được đo ở các pose khác nhau: dùng t0 = scan_stamp − τ và thời điểm từng điểm t0 + t_rel, chuyển {L} → {B} → {W} rồi về {B} tại t0. Hình một vòng quét cho thấy các điểm tường sau bù thẳng hơn. Deskew chỉ sửa méo trong một vòng quét; không tự ước lượng/sửa extrinsics hay τ sai, không thay thế đồng bộ LiDAR–camera, và không bù chuyển động riêng của vật thể. Kết quả phụ thuộc calibration, timestamp và pose nội suy đúng.

![Tường trước và sau deskew trong một vòng quét S3](../results/fig_cp5_deskew.png)

Bằng chứng hiện có: `results/run_status.json` ghi MSHV `2A202603989`, CP1–CP5 đều `ok`. Ở CP6-B, đối chiếu SHA-256 theo quy tắc chuẩn hóa xuống dòng của repo cho thấy 6/6 tệp mã nguồn và 11/11 artifacts khớp manifest; MSHV khớp `MSHV.txt`. Kết quả 7/7 test CP5 là bằng chứng đã ghi nhận ở bước trước, không phải lượt chạy CP6-B. Việc đối chiếu này không xác nhận điểm hoặc sai số τ trên bộ log ẩn chính thức.

## 8. Giới hạn

| Giả thiết của mô phỏng | Khác biệt có thể gặp trên robot thật và ảnh hưởng tới kết luận |
|---|---|
| Cọc và tường đứng yên; LiDAR đã có nhãn cọc/tường, camera có sẵn phát hiện cọc | Người và vật có thể chuyển động; phân đoạn, phát hiện hoặc ghép cọc có thể sai. Residual khi đó có thêm sai số quan sát và chuyển động vật thể, nên không thể quy mọi lệch cho extrinsics hoặc τ như trong lab. |
| Camera pinhole, hệ số méo đều bằng 0; hình học quan sát đơn giản | Méo ảnh và sai số intrinsics có thể làm residual phụ thuộc vị trí trong ảnh. Fit du = a + b/Z không đủ để quy kết toàn bộ residual cho yaw và tịnh tiến ngang; RMS thấp trên các cọc của lab không bảo đảm đúng trên toàn ảnh thật. |
| Odometry được coi là pose chuẩn, với nhiễu nhỏ; chuyển động trên mặt phẳng | Pose thật có thể trôi, bánh xe trượt và có chuyển động ngoài mặt phẳng. Sai số pose/nội suy ảnh hưởng cả ước lượng τ lẫn deskew. Encoder tốt nhất trong log mất GNSS này không có nghĩa luôn tốt nhất trên robot thật. |
| Hiệu chỉnh extrinsics chỉ gồm yaw θ và tịnh tiến ngang d, giữ cố định T_B_C | Va chạm thật có thể làm thay đổi các thành phần pose khác hoặc cả camera. Kết quả hai tham số của lab chỉ đánh giá mô hình đã quy định; không đủ để xác định mọi sai lệch lắp đặt, cũng không tách riêng lỗi hai cảm biến so với body. |
| τ LiDAR được mô hình bằng một hằng số; camera có t_meas, mỗi điểm LiDAR có t_rel | Timestamp thật có thể có jitter, trôi đồng hồ hoặc không phản ánh đúng thời điểm đo. Một giá trị τ cố định và nội suy pose đúng vẫn có thể chưa giải thích hết residual; cần kiểm lại ý nghĩa timestamp tại driver trước khi diễn giải số đo. |
| Có đủ S0, hai đoạn chạy thẳng và đoạn quay, cùng các cọc ở nhiều độ sâu | Log thật thiếu chuyển động quay hoặc thiếu độ đa dạng khoảng cách sẽ làm phép đo thời gian hay phân biệt xoay/tịnh tiến kém rõ. Đáy cost nhỏ và RMS thấp chỉ có ý nghĩa cùng điều kiện quan sát; các số đo trên log cá nhân không chứng minh đạt ngưỡng trên log khác. |
