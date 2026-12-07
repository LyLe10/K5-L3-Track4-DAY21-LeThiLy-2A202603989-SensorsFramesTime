# Báo cáo Stretch ST2 và ST3 — Day 21

MSHV: **2A202603989**. Baseline phần bắt buộc: commit `bc17662b3345035c0357a1905542e90aaec16bef`; điểm D công khai đã có là 70/70. ST-FINAL đã sinh lại artifacts để nộp bằng hai script Stretch với `--submission`, giữ nguyên thuật toán và cấu hình, rồi đối chiếu với thực nghiệm đã lưu trong `/tmp`. Quy trình sinh trực tiếp này là cách diễn giải của người học, chưa được giảng viên xác nhận.

## 1. Phạm vi, bằng chứng và trạng thái nộp

Yêu cầu đối chiếu: [docs/STRETCH.md](../docs/STRETCH.md), [RUBRIC.md](../RUBRIC.md), [SUBMISSION.md](../SUBMISSION.md), [RULES.md](../RULES.md) và [docs/CONTRACTS.md](../docs/CONTRACTS.md). ST2 được mô tả ở mức tối đa +5, ST3 tối đa +3, do giảng viên chấm thủ công. Chưa có kết quả chấm thưởng; báo cáo không tuyên bố đã đạt +8 điểm.

Mã trong repository: [xcorr_offset.py](../stretch/xcorr_offset.py), [calib_coverage.py](../stretch/calib_coverage.py). Dùng NumPy và Matplotlib có sẵn, không thêm dependencies. ST1 không thực hiện.

Các artifacts chính thức dùng để nộp trong repository (từ “chính thức” chỉ bộ tệp được người học chọn nộp, không hàm ý giảng viên đã chấp thuận quy trình):

| Phần | Artifact trong repository | Nội dung |
|---|---|---|
| ST2 | [results/stretch_ST2.json](../results/stretch_ST2.json) | Kết quả chính, đường NCC, sensitivity, synthetic tests và đối chiếu CP5 |
| ST2 | [independent_result.json](../results/stretch_ST2/independent_result.json) | Nghiệm độc lập, được script ghi trước khi đọc CP5 |
| ST2 | [yaw_rate_alignment.png](../results/stretch_ST2/yaw_rate_alignment.png) | Yaw-rate trước/sau căn chỉnh |
| ST2 | [normalized_cross_correlation.png](../results/stretch_ST2/normalized_cross_correlation.png) | NCC theo τ trên tập mẫu cố định |
| ST3 | [results/stretch_ST3.json](../results/stretch_ST3.json) | Từng trial, thống kê A/B, validation và metadata tái lập |
| ST3 | [experiment_config.json](../results/stretch_ST3/experiment_config.json) | Cấu hình và 30 seed, ghi trước validation/thực nghiệm |
| ST3 | [trials_checkpoint.json](../results/stretch_ST3/trials_checkpoint.json) | Kết quả từng trial được script ghi trong quá trình chạy |
| ST3 | [coverage_AB.png](../results/stretch_ST3/coverage_AB.png) | Độ phủ góc bàn cờ A/B, seed đầu, radial |
| ST3 | [rms_vs_f_error.png](../results/stretch_ST3/rms_vs_f_error.png) | RMS và sai số f, có dấu ca chưa hội tụ |
| ST3 | [f_error_distribution.png](../results/stretch_ST3/f_error_distribution.png) | Phân bố sai số f, giữ mọi nghiệm hữu hạn |

**Điểm chưa thống nhất trong quy định:** [RULES.md](../RULES.md) và [docs/CONTRACTS.md](../docs/CONTRACTS.md) quy định `results/` chỉ sinh bằng `python run.py all`, còn [docs/STRETCH.md](../docs/STRETCH.md) yêu cầu số đo tại `results/stretch_<mã>.json`. Pipeline `run.py all` chỉ chạy CP1–CP5, không gọi script Stretch và không có hook sinh các tệp này.

**Cách xử lý được người học lựa chọn, chưa được giảng viên xác nhận:** sinh trực tiếp JSON và hình bằng implementation Stretch qua `--submission` để đáp ứng đích nộp cụ thể của STRETCH. Đây không phải ngoại lệ chính thức hoặc sự chấp thuận của giảng viên. `submit-check` không giải quyết mâu thuẫn quy định này và không xác nhận điểm thưởng.

Nguồn gốc: tất cả JSON/hình ở bảng được script sinh mới, không sao chép số liệu hoặc chỉnh sửa artifacts thủ công. ST2 dùng log cá nhân và chỉ đọc CP5 sau khi ghi nghiệm độc lập; ST3 dùng mô phỏng seed gốc 21, đủ 30 seed, cùng ngân sách 400 vòng như trước. Hai JSON ghi `artifact_status = submission_workflow_unconfirmed_by_instructor` và `submission_workflow` nêu rõ cách diễn giải chưa xác nhận.

