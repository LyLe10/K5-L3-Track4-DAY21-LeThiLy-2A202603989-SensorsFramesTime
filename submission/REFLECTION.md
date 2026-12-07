# Tự đánh giá (Reflection)

## Dùng AI

| Công cụ | Dùng cho việc gì | Chỗ AI gợi ý sai và cách bạn phát hiện |
|---|---|---|
| ChatGPT | Hỗ trợ giải thích thuật toán CP1 và quan hệ giữa bias gia tốc, sai số vận tốc bt và sai số vị trí ½bt²; hỗ trợ tổng hợp số liệu CP1 và soạn mục 2 từ JSON. | Chưa ghi nhận gợi ý sai trong phần công việc CP1 đã thực hiện; không có lỗi AI cụ thể để mô tả. |
| Codex CLI | Đọc docstring và hợp đồng repository; triển khai bốn TODO CP1 trong `starter/sensors.py`; chạy sáu unit test, `check CP1`, `run.py all`; đọc JSON, mở hình drift và cập nhật báo cáo CP1 cùng nhật ký này. | Chưa ghi nhận gợi ý sai trong phần triển khai CP1. `run.py all` trả mã 1 vì CP2–CP5 chưa làm; cảnh báo cache Matplotlib không ngăn sinh hình CP1. |

Bằng chứng kiểm tra đã có trong phiên làm việc do Codex thực thi: `python -m pytest tests/test_cp1_sensors.py -v` đạt 6/6 test; `python run.py check CP1` báo `CP1: ĐẠT`; `python run.py all` báo CP1 đạt và sinh `results/cp1_sensors.json`, `results/fig_cp1_drift.png`. Codex đã đọc JSON và mở hình để kiểm tra sản phẩm. Nhật ký này không khẳng định học viên đã tự chạy lại lệnh hoặc tự kiểm chứng độc lập; chưa có ghi nhận việc đó trong phiên làm việc.

## Việc tốn nhiều thời gian nhất

_(điền)_

## Một điều bạn sẽ kiểm tra ngay khi làm với robot thật

_(điền)_
