# Tự đánh giá (Reflection)

## Dùng AI

| Công cụ | Dùng cho việc gì | Chỗ AI gợi ý sai và cách bạn phát hiện |
|---|---|---|
| ChatGPT | Hỗ trợ giải thích thuật toán CP1 và quan hệ giữa bias gia tốc, sai số vận tốc bt và sai số vị trí ½bt²; hỗ trợ tổng hợp số liệu CP1 và soạn mục 2 từ JSON. | Chưa ghi nhận gợi ý sai trong phần công việc CP1 đã thực hiện; không có lỗi AI cụ thể để mô tả. |
| Codex CLI | Đọc docstring và hợp đồng repository; triển khai bốn TODO CP1 trong `starter/sensors.py`; chạy sáu unit test, `check CP1`, `run.py all`; đọc JSON, mở hình drift và cập nhật báo cáo CP1 cùng nhật ký này. | Chưa ghi nhận gợi ý sai trong phần triển khai CP1. `run.py all` trả mã 1 vì CP2–CP5 chưa làm; cảnh báo cache Matplotlib không ngăn sinh hình CP1. |
| Codex CLI | Đọc yêu cầu CP2 trong `CHECKPOINTS.md`, `GUIDE.md`, `docs/CONTRACTS.md` và `starter/camera.py`; triển khai năm TODO `project`, `backproject`, `ray`, `depth_from_ground`, `reprojection_rmse`; chạy test trước khi sửa B1, lưu bằng chứng, phân tích và sửa `normalize`; chạy lại tám test CP2, `check CP2`, regression `check CP1` và `run.py all`; kiểm tra JSON CP2, frozen files và cập nhật dòng B1 cùng nhật ký AI. | Chưa ghi nhận gợi ý sai trong phần công việc CP2 đã thực hiện. B1 là lỗi cài sẵn của repository: cx và cy bị hoán đổi, được phát hiện bằng `test_normalize_b1`; trước sửa có 5 test đạt, 3 test lỗi (`test_normalize_b1`, `test_backproject_roundtrip`, `test_ray_slide21`). Sau sửa cả 8 test CP2 đạt. |
| Codex CLI | Đọc yêu cầu CP3 trong `CHECKPOINTS.md`, `GUIDE.md`, `docs/CONTRACTS.md`, `docs/FRAMES.md` và `starter/frames.py`; triển khai bốn TODO `make_T`, `rot_z`, `inv_T`, `lidar_to_camera_T`; chạy tám test trước khi sửa B2–B3, phân tích bằng chứng rồi sửa `chain` và `R_B_from_C`; chạy `check CP3`, regression CP1–CP2 và `run.py all`; kiểm tra sản phẩm CP3, frozen files, hash dữ liệu cá nhân; cập nhật hai dòng B2–B3 và nhật ký AI. | Chưa ghi nhận gợi ý sai trong phần công việc CP3 đã thực hiện. B2 và B3 là lỗi cài sẵn của repository: thứ tự nhân ma trận bị đảo và dấu y_B bị sai. Trước sửa: 4 passed, 4 failed; sau sửa: 8/8 test CP3 PASS; regression CP1–CP2: 14/14 PASS. |
| Codex CLI | Đọc yêu cầu CP4 trong `CHECKPOINTS.md`, `GUIDE.md`, `docs/CONTRACTS.md`, `docs/FRAMES.md` và `starter/extrinsics.py`; triển khai ba TODO `pole_residuals`, `classify_offset`, `refine_extrinsics`; fit du = a + b/Z rồi quét lưới thô/mịn 31×31 để hiệu chỉnh T_B_L, giữ cố định T_B_C; chạy năm test CP4, `check CP4`, regression CP1–CP3 và `run.py all`; đọc hai JSON, mở hình CP4, kiểm tra calibration, hash và cập nhật phần CP4 của báo cáo cùng nhật ký AI. | Chưa ghi nhận gợi ý sai về thuật toán hoặc kết quả CP4. Khi cập nhật báo cáo, một lệnh áp dụng bản vá bị từ chối vì không khớp dòng ngữ cảnh; Codex kiểm tra lại nội dung rồi áp dụng bản vá đúng. `run.py all` trả mã 1 do CP5 chưa triển khai; không sửa CP5. |
| Codex CLI | Đối chiếu yêu cầu CP5 trong README, CHECKPOINTS, GUIDE, docs/CONTRACTS, RUBRIC, SUBMISSION và quy định AI; đọc hai JSON CP5, run_status, mở hai hình; kiểm tra mã B4 hiện tại và diff; tái hiện riêng test B4 bằng hàm lỗi từ Git trong bộ nhớ; chạy lại 7 test CP5 để xác nhận; kiểm tra hash và chỉ bổ sung nội dung CP5 vào REPORT.md cùng nhật ký này. | Chưa ghi nhận gợi ý sai về CP5 trong lần cập nhật báo cáo này. Lần đọc đầu tìm grid_ms ở cấp gốc JSON gây KeyError; đọc lại cấu trúc và lấy đúng curves.grid_ms trước khi tính bảng. B4 là lỗi cài sẵn của repo, không phải gợi ý sai của AI. |
| Codex CLI | CP6-A: phân tích yêu cầu chính thức của CP6/Stretch, không sửa file. CP6-B: đối chiếu JSON, đơn vị, bốn hình, MSHV và hash artifacts hiện có; soạn đối chiếu sáu dự đoán và giới hạn mô phỏng; rà soát tám mục báo cáo theo J1–J5; bổ sung khai báo AI. Không chạy lại pipeline hoặc tests, không triển khai Stretch. | Phát hiện khi rà soát rằng bảng chẩn đoán viết “B4 còn dùng nhầm” có thể khiến người đọc hiểu lỗi vẫn tồn tại trong số đo hiện tại; sửa rõ B4 đã được xử lý trước khi sinh artifacts. Công việc đọc số liệu, mở hình và đối chiếu hash trong CP6-B do Codex thực hiện, không được tính là học viên tự kiểm chứng. |