Chế độ mặc định vẫn xuất thử nghiệm dưới `/tmp`; `--submission` không kết hợp với `--output`. Chế độ submission cố định đích JSON chính và danh sách tệp phụ trong `results/stretch_ST2/`, `results/stretch_ST3/`, từ chối symlink ở đích, đưa cache Matplotlib vào `/tmp`, không có đường ghi artifacts core. Các bản thử nghiệm `/tmp/day21_st2/`, `/tmp/day21_st3/` được giữ nguyên để đối chiếu, không phải bộ tệp nộp.

## 2. ST2 — Cross-correlation yaw-rate, độc lập với camera

### 2.1. Mục tiêu, dữ liệu và quy ước dấu

Ước lượng độ trễ timestamp LiDAR trên log cá nhân MSHV 2A202603989 bằng so sánh yaw-rate LiDAR với odometry. Estimator chỉ đọc `meta.json`, `odom.csv` và `lidar.npz` trong `data/my_log/` (dữ liệu cá nhân được Git bỏ qua). Không đọc camera, không dùng reprojection, không lấy τ CP5 làm đáp án hoặc giới hạn tìm kiếm, không deskew bằng odometry trước khi trích yaw-rate LiDAR. Không dùng fixture hay ground truth ẩn để tìm nghiệm.

Theo quy ước của lab:

```text
t_meas = scan_stamp - tau + t_rel
r = scan_stamp + effective_t_rel
t_meas_feature = r - tau
```

τ dương nghĩa là stamp LiDAR trễ hơn thời điểm thật; hiệu chỉnh bằng cách **trừ τ khỏi thời gian thô LiDAR**. Yaw-rate tính bằng rad/s, τ nội bộ bằng giây; bảng và hình đổi sang ms hoặc deg/s có nhãn rõ ràng.

### 2.2. Trích xuất tín hiệu và căn chỉnh

1. Nhóm điểm theo scan, chỉ lấy `label == 0`; sắp theo `t_rel`. Với phương pháp chính, tách các cụm thời gian liên tục, chọn cụm dài nhất rồi lấy lát 20 ms quanh trung vị để tránh nối hai phía qua biên scan.
2. Fit PCA/SVD trên xy. Yêu cầu ít nhất 12 điểm và tỷ số singular value nhỏ/lớn không quá 0,1. Timestamp đặc trưng là `scan_stamp + mean(t_rel)` của chính các điểm được fit, không mặc định +50 ms.
3. Góc đường thẳng có chu kỳ π: dùng `unwrap(2 * angle) / 2`. Với tường đứng yên, yaw-rate robot bằng âm sai phân góc tường trên thời gian giữa hai đặc trưng. Chỉ ghép scan liên tiếp, thời gian tăng và khoảng cách dưới hai chu kỳ scan trung vị.
4. Unwrap yaw odometry trước nội suy. Với khoảng LiDAR thô `[a,b]` và lag τ, tính yaw-rate odometry bằng `(yaw(b−τ)−yaw(a−τ))/(b−a)`. Hai nguồn được so trên cùng khoảng đo, không so một đạo hàm nhiễu tức thời với tốc độ trung bình.
5. Chọn S3 (17,35–20,65 s) và vùng mở rộng ±1 s. Miền lag được suy ra độc lập từ mốc 20%–80% của đoạn bắt đầu quay trong hai chuỗi, có đệm theo chu kỳ/khoảng lấy mẫu; vùng tìm sự kiện là 16,4–19,0 s. Không dùng CP5 để đặt miền.
6. Trước khi quét, lấy giao các khoảng có odometry hợp lệ cho toàn miền lag và giữ nguyên tập này cho cả lưới thô/mịn. Không ngoại suy. Tối đa hóa correlation đã trừ trung bình và chuẩn hóa chuẩn Euclid. Yêu cầu ít nhất 12 khoảng và độ lệch chuẩn mỗi chuỗi ít nhất 0,02 rad/s.
7. Quét thô bước tối đa 1 ms rồi tinh chỉnh quanh đỉnh; kiểm tra đỉnh sát biên, đỉnh cạnh tranh cách ít nhất 20 ms và có NCC chênh dưới 0,001, cùng cảnh báo NCC yếu dưới 0,95.

Nghiệm chính và tham số được chốt, ghi `independent_result.json` trước khi đọc JSON CP5. Các biến thể độ nhạy không thay thế nghiệm chính dựa trên mức gần CP5.

### 2.3. Kết quả và đối chiếu CP5

Nguồn số: `primary`, `search_bracket`, `wall_observations`, `cp5_comparison` trong [JSON ST2 dùng để nộp](../results/stretch_ST2.json).

