# ADM Lab 1 — Spark local và khảo sát Bike Sharing

> Báo cáo thực nghiệm được tạo sau khi chạy Spark local. Ảnh chụp terminal thật
> được lưu trong `reports/lab1/figures/`.

## 1. Thông tin và mục tiêu

- Học phần: Khai phá dữ liệu nâng cao
- Sinh viên: Nguyễn Đắc Kiên
- Mã học viên: B26CHHT050
- Lớp: 26CQHT03-B
- Ngày thực hiện: 27/12/2026
- Mục tiêu: triển khai Spark ở chế độ local, xác nhận một phép nhóm dữ liệu,
  khảo sát dữ liệu thuê xe đạp theo giờ, và giải thích vị trí ingestion,
  preprocessing, modeling trong quy trình KDD.

## 2. Môi trường và dữ liệu đầu vào

| Thành phần | Kết quả trên máy thực hành |
|---|---|
| Hệ điều hành | Microsoft Windows 11 Home, build 26300 |
| CPU / số nhân | Intel Core i5-11300H / 8 logical processors |
| RAM | 15.74 GB |
| Python | 3.11.9 |
| JDK / `JAVA_HOME` | Temurin 17.0.21.1 / `%LOCALAPPDATA%\Programs\EclipseAdoptium\jdk-17.0.21.1+2` |
| PySpark | 3.5.10 |
| Spark master | `local[2]` |

Repository chọn bộ dữ liệu synthetic được sinh bằng seed `2026`, có 17.544
dòng giờ từ 2011 đến 2012 và 17 thuộc tính. Chi tiết nguồn và quy trình tạo
nằm trong [`data/PROVENANCE.md`](../../data/PROVENANCE.md). Đây là dữ liệu mô
phỏng để thực hành, không phải quan sát thực tế.

Ảnh chụp môi trường thực thi:

![Môi trường thực thi Java, Python và PySpark](figures/01_environment.png)

## 3. Quy trình KDD và mã trọng tâm

Quy trình xuyên suốt bốn Lab:

```text
Bike Sharing CSV
    → Lab 1: ingest / khảo sát
    → Lab 2: Bronze Parquet / streaming
    → Lab 3: làm sạch / Silver
    → Lab 4: ML hoặc ANN / đánh giá metrics
```

Trong `scripts/lab1_smoke.py`, `spark.range(10000)` tạo DataFrame ban đầu;
`withColumn` thêm `group_id` theo phép chia dư. Đây là transformation và Spark
trì hoãn thực thi theo lazy evaluation. `count()` và `collect()` là action nên
kích hoạt thực thi: kết quả được kiểm tra đối chiếu với số dòng và số bản ghi
kỳ vọng cho từng nhóm. Spark `local[2]` sử dụng hai worker thread trên máy hiện
tại, không phải một cluster nhiều máy.

## 4. Kết quả và minh chứng

### 4.1 Smoke test và thay đổi tham số

Chương trình kiểm tra cả hai cấu hình trong cùng một lần chạy:

| Số nhóm | Số dòng | Số dòng mỗi nhóm | Partition | Thời gian chạy |
|---:|---:|---:|---:|---:|
| 5 (mặc định) | 10.000 | 2.000 | 2 | 7.207 giây |
| 10 (thử nghiệm thay đổi) | 10.000 | 1.000 | 2 | 1.168 giây |

Kết quả gốc được lưu tại `reports/lab1_environment.json` và bản sao trong
`reports/lab1/`. Cả hai cấu hình đủ số nhóm và tổng số dòng. Lần chạy 5 nhóm
được thực thi trước nên bao gồm chi phí khởi tạo job/warm-up; không dùng hai thời
gian này để kết luận cấu hình 10 nhóm nhanh hơn. Đây là số đo của lần chạy xác
minh ngày 27/12/2026; kết quả có thể thay đổi theo tải máy. Transcript
`reports/lab1/terminal_evidence.txt` ghi lại một lần chạy trước đó; số liệu mới
nhất nằm trong JSON. Ảnh chụp terminal thật của lần xác minh này:
`figures/01_environment.png`, `figures/02_spark_smoke.png` và
`figures/03_exploration.png`.

![Spark smoke test với hai cấu hình nhóm](figures/02_spark_smoke.png)

### 4.2 Khảo sát Bike Sharing

Kết quả schema, 10 dòng mẫu, số dòng/cột và thống kê `temp`, `hum`,
`windspeed`, `cnt` được lưu trong `reports/lab1_exploration.json`.

| Chỉ tiêu | Kỳ vọng với nguồn synthetic | Kết quả Spark |
|---|---:|---|
| Số dòng | 17.544 | 17.544 |
| Số cột | 17 | 17 |
| Biến mục tiêu | `cnt` | `cnt` |

Ảnh chụp thực thi `scripts/lab1_explore.py` và output thống kê được lưu trong
`reports/lab1/figures/03_exploration.png`. Ảnh chỉ chứa nội dung terminal,
không có khung chat.