Bằng chứng kiểm tra đã có trong phiên làm việc do Codex thực thi: `python -m pytest tests/test_cp1_sensors.py -v` đạt 6/6 test; `python run.py check CP1` báo `CP1: ĐẠT`; `python run.py all` báo CP1 đạt và sinh `results/cp1_sensors.json`, `results/fig_cp1_drift.png`. Codex đã đọc JSON và mở hình để kiểm tra sản phẩm. Nhật ký này không khẳng định học viên đã tự chạy lại lệnh hoặc tự kiểm chứng độc lập; chưa có ghi nhận việc đó trong phiên làm việc.

Bằng chứng CP2 do Codex thực thi: log trước sửa B1 lưu tại `/tmp/day21_cp2_before_b1_fix.log` ghi thông báo “normalize sai với ảnh 1280×720: kiểm lại cx, cy lấy từ đâu trong K (lỗi cài sẵn B1)”, Actual `[0.45, -0.3]`, Expected `[0.1, 0.05]`. Sau sửa, `python -m pytest -v -p no:cacheprovider tests/test_cp2_camera.py` đạt 8/8 test; `python run.py check CP2` báo `CP2: ĐẠT`; regression `python run.py check CP1` đạt 6/6 test. `python run.py all` báo CP1 và CP2 đạt, sinh `results/cp2_camera.json`, trả mã 1 vì CP3–CP5 chưa làm. Codex đã đọc JSON CP2, kiểm tra 43/43 frozen files nguyên vẹn và đối chiếu hash dữ liệu cá nhân không đổi; không đọc nội dung fixture để tìm đáp án. Nhật ký CP2 này cũng không khẳng định học viên đã tự chạy lại lệnh hoặc kiểm chứng độc lập.