| Đại lượng | Giá trị |
|---|---:|
| τ ST2 (ms) | 110,062914 |
| NCC cực đại | 0,999010492 |
| Số khoảng thời gian chung | 41 |
| Miền tìm kiếm τ (ms) | -436,223987 đến 660,548945 |
| Miền thời gian LiDAR thô của tập chung (s) | 16,397586 đến 20,512730 |
| Số điểm lưới NCC thô | 1098 |
| Bước tinh chỉnh (ms) | 0,099979 |
| Độ lệch chuẩn yaw-rate LiDAR / odometry tại đỉnh (rad/s) | 0,615930 / 0,614457 |
| RMSE hai yaw-rate tại đỉnh (rad/s) | 0,027408 |
| τ CP5 đã lưu (ms) | 109,750 |
| ST2 − CP5 (ms) | +0,312914 |
| Cảnh báo của nghiệm chính | Không; `warnings = []`, không có đỉnh phụ được ghi nhận |

Trên toàn log, chấp nhận 209 quan sát hướng tường, không loại scan; trung vị 397 điểm được chọn mỗi fit. Số 41 ở bảng là số khoảng dùng cho correlation sau chọn cửa sổ và giao miền thời gian, không phải số điểm tường.

Đối chiếu CP5 sử dụng kết quả `estimate_tau` đã có trong [results/cp5_time.json](../results/cp5_time.json), không chạy lại camera/reprojection. Chênh **+0,312914 ms là chênh giữa hai estimator, không phải sai số so với ground truth**. Hai mục tiêu đo khác nhau; xấp xỉ thời gian đại diện, méo trong lát scan và nhiễu yaw có thể làm nghiệm khác nhau.

Hình `yaw_rate_alignment.png` cho thấy đoạn bắt đầu quay LiDAR trễ trên đồng hồ thô, khớp hơn sau khi trừ τ. Hình NCC có một cực đại nội miền trên tập 41 khoảng cố định. Hai hình được sinh lại trong `results/stretch_ST2/` và khớp từng byte với bản thử nghiệm; liên kết nằm ở mục 1.

### 2.4. Độ nhạy và méo trong scan

Mọi biến thể dùng cùng miền lag của phương pháp chính; từng biến thể giữ tập mẫu cố định khi so các lag. Cửa sổ khác nhau có thể làm số khoảng khác nhau.

| Biến thể | τ (ms) | NCC | Số khoảng | RMS fit tường trung vị trong S3 (m) |
|---|---:|---:|---:|---:|
| `slice_12ms_mean` | 110,262872 | 0,999290462 | 41 | 0,020126 |
| `slice_30ms_mean` | 109,762976 | 0,998452544 | 41 | 0,045297 |
| `slice_20ms_leverage_time` | 108,663204 | 0,999839172 | 41 | 0,024911 |
| `full_scan_mean_time` | 113,462210 | 0,992963099 | 41 | 0,139908 |
| `full_scan_leverage_time` | 107,663411 | 0,999924201 | 41 | 0,139908 |
| `slice_20ms_padding_0.5s` | 111,862541 | 0,997815367 | 36 | 0,024911 |
| `slice_20ms_padding_1.5s` | 110,062914 | 0,999306201 | 46 | 0,024911 |

Lát 12–30 ms cho τ khoảng 109,763–110,263 ms. Với cùng lát 20 ms, timestamp trọng số hình học cho khoảng 108,663 ms; đây là chẩn đoán xấp xỉ bậc nhất cho quay, không phải hiệu chỉnh đúng tuyệt đối. Toàn scan với thời gian trung bình cho khoảng 113,462 ms và RMS tường S3 khoảng 0,139908 m, so với RMS khoảng 0,024911 m ở lát 20 ms. Điều này cho thấy thời gian đại diện và méo trong scan có ảnh hưởng đo được. Không chọn biến thể có NCC lớn nhất sau khi đã so CP5 để thay cho nghiệm chính.

Giới hạn lát 20 ms vẫn coi các điểm là đồng thời tại mean(t_rel), nên còn residual distortion. Vùng lưới thô có NCC giảm không quá 0,001 so với đỉnh trải 90,666929–131,658443 ms. Đây không phải khoảng tin cậy; bước tinh chỉnh khoảng 0,1 ms cũng không chứng minh độ chính xác 0,1 ms.

### 2.5. Khả năng quan sát và kiểm thử

| Chuyển động | Thông tin về τ từ yaw-rate |
|---|---|
| Đứng yên | Yaw-rate gần 0; không có đặc trưng thời gian |
| Chạy thẳng | Yaw-rate gần 0; phương pháp này không đo được τ đáng tin cậy |
| Quay đều | Khác 0 nhưng gần hằng; dịch thời gian vẫn cho tín hiệu tương tự, nhiễu không phải kích thích hữu ích |
| Thay đổi yaw-rate | Bắt đầu quay, tăng/giảm tốc, đổi chiều tạo đặc trưng để xác định lag |

Trong log, S3 gần quay đều 90 deg/s. Tập chung bị cắt trước phần giảm tốc cuối, nên đoạn bắt đầu quay mang phần lớn thông tin. Tìm miền giả định có một sự kiện bắt đầu quay tương ứng gần S3; chưa đánh giá trên chuyển động tuần hoàn/nhiều lần quay hoặc log khác.