![Kết quả khảo sát dữ liệu Bike Sharing trên Spark](figures/03_exploration.png)

| Thống kê | `temp` | `hum` | `windspeed` | `cnt` |
|---|---:|---:|---:|---:|
| Count | 17.544 | 17.544 | 17.544 | 17.544 |
| Mean | 0,499 | 0,599 | 0,250 | 143,093 |
| Stddev | 0,221 | 0,148 | 0,090 | 77,162 |
| Min | 0,0192 | 0 | 0 | 1 |
| Max | 0,9951 | 1 | 0,5956 | 388 |

Kiểm tra độc lập tệp CSV trước khi chạy Spark xác nhận 17.544 dòng, 17 cột và
không có dòng nào vi phạm `cnt = casual + registered`. Đây chỉ là kiểm tra
đầu vào, không thay thế kết quả cần lấy từ Spark.

### 4.3 Từ điển dữ liệu

| Thuộc tính | Kiểu / vai trò | Ý nghĩa |
|---|---|---|
| `instant` | Số nguyên / ID | Mã bản ghi; không mặc định là predictor |
| `dteday` | Ngày | Ngày quan sát |
| `season` | Phân loại | Mùa, mã 1–4 |
| `yr` | Nhị phân | Năm: 0 = 2011, 1 = 2012 |
| `mnth` | Số nguyên | Tháng, 1–12 |
| `hr` | Số nguyên | Giờ, 0–23 |
| `holiday` | Nhị phân | Cờ ngày lễ |
| `weekday` | Phân loại | Ngày trong tuần, 0–6 |
| `workingday` | Nhị phân | Cờ ngày làm việc |
| `weathersit` | Phân loại | Mức điều kiện thời tiết |
| `temp` | Số thực | Nhiệt độ chuẩn hóa |
| `atemp` | Số thực | Nhiệt độ cảm nhận chuẩn hóa |
| `hum` | Số thực | Độ ẩm chuẩn hóa |
| `windspeed` | Số thực | Tốc độ gió chuẩn hóa |
| `casual` | Số nguyên | Lượt thuê không đăng ký |
| `registered` | Số nguyên | Lượt thuê đăng ký |
| `cnt` | Số nguyên / mục tiêu | Tổng lượt thuê trong giờ |

## 5. Mục tiêu, đặc trưng và Data Leakage

Biến mục tiêu là `cnt`. Các ứng viên đặc trưng tiềm năng gồm `season`, `mnth`,
`hr`, `holiday`, `weekday`, `workingday`, `weathersit`, `temp`, `atemp`, `hum`
và `windspeed`, với điều kiện thông tin đó sẵn có tại thời điểm dự báo.
`casual` và `registered` của chính giờ cần dự báo không được dùng làm đầu vào:
chúng cộng trực tiếp thành `cnt`, gây rò rỉ mục tiêu (Data Leakage). `instant`
là mã ID, không tự động mang ý nghĩa dự báo. Các kết luận trên dữ liệu
synthetic chỉ xác nhận pipeline, không khái quát hóa hành vi người dùng thật.

## 6. Thử nghiệm, lỗi và giới hạn

- Thay đổi đã kiểm chứng: script chạy hai cấu hình 5 và 10 nhóm; mỗi nhóm
  tương ứng có 2.000 và 1.000 dòng.
- Cảnh báo Windows: Spark ghi cảnh báo thiếu `winutils.exe` và Hadoop native
  library. Cả hai script vẫn chạy thành công; không tải `winutils.exe` từ nguồn
  không rõ.
- Spark UI: không bắt buộc; nếu chụp, chỉ chụp khi ứng dụng còn chạy.
- Ảnh terminal thật đã được chèn tại các phần tương ứng; bản gốc nằm trong
  `reports/lab1/figures/`.

## 7. Khai báo, tài liệu và nộp bài

- Mã có sẵn: Starter gồm cấu hình Spark, generator synthetic và dữ liệu seed
  2026.
- Phần bổ sung: smoke test ghi nhận cả hai cấu hình nhóm, tạo JSON evidence và
  chương trình khảo sát `lab1_explore.py`.
- AI hỗ trợ: AI đã hỗ trợ đọc yêu cầu, tổ chức/sửa mã smoke test và viết
  chương trình khảo sát cùng bản thảo báo cáo. Sinh viên cần tự chạy, kiểm tra,
  giải thích mã và chịu trách nhiệm về kết quả nộp.
- URL repository: https://github.com/ndkien98/advanced-data-mining
- Tag Lab 1: `lab01` — https://github.com/ndkien98/advanced-data-mining/tree/lab01
- Commit Lab 1: `83a7e546806034cb8347081430f7ab21ac7e95f4`
- Báo cáo PDF: `reports/lab1/ADM_B26CHHT050_Lab01.pdf`

Tài liệu tham khảo: Fanaee-T, H. (2013), *Bike Sharing Dataset*, UCI Machine
Learning Repository, DOI `10.24432/C5W894` (nguồn UCI chỉ được tham khảo; bộ
dữ liệu đang dùng ở đây là synthetic).