Bằng chứng CP3 do Codex thực thi trong phiên làm việc: `python -m pytest -q -p no:cacheprovider -rfE tests/test_cp3_frames.py` trước sửa B2–B3 ghi nhận bốn test thất bại: `test_chain_order_b2`, `test_R_B_from_C_slide29_b3`, `test_lidar_to_camera_slide36`, `test_lidar_to_camera_random`. B2 cho tịnh tiến `(1, 2, 0)` thay vì `(-1, 0, 0)`; B3 cho `(10, 1, -0.5)` thay vì `(10, -1, -0.5)`. Thông báo test và cách sửa ghi tại mục 5 của báo cáo. Sau sửa, `python run.py check CP3` đạt 8/8 test; `python -m pytest -q -p no:cacheprovider -rfE tests/test_cp1_sensors.py tests/test_cp2_camera.py` đạt 14/14 test. `python run.py all` báo CP1–CP3 đạt, sinh `results/cp3_frames.json` và trả mã 1 vì CP4–CP5 còn TODO. Codex đã đọc JSON CP3, đối chiếu các ví dụ slide 29, 32, 34, 36, kiểm tra frozen files nguyên vẹn, hash dữ liệu cá nhân hợp lệ và hash mã nguồn khớp kết quả; không đọc trực tiếp nội dung fixture để tìm đáp án. Nhật ký CP3 này không khẳng định học viên đã tự chạy lại lệnh hoặc kiểm chứng độc lập; chưa có ghi nhận việc đó trong phiên làm việc.

Bằng chứng CP4 do Codex thực thi trong phiên làm việc: `python -m pytest -v -p no:cacheprovider tests/test_cp4_extrinsics.py` đạt 5/5 test (`test_classify_rotation_vs_translation`, `test_pole_residuals_static_p1`, `test_classify_on_p1`, `test_refine_extrinsics[P1]`, `test_refine_extrinsics[P2]`); `python run.py check CP4` báo `CP4: ĐẠT`. Regression `check CP1`, `check CP2`, `check CP3` đạt lần lượt 6/6, 8/8, 8/8 test. `python run.py all` báo CP1–CP4 đạt, sinh ba sản phẩm CP4 và trả mã 1 vì `TODO CP5: estimate_tau`. JSON ghi nhận `both`, θ sau tối ưu = −1.0926679603°, d = −0.0485543575 m, RMSE trước/sau = 18.7043708755 / 0.0645141547 px. Codex đã tính lại residual từ calibration đã lưu, thu được cùng RMSE sau; đối chiếu T_B_C không đổi tuyệt đối, chỉ T_B_L đổi đúng công thức contract; kiểm tra 43/43 frozen files nguyên vẹn và hash dữ liệu cá nhân, báo cáo, mã CP1–CP3 không đổi ở bước triển khai. Không đọc trực tiếp nội dung fixture hoặc dùng ground truth ẩn để tìm đáp án; chưa có kết quả chấm chính thức để kết luận sai số θ/d so với ground truth ẩn. Lần cập nhật báo cáo này chỉ sửa phần CP4 và nhật ký AI, giữ nguyên dự đoán, nội dung CP1–CP3, B1–B3, các ô kết quả CP5 và mục đối chiếu dự đoán CP6. Nhật ký CP4 không khẳng định học viên đã tự chạy lại lệnh hoặc kiểm chứng độc lập; chưa có ghi nhận việc đó trong phiên làm việc.