`synthetic_tests.passed = true`: khôi phục độ trễ +137 ms, −83 ms, 0 ms trong sai số số học; qua kiểm thử modulo π, unwrap yaw odometry, xuyên suốt điểm tường tổng hợp → PCA → τ, từ chối phương sai bằng 0/thiếu mẫu/ngoại suy, phát hiện đỉnh biên và nhiều đỉnh. Kiểm thử tổng hợp không chứng minh sai số thực tế trên log cá nhân bằng sai số số học đó.

### 2.6. Lệnh tái lập ST2

Lệnh đã thực thi trong ST-FINAL, từ gốc repository với dữ liệu cá nhân đã có:

```bash
.venv/bin/python -B stretch/xcorr_offset.py \
  --submission \
  --compare-cp5 results/cp5_time.json
```

Bỏ `--compare-cp5` để không đọc tham chiếu CP5. Để chạy thử nghiệm ngoài bộ nộp, thay `--submission` bằng `--output /tmp/<thư_mục_mới>`. Chạy lại cùng chế độ/thư mục sẽ ghi đè các artifacts Stretch tương ứng; không ghi đè phần bắt buộc.

## 3. ST3 — Calibration Coverage

### 3.1. Mục tiêu và thuật toán

So sánh RMS tái chiếu và sai số tiêu cự khi bàn cờ tập trung giữa ảnh (A) với phân bố trên nhiều vùng ảnh (B). Không giả định B phải thắng; ground truth ở đây là camera/pose do chính mô phỏng định nghĩa, không phải ground truth ẩn của lab.

Mô hình: pixel vuông `fx = fy = f`, skew = 0, tâm ảnh `(cx,cy)`, radial một hệ số `(xd,yd) = (x,y)(1+k1*r²)`. Các tham số chung được ước lượng là f, cx, cy và k1 ở chế độ radial; pinhole cố định k1 = 0. Mỗi ảnh có rotation vector và translation riêng.

Pipeline: chuẩn hóa góc bàn cờ và góc ảnh → DLT/SVD từng homography → khởi tạo theo ràng buộc Zhang với pixel vuông/skew 0 → khôi phục pose và đưa rotation về trực giao bằng SVD → LM tối thiểu hóa residual pixel chung. Phép giải Schur tách block nội tại và pose; Jacobian sai phân trung tâm. Tối ưu log(f) bảo đảm f dương; loại projection có độ sâu không dương hoặc radial scale không hợp lệ.

Khởi tạo bỏ qua distortion rồi tối ưu k1 cùng các tham số khác. Nếu nghiệm IAC phi vật lý, mã có fallback chỉ phụ thuộc kích thước ảnh: f = 0,8×width, tâm ở giữa ảnh. Thiếu đa dạng hướng hoặc homography suy biến được báo thất bại. Estimator chỉ nhận tọa độ bàn cờ, các quan sát pixel, kích thước ảnh, cờ ước lượng k1 và ngân sách vòng lặp; không nhận nội tại/pose thật hoặc seed.

### 3.2. Cấu hình công bố trước và ghép cặp

Nguồn: `config` trong JSON ST3 và `experiment_config.json`, được ghi trước validation/thực nghiệm đầy đủ.

| Thành phần | Cấu hình |
|---|---|
| Camera | 1280×960; f thật = 800 px; cx = 640 px; cy = 480 px |
| Bàn cờ | 9×6 góc trong; 54 góc/ảnh; ô 0,03 m; tọa độ quanh tâm trên Z = 0 |
| Mỗi trường hợp | 12 ảnh, 648 góc; mọi góc sạch/nhiễu đều trong ảnh và trước camera |
| Rotation mô phỏng | Thành phần rotation vector x/y uniform −25…25°, z uniform −15…15°; không diễn giải là Euler độc lập |
| Độ sâu | tz uniform 1,1–1,5 m, dùng chung trong từng cặp |
| A | Tâm đích chưa méo quanh (0,5; 0,5), jitter mỗi trục ±0,035 kích thước ảnh |
| B | Lưới 4×3 tâm đích chưa méo: x = 0,14/0,38/0,62/0,86; y = 0,18/0,50/0,82 |
| Noise | Gaussian iid, σ = 0,3 px mỗi tọa độ; cùng mảng 12×54×2 cho A/B tương ứng |
| Radial chính | k1 thật = −0,15, estimator ước lượng k1 |
| Pinhole đối chứng | k1 thật = 0, estimator cố định k1 = 0 |
| LM | Tối đa 400 vòng; tolerance cost tương đối 1e−10 và bước 1e−7; sai phân 1e−6; có tiêu chí gradient/stationary trong mã |
| RNG | SeedSequence, default_rng/PCG64; tách stream geometry/noise; seed gốc 21, 30 seed con cố định |

A/B dùng cùng camera thật, rotation, tz, số góc và noise; chỉ tx/ty khác nhau. Mã kiểm tra visibility thay vì cắt góc, không thay seed khi có kết quả kém. Các lượng rotation-vector và tz thực tế, hash noise và pose mô phỏng được lưu từng lần trong JSON. Di chuyển bàn cờ nghiêng và distortion làm footprint pixel thay đổi tự nhiên; kích thước chiếu được đo và báo cáo, không khẳng định đã giữ bằng nhau.

Danh sách seed thực nghiệm đã lưu:

```text
2605417566, 3982638140, 355228619, 2518277745, 3137098381, 3628982250, 4060220043, 2178133550, 2406933280, 2068238772, 2938032409, 484598545, 1461391749, 179279403, 4012387288, 1769573876, 643643306, 1630944344, 1118050887, 3344781697, 2509134682, 1694014907, 1953332988, 3681399457, 3716997897, 2281486545, 2816810535, 163986079, 3767651058, 1958822672
```

Smoke test ban đầu ở giới hạn 100 vòng có một ca radial B chưa hội tụ; giữ tại đường dẫn thử nghiệm ngoài repo `/tmp/day21_st3/smoke/`. Cùng dữ liệu đó hội tụ ở vòng 128 khi kiểm tra ngân sách lớn hơn. Sau đó dùng chung 400 vòng cho A/B và hai chế độ, smoke lại trước lượt 30 seed. Không thay seed, noise hoặc distortion nhằm tạo kết quả có lợi cho B.

### 3.3. Định nghĩa số đo và kết quả 30 seed

RMS = sqrt(mean(||uv_observed − uv_predicted||²)), tính khoảng cách **2D** trên mọi góc của các ảnh calibration, đơn vị px. Δf = f_estimated − 800 px; sai số tuyệt đối = abs(Δf); sai số tương đối = 100×abs(Δf)/800. Không đánh đồng RMS từng tọa độ với RMS khoảng cách 2D.

Bảng lấy từ `summary.<mode>.cases.<case>.all_finite_runs`. Mỗi ô là **median [IQR = Q75−Q25]**; 30 nghiệm hữu hạn mỗi hàng, gồm cả nghiệm chưa hội tụ. Đây là thống kê sai số từng lần, không phải lấy abs(median(f)−800).

| Chế độ / Nhóm | RMS (px) | f ước lượng (px) | Sai số f tuyệt đối (px) | Sai số f tương đối (%) | Hội tụ / thất bại |
|---|---:|---:|---:|---:|---:|
| radial A | 0,411867 [0,010124] | 796,471274 [16,283318] | 9,836178 [8,183975] | 1,229522 [1,022997] | 30/30 (100,00%); 0 thất bại |
| radial B | 0,412065 [0,010586] | 796,156926 [22,723551] | 11,864272 [11,623424] | 1,483034 [1,452928] | 29/30 (96,67%); 1 thất bại |
| pinhole A | 0,412128 [0,009587] | 795,629874 [14,225691] | 8,821981 [8,808645] | 1,102748 [1,101081] | 30/30 (100,00%); 0 thất bại |
| pinhole B | 0,412364 [0,008917] | 797,770671 [20,776851] | 10,875862 [11,093999] | 1,359483 [1,386750] | 30/30 (100,00%); 0 thất bại |

Tổng 120 lần calibration: 119 hội tụ, một lần đạt giới hạn vòng lặp. Không loại lần này khỏi thống kê mọi nghiệm hữu hạn. JSON cũng lưu riêng `converged_only`.

Chênh lệch **B−A theo cùng seed**, không phải hiệu hai median riêng:

| Chế độ | ΔRMS (px), median [IQR] | Δ sai số f tuyệt đối (px), median [IQR] | Δ sai số f tương đối (điểm %), median [IQR] | B có sai số f thấp hơn |
|---|---:|---:|---:|---:|
| radial | -0,000041 [0,000897] | 4,335971 [10,211920] | 0,541996 [1,276490] | 11/30 |
| pinhole | 0,000211 [0,000838] | 3,230642 [11,775004] | 0,403830 [1,471876] | 13/30 |

Đối chiếu độ phủ: mỗi giá trị là median qua 30 seed; kích thước W/H là median qua seed của median bounding-box bàn cờ mỗi ảnh. Bounding box toàn bộ góc không phải diện tích thật được góc phủ kín.

| Chế độ / Nhóm | Bounding box / diện tích ảnh (%) | Ô lưới 8×6 có góc (%) | W bàn cờ chiếu (px) | H bàn cờ chiếu (px) |
|---|---:|---:|---:|---:|
| radial A | 3,286652 | 8,333333 | 151,147198 | 106,569774 |
| radial B | 59,313484 | 91,666667 | 141,540936 | 100,873682 |
| pinhole A | 3,307556 | 8,333333 | 151,468379 | 106,811072 |
| pinhole B | 67,481737 | 100,000000 | 157,726578 | 108,947147 |

Trong 29 cặp radial cùng hội tụ, tính lại trực tiếp từ kết quả từng lần trong JSON (không chạy lại calibration), median chênh lệch sai số f B−A = **+3,466612 px**. Với riêng 29 nghiệm radial B hội tụ, median RMS = 0,410789 px, median sai số f = 11,632466 px. Việc bỏ ca chưa hội tụ khỏi phép đối chiếu theo cặp không đảo kết luận mô tả.