Bằng chứng CP5 được Codex kiểm chứng trong lần cập nhật này: `python -m pytest -v -p no:cacheprovider tests/test_cp5_timing.py` đạt 7/7 test. Không có log lịch sử B4 trước sửa được lưu trong bằng chứng tìm thấy; Codex trích riêng hàm `camera_time` từ `git show HEAD:starter/timing.py` và thay tạm trong bộ nhớ khi chạy `test_camera_time_b4`: FAILED với Actual `[1.03, 2.03]`, Expected `[1.0, 2.0]`, thông báo “ghép theo thời điểm đo, không theo lúc nhận (lỗi cài sẵn B4)”. Mã hiện tại dùng `t_meas` và test đó PASS. Không sửa source code hay artifacts để tái hiện. Số liệu đối chiếu: τ sau/trước sửa calib = 109.75 / 124.5 ms, chênh +14.75 ms; độ dịch S1/S2 khi τ = 0 là 0.164853228 / 0.081443736 m, tỉ số 2.024136; deskew S3 trên 32 vòng quét giảm RMS trung vị 0.139961173 → 0.016693818 m. Hash mã nguồn và toàn bộ artifacts khớp `run_status.json`, MSHV khớp `MSHV.txt`; CP1–CP5 đều `ok`. Codex chỉ chạy lại test CP5, không chạy lại pipeline, evaluate hay submit-check; không triển khai CP6/stretch. Nhật ký chỉ mô tả công việc có bằng chứng trong lần cập nhật này, không khẳng định học viên đã tự kiểm chứng độc lập hoặc đã đạt chấm ẩn.

## Kết quả tôi tự kiểm chứng

Tôi trực tiếp chạy Python trong terminal WSL, không thông qua Codex, đọc `results/cp5_deskew.json` và tính lại mức giảm wall RMS. Artifact ghi nhận đoạn S3 với 32 vòng quét; số RMS trước/sau là trung vị trên các vòng quét, không phải RMS gộp mọi điểm. Tôi tính mức giảm bằng `(RMS_trước − RMS_sau) / RMS_trước × 100%` và hệ số cải thiện bằng `RMS_trước / RMS_sau`.

Kết quả terminal thực tế:

```text
===== MANUAL VERIFICATION =====
Segment: S3
Number of scans: 32
RMS before: 0.139961 m
RMS after:  0.016694 m
Reduction:  88.07%
Improvement: 8.38x
MANUAL CHECK: PASS
```

Đây là kiểm chứng độc lập số liệu và phép tính từ artifact, không phải kiểm chứng lại toàn bộ thuật toán deskew. Tôi chưa xác nhận đã kiểm tra trực quan hình; kết quả này không được dùng để khẳng định việc đó.

Bổ sung khai báo AI cho lần hoàn thiện CP6-B này: Codex dùng thông tin và kết quả terminal do tôi cung cấp để biên tập Reflection, đối chiếu J5 và chạy các lệnh kiểm tra hồ sơ theo yêu cầu. Lần chạy Python tự kiểm chứng ở trên do tôi thực hiện; các kiểm tra hồ sơ do Codex thực hiện được phân biệt riêng. Các khai báo AI và bằng chứng lịch sử ở trên được giữ nguyên theo từng lần làm việc.

## Việc tốn nhiều thời gian nhất

Phần CP5 — đồng bộ thời gian và LiDAR deskew tốn nhiều thời gian nhất vì cần kết hợp nội suy pose, biến đổi giữa các hệ tọa độ và xác định đúng timestamp của từng cảm biến. Đặc biệt, việc phân biệt sai lệch do calibration và sai lệch do time offset đòi hỏi phân tích kết quả trên nhiều trạng thái chuyển động khác nhau.

## Một điều bạn sẽ kiểm tra ngay khi làm với robot thật

Tôi sẽ kiểm tra timestamp của camera, LiDAR và odometry trước tiên, xác định rõ đâu là thời điểm đo và đâu là thời điểm nhận dữ liệu. Sau đó, tôi sẽ kiểm tra robot khi đứng yên và khi chuyển động với các vận tốc khác nhau để phân biệt lỗi calibration với time offset: sai lệch còn tồn tại khi đứng yên gợi ý cần kiểm tra calibration; sai lệch tăng theo vận tốc gợi ý cần kiểm tra đồng bộ thời gian. Tôi sẽ đối chiếu cả hai trạng thái trước khi quyết định sửa calibration hay timestamp.