### 3.4. Chưa hội tụ, RMS thấp và kết luận

Ca radial B seed `355228619` có `status = max_iterations`, 400 vòng; f = 730,298992 px, sai số tuyệt đối 69,701008 px và RMS = 0,415262 px. Số đo hữu hạn vẫn được giữ cùng trạng thái không hội tụ, không coi là calibration thành công. Khởi tạo homography bỏ qua distortion và sự tương quan giữa f/k1/pose có thể làm LM tiến chậm; chưa có bằng chứng để quy toàn bộ lỗi cho độ phủ. Không tăng ngân sách riêng cho ca này trong kết quả cuối.

Ngay cả ca đã hội tụ cũng có thể sai f: radial B seed `2068238772` có RMS = 0,413341 px, f = 855,717333 px, sai số f = 55,717333 px (6,964667%). RMS là khả năng khớp các góc nhiễu trong tập calibration; nội tại và pose có thể bù trừ nhau. Hội tụ chỉ xác nhận tiêu chí tối ưu của mã, không bảo đảm cực tiểu toàn cục hay tham số thật.

Hình coverage cho thấy A tập trung giữa ảnh và B trên lưới 4×3; hình RMS–sai số f có những điểm RMS gần nhau nhưng sai số f khác lớn, cùng dấu x cho ca không hội tụ. Boxplot có toàn bộ nghiệm hữu hạn, không giấu ca thất bại.

**Thực nghiệm chưa chứng minh B tốt hơn A về sai số f.** B có độ phủ lớn hơn nhưng sai số f trung vị và độ phân tán cao hơn trong cả hai chế độ với thiết kế này. Các chênh lệch theo cặp có Q25 âm và Q75 dương, nên không tuyên bố khác biệt có ý nghĩa thống kê hoặc quy luật tổng quát. Độ phủ rộng không thay thế điều kiện quan sát tốt, độ đa dạng pose và tối ưu ổn định.

### 3.5. Validation, tái lập và hạn chế

`validation.passed = true`: projection đúng ví dụ; DLT chuẩn hóa khôi phục homography kể cả bốn điểm; bốn ca calibration không nhiễu hội tụ với RMS lớn nhất khoảng 1,080061e−10 px; nhận biết suy biến và báo `max_iterations` khi ngân sách bằng 0. API không nhận ground truth, estimator/initializer không truy cập CONFIG; thay nội tại thật toàn cục rồi fit cùng quan sát không làm đổi nghiệm. Tái sinh cùng seed cho dữ liệu giống hệt; chạy lại calibration kiểm thử cho camera, pose và RMS giống hệt trong cùng môi trường. Đây là bằng chứng kiểm thử do Codex thực thi ở ST3-B, không phải tuyên bố học viên đã tự kiểm chứng.

Lệnh đã thực thi lại đầy đủ trong ST-FINAL, từ gốc repository:

```bash
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 \
.venv/bin/python -B stretch/calib_coverage.py \
  --submission --seed 21 --trials 30
```

Smoke thử nghiệm: thay `--submission` bằng `--output /tmp/<thư_mục_mới>` và thêm `--smoke`. Bộ nộp được sinh bằng lượt đầy đủ, không dùng `--smoke`. Chạy lại cùng đầu ra sẽ ghi đè artifacts. Môi trường ghi trong JSON: Python 3.12.3, NumPy 2.4.6, OPENBLAS_NUM_THREADS = OMP_NUM_THREADS = 1. Cùng cấu hình/seed/môi trường cho phép tái lập số đo; thời gian thực thi không phải giá trị cần giống từng bit. Lượt thử nghiệm cũ mất 205,330774 s; lượt submission ST-FINAL mất 104,409919 s, gồm validation và sinh hình. Khác biệt thời gian thực thi không được coi là thay đổi số đo.

Giới hạn: chỉ mô phỏng tọa độ góc, không render/phát hiện góc trên ảnh; không blur, outlier, rolling shutter hay mất góc. Bộ sinh và estimator dùng cùng mô hình radial nên chưa đo sai mô hình. Ghép cặp rotation/tz không loại được mọi thay đổi phối cảnh và kích thước pixel khi dịch ngang. Chỉ 30 seed, có một ca tối ưu chưa hội tụ, không có kiểm chứng ảnh thực hoặc tập kiểm chứng độc lập. Không dùng kết quả này để khẳng định calibration trên robot thật sẽ có cùng sai số.

## 4. Đối chiếu nguồn số và kiểm tra hồ sơ

| Nội dung báo cáo | Trường/nguồn đối chiếu |
|---|---|
| ST2 τ/NCC/miền/số khoảng | JSON ST2: `primary` |
| ST2 độ nhạy/RMS tường S3 | JSON ST2: `sensitivity` |
| ST2 so CP5, độc lập camera | JSON ST2: `cp5_comparison`, các cờ `*_used*`, source `main` |
| ST2 kiểm thử | JSON ST2: `synthetic_tests`; source `self_tests` |
| ST3 thiết kế và seed | JSON ST3: `config`; source `CONFIG`, `simulate` |
| ST3 thống kê/bảng độ phủ | JSON ST3: `summary` |
| ST3 thất bại/ví dụ/cặp cùng hội tụ | JSON ST3: `trials` |
| ST3 validation/tái lập | JSON ST3: `validation`, `reproducibility` |

Số trong bảng được làm tròn từ JSON; IQR giữ đúng nghĩa Q75−Q25. ST-FINAL chạy lại estimator/simulation, self-tests/validation và sinh hình bằng script; sau đó đọc và so sánh toàn bộ kết quả với các bản thử nghiệm cũ, không chỉnh sửa số liệu.

Lệnh nghiệm thu đã chạy bằng Python trong `.venv`, từ gốc repository:

```bash
.venv/bin/python -B -m pytest -q -m stretch tests/stretch/test_stretch_outputs.py
.venv/bin/python -B evaluate.py --out /tmp/day21_st_final_baseline_20261207/score_public_ST_FINAL.json
.venv/bin/python -B run.py submit-check
sha256sum --check /tmp/day21_st_final_baseline_20261207/required_artifacts.sha256
sha256sum --check --quiet FROZEN.sha256
git diff --check
git status -sb
```

Dùng `--out` có sẵn của evaluator vì lệnh mặc định sẽ ghi đè `results/score_public.json` (một trong 15 tệp baseline, có commit và thời gian chạy cũ). Việc đổi đích lưu kết quả không đổi tiêu chí chấm và giữ nguyên 15/15 hash; không chỉnh sửa thủ công score cũ hoặc score mới.

Đối chiếu ST2: mọi trường ngoài metadata trạng thái/đường hình khớp chính xác; τ = 110,06291375940874 ms, NCC = 0,9990104920523981, 41 khoảng. Toàn bộ sensitivity, synthetic tests và nghiệm độc lập khớp; hai hình giống từng byte.

Đối chiếu ST3: 22.819 giá trị số ngoài thời gian chạy được kiểm với dung sai tuyệt đối/tương đối 1e−10; chênh tuyệt đối lớn nhất thực tế bằng 0. Từng trial (bỏ `elapsed_s`), toàn bộ thống kê A/B, validation, cấu hình/seed và hash dữ liệu mô phỏng khớp chính xác. Vẫn 120 calibration, 119 hội tụ; ca duy nhất chưa hội tụ là radial B seed `355228619`, `max_iterations`. Config và ba hình giống từng byte. Khác biệt chỉ ở metadata trạng thái, mô tả quy trình, đường hình/lệnh, hash source và thời gian thực thi.

Review implementation so với bản trước ST-FINAL: chỉ `main` và docstring thay đổi; tất cả hàm tính toán, các khai báo cấp module (gồm CONFIG) và chuỗi tính toán trong `main` trước khi lập report giữ nguyên theo đối chiếu AST. Diff chỉ bổ sung CLI, chọn/kiểm soát đích ghi, đích cache và metadata. Bốn kiểm tra CLI từ chối `--output results` và tổ hợp `--submission --output ...` đều trả mã 2 đúng dự kiến. Không đổi thuật toán, seed, optimizer hoặc tiêu chí.

Kết quả nghiệm thu cuối được ghi ở mục 4.2. Test định dạng chỉ kiểm JSON là dictionary không rỗng, không chấm thuật toán hoặc điểm thưởng. Ở ST2-B/ST3-B trước đây có 3 SKIPPED vì thiếu JSON chính thức; đây là kết quả lịch sử, không phải kết quả nghiệm thu mới.

### 4.1. Dấu vân tay bằng chứng thử nghiệm trước ST-FINAL

SHA-256 dưới đây nhận diện mã trước khi bổ sung `--submission` và artifacts thử nghiệm cũ; không phải hash source hiện tại. Mọi đường dẫn `/tmp` trong bảng là thử nghiệm ngoài repository. Hash artifacts mới được liệt kê riêng ở mục 4.2.