## Bổ sung khai báo AI — Stretch ST2, ST3 và ST-FINAL

Phần bổ sung này mô tả công việc do Codex thực hiện sau phần bắt buộc; không thay thế hoặc sửa các khai báo lịch sử và phần tự kiểm chứng deskew CP5 ở trên.

| Công cụ | Công việc hỗ trợ trong Stretch | Bằng chứng và giới hạn |
|---|---|---|
| Codex | ST2-A đọc yêu cầu và phân tích timestamp/observability. ST2-B triển khai `stretch/xcorr_offset.py`, fit hướng tường, xử lý modulo π, so yaw-rate trên cùng khoảng dịch thời gian, chạy kiểm thử tổng hợp và thực nghiệm log cá nhân, sinh JSON/hình trong `/tmp/day21_st2/`, khảo sát độ nhạy rồi so CP5 sau khi chốt nghiệm độc lập. | τ ST2 = 110,062914 ms, NCC = 0,999010492 trên 41 khoảng; CP5 = 109,750 ms, chênh +0,312914 ms. Đây là so hai estimator, không phải sai số ground truth. Việc viết mã, chạy kiểm thử, đọc JSON và mở hình đều do Codex thực thi; chưa có ghi nhận học viên tự làm lại các bước này. |
| Codex | ST3-A phân tích calibration coverage. ST3-B triển khai normalized DLT/SVD, khởi tạo calibration phẳng và LM trong `stretch/calib_coverage.py`; công bố cấu hình, chạy validation và smoke, chạy đủ 30 seed A/B ghép cặp cho radial/pinhole, giữ ca chưa hội tụ, sinh JSON và ba hình trong `/tmp/day21_st3/`. | 119/120 calibration hội tụ; radial B có một ca `max_iterations`. B phủ ảnh rộng hơn nhưng thực nghiệm chưa chứng minh B có sai số f thấp hơn A. Codex kiểm tra API không nhận ground truth, cùng seed tái lập số đo và tính công bằng A/B; các kiểm tra này không được ghi nhận là học viên tự kiểm chứng. |
| Codex | ST-FINAL lượt soạn hồ sơ trước đọc lại yêu cầu, hai JSON, năm hình và hai source; tổng hợp `submission/STRETCH.md`, tính lại thống kê từ JSON và bổ sung nhật ký này; kiểm tra diff, frozen files, hash và submit-check. | Không chạy lại thực nghiệm, không sửa source hoặc artifacts. Đường dẫn `/tmp` là bằng chứng thử nghiệm ngoài repo; chưa hoàn tất artifacts Stretch chính thức vì blocker quy định `results/`. Không tự kết luận đã đạt điểm thưởng. |

### Các điều Codex đã tự kiểm tra và điều học viên chưa xác nhận

Kiểm thử do Codex chạy ở ST2-B: độ trễ tổng hợp +137/−83/0 ms, dấu/đơn vị, góc modulo π, unwrap yaw, chuỗi điểm tường → τ, thiếu phương sai/mẫu, ngoại suy, đỉnh biên/nhiều đỉnh. ST3-B có kiểm thử projection/homography, calibration không nhiễu, suy biến/giới hạn vòng lặp, API không nhận ground truth và lặp cùng seed. Test định dạng Stretch của repo ghi nhận 3 SKIPPED vì chưa có JSON Stretch chính thức trong `results/`; không coi đó là PASS thuật toán.

Giới hạn phát hiện trong công việc AI: smoke ST3 với ngân sách 100 vòng không hội tụ ở một ca radial B; Codex kiểm tra cùng dữ liệu với ngân sách lớn hơn, thấy hội tụ ở vòng 128, rồi đặt ngân sách chung 400 vòng cho mọi ca trước thực nghiệm đầy đủ. Đây là hạn chế của ngân sách tối ưu ban đầu, không phải điều học viên tự phát hiện. Thực nghiệm cuối vẫn giữ một ca chưa hội tụ. Không bịa một lỗi AI về thuật toán hoặc trải nghiệm phát hiện lỗi của học viên khi chưa có bằng chứng.

Chưa có bằng chứng người học đã tự chạy, đọc source, mở hình, giải thích từng dòng mã hoặc kiểm chứng độc lập ST2/ST3. Việc yêu cầu Codex thực hiện và đọc phản hồi trong chat không được tính thành tự kiểm chứng. Phần “Kết quả tôi tự kiểm chứng” ở trên chỉ áp dụng cho phép tính deskew CP5 đã có bằng chứng terminal. Nếu sau này học viên thực sự kiểm chứng Stretch, cần ghi rõ lệnh, đầu vào, kết quả và giới hạn của chính lần kiểm chứng đó.

Báo cáo chi tiết và cách tái lập nằm trong [STRETCH.md](STRETCH.md). Không ghi thêm điểm thưởng đã đạt; kết quả chấm tay và việc giảng viên xác nhận quy trình vẫn còn chờ. Trạng thái artifacts đã được cập nhật ở nhật ký tiếp tục ST-FINAL dưới đây.


### Tiếp tục ST-FINAL — chế độ submission và nghiệm thu

Theo yêu cầu rõ ràng của người học, Codex bổ sung `--submission` trong hai script Stretch, giới hạn đích ghi ở JSON ST2/ST3 và tệp phụ tương ứng, giữ chế độ thử nghiệm `/tmp`, cập nhật metadata để ghi rõ quy trình chưa được giảng viên xác nhận. Codex review diff so với bản source lưu trước thay đổi: các hàm tính toán, CONFIG, seed, tham số và chuỗi tính toán trong main giữ nguyên; chỉ CLI, đường dẫn/kiểm soát ghi và metadata thay đổi. Không sửa thuật toán, source core, tests, manifest hoặc REPORT.md; không thêm dependencies.

Codex chạy lại hai thực nghiệm bằng `--submission`: ST2 khớp mọi kết quả ngoài metadata với `/tmp/day21_st2/`; ST3 có 120 calibration, 119 hội tụ, giữ ca radial B seed `355228619` max_iterations. Từng trial và thống kê A/B khớp chính xác ngoài thời gian chạy; năm hình giống từng byte với bản thử nghiệm. Không sửa JSON/hình thủ công. Codex cập nhật `submission/STRETCH.md` với đường dẫn, nguồn gốc, lệnh tái lập và điểm chưa thống nhất giữa RULES/CONTRACTS/STRETCH.

Nghiệm thu do Codex thực thi: test định dạng Stretch 2 passed (ST2/ST3), 1 skipped (ST1); evaluator công khai đạt D = 70/70; submit-check báo sẵn sàng nộp; frozen integrity và git diff --check PASS; 15/15 hash artifacts bắt buộc khớp baseline. Evaluator dùng `--out /tmp/day21_st_final_baseline_20261207/score_public_ST_FINAL.json` để không ghi đè score_public cũ trong 15 tệp baseline. Không commit/push. Diff source so với HEAD còn bao gồm implementation ST2/ST3 đã có trước lượt này, nên review phạm vi sửa cơ chế xuất dựa trên bản source trước ST-FINAL đã lưu riêng.

Đây là công việc do Codex thực hiện, không phải bằng chứng học viên tự chạy hoặc tự kiểm chứng Stretch. Việc người học cho phép chế độ submission không phải sự chấp thuận của giảng viên và không phải ngoại lệ chính thức. Chưa tuyên bố đạt +8 điểm; điểm thưởng chờ chấm tay. Không ghi nhận lỗi thuật toán mới hoặc bịa bằng chứng phát hiện lỗi của người học trong lượt này.