| Tệp | SHA-256 |
|---|---|
| `stretch/xcorr_offset.py` | `215fcd7bbcacd21450ce8a70d89d54bc1b22120f1e7e134d0a07b4f9b13b05d7` |
| `stretch/calib_coverage.py` | `ff2a463a4dea61f77e87ce68692eb501cfd0b67c7a9354101b1c43db4faa5db1` |
| `/tmp/day21_st2/stretch_ST2.json` | `5b3bf1f743e2a4a38d8ee6a7df0362c3608991d0c446ec463b5f91cc7bcc9cdf` |
| `/tmp/day21_st2/independent_result.json` | `cc3f170627c0ad37c9d97b85ce6961094af5785274de73b0bcbfc257da676e77` |
| `/tmp/day21_st2/yaw_rate_alignment.png` | `b88b00eff34e7b86864a87c2859aa43daeb228cde16d0f83ac7a201029265f1d` |
| `/tmp/day21_st2/normalized_cross_correlation.png` | `865e0942b7ba082679f8f3791043f6d33fccf3cd5c44c8feb098dad38339ac96` |
| `/tmp/day21_st3/experiment_config.json` | `b58a4b7a8a7661c569a778a7c14acd63a61ceb29b3ba4dc576effc4f6bf20494` |
| `/tmp/day21_st3/stretch_ST3.json` | `7fcd70ab7eed750cd8a904d8e95f0e12faa24aff67033c137ca244739dc35c2d` |
| `/tmp/day21_st3/coverage_AB.png` | `9244df1a5cf2974f780dd0e738219f414c57f8c3e80e721ed90c19161a369bb5` |
| `/tmp/day21_st3/rms_vs_f_error.png` | `b79b4d5460263ea3a9fec7b806fc721518e509bace737eb673562c843b0f1111` |
| `/tmp/day21_st3/f_error_distribution.png` | `e6130576008f138ca93b1d2622f9048aeb19a7c642cba7b9503a7f7b8076348a` |

### 4.2. Nghiệm thu ST-FINAL

ST-FINAL đã tạo bộ JSON/hình dùng để nộp và hoàn tất đối chiếu số liệu. Quy trình sinh trực tiếp vẫn là cách diễn giải chưa được giảng viên xác nhận, không phải ngoại lệ chính thức. Chưa có bằng chứng người học tự chạy hoặc kiểm chứng độc lập ST2/ST3; mọi thao tác ST-FINAL mô tả ở đây do Codex thực thi.

| Hạng mục | Kết quả ST-FINAL |
|---|---|
| Hash artifacts bắt buộc | 15/15 khớp baseline, gồm score_public cũ và preflight |
| Frozen integrity | PASS, 43/43 tệp theo FROZEN.sha256 |
| Test định dạng Stretch | 2 PASS: ST2, ST3; 1 SKIPPED: ST1 không thực hiện |
| Điểm D công khai mới | 70/70, không phải điểm chính thức; kết quả mới lưu ngoài repo bằng --out |
| Submit-check | SẴN SÀNG NỘP; chỉ kiểm hồ sơ, không chấm thưởng |
| git diff --check | PASS |
| REPORT.md | SHA-256 không đổi so với baseline |
| Git | main...origin/main; hai script và REFLECTION đã modified từ trước; nay thêm artifacts Stretch và cập nhật hồ sơ; chưa commit/push |

Verdict: hoàn tất sinh, đối chiếu và nghiệm thu kỹ thuật bộ hồ sơ ST2/ST3 theo cách diễn giải người học đã chọn. Chưa xác nhận tính được chấp nhận của quy trình sinh trực tiếp theo quy định; cần giảng viên chấm tay và làm rõ điểm chưa thống nhất. Không tuyên bố đã đạt +8 điểm.

SHA-256 của source hiện tại và artifacts dùng để nộp (JSON/hình đều do script sinh, bảng hash được tính từ tệp):

| Tệp | SHA-256 |
|---|---|
| `stretch/xcorr_offset.py` | `02e474daaac9b20bd9b80b27d0f9768bc1beeca0b633a7f9d2db8f47049b20e8` |
| `stretch/calib_coverage.py` | `e7dd2d3d3cb5bee0881c5c285fa574bc19d020156d2ee2337c1c5d69d9960a14` |
| `results/stretch_ST2.json` | `6a9342441b50a49a86009ac3ffc4182700959083197d5b53975aadb2c256f6b7` |
| `results/stretch_ST2/independent_result.json` | `cc3f170627c0ad37c9d97b85ce6961094af5785274de73b0bcbfc257da676e77` |
| `results/stretch_ST2/normalized_cross_correlation.png` | `865e0942b7ba082679f8f3791043f6d33fccf3cd5c44c8feb098dad38339ac96` |
| `results/stretch_ST2/yaw_rate_alignment.png` | `b88b00eff34e7b86864a87c2859aa43daeb228cde16d0f83ac7a201029265f1d` |
| `results/stretch_ST3.json` | `c0246336b3fa606e4facfe2293ec5868f0d035493ba4103e5f264e2bc7801c6c` |
| `results/stretch_ST3/coverage_AB.png` | `9244df1a5cf2974f780dd0e738219f414c57f8c3e80e721ed90c19161a369bb5` |
| `results/stretch_ST3/experiment_config.json` | `b58a4b7a8a7661c569a778a7c14acd63a61ceb29b3ba4dc576effc4f6bf20494` |
| `results/stretch_ST3/f_error_distribution.png` | `e6130576008f138ca93b1d2622f9048aeb19a7c642cba7b9503a7f7b8076348a` |
| `results/stretch_ST3/rms_vs_f_error.png` | `b79b4d5460263ea3a9fec7b806fc721518e509bace737eb673562c843b0f1111` |
| `results/stretch_ST3/trials_checkpoint.json` | `ba30f2793ac4df9879d839d4949f49cbf11f4c208a1d38e96d9bb79f61042646` |
