"""Build the Lab 1 PDF report from the actual Spark evidence JSON files."""

import json
import os
import re
from datetime import date
from html import escape
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (
    Image as PDFImage,
    PageBreak,
    Paragraph,
    Preformatted,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

from common import ROOT


REPORT_DIR = ROOT / "reports" / "lab1"
ENVIRONMENT_JSON = ROOT / "reports" / "lab1_environment.json"
EXPLORATION_JSON = ROOT / "reports" / "lab1_exploration.json"
STUDENT_NAME = os.environ.get("ADM_STUDENT_NAME", "Nguyễn Đắc Kiên")
STUDENT_ID = os.environ.get("ADM_STUDENT_ID", "B26CHHT050")
STUDENT_CLASS = os.environ.get("ADM_STUDENT_CLASS", "26CQHT03-B")


def register_fonts() -> None:
    font_dir = Path(os.environ.get("WINDIR", r"C:\Windows")) / "Fonts"
    regular_font = font_dir / "arial.ttf"
    bold_font = font_dir / "arialbd.ttf"
    if not regular_font.is_file() or not bold_font.is_file():
        raise FileNotFoundError(
            "Arial fonts were not found; required to render Vietnamese in the PDF."
        )
    pdfmetrics.registerFont(TTFont("Arial", str(regular_font)))
    pdfmetrics.registerFont(TTFont("Arial-Bold", str(bold_font)))


def make_styles():
    sample = getSampleStyleSheet()
    styles = {
        "title": ParagraphStyle(
            "LabTitle",
            parent=sample["Title"],
            fontName="Arial-Bold",
            fontSize=19,
            leading=23,
            alignment=TA_CENTER,
            textColor=colors.HexColor("#15365C"),
            spaceAfter=6 * mm,
        ),
        "subtitle": ParagraphStyle(
            "LabSubtitle",
            parent=sample["Normal"],
            fontName="Arial",
            fontSize=10,
            leading=14,
            alignment=TA_CENTER,
            textColor=colors.HexColor("#43566D"),
            spaceAfter=5 * mm,
        ),
        "heading": ParagraphStyle(
            "LabHeading",
            parent=sample["Heading2"],
            fontName="Arial-Bold",
            fontSize=12,
            leading=15,
            textColor=colors.HexColor("#15365C"),
            spaceBefore=2 * mm,
            spaceAfter=2 * mm,
            keepWithNext=True,
        ),
        "body": ParagraphStyle(
            "LabBody",
            parent=sample["BodyText"],
            fontName="Arial",
            fontSize=9,
            leading=12,
            alignment=TA_LEFT,
            spaceAfter=2 * mm,
        ),
        "small": ParagraphStyle(
            "LabSmall",
            parent=sample["BodyText"],
            fontName="Arial",
            fontSize=7.2,
            leading=9,
        ),
        "table_header": ParagraphStyle(
            "LabTableHeader",
            parent=sample["BodyText"],
            fontName="Arial-Bold",
            fontSize=7.5,
            leading=9,
            textColor=colors.white,
        ),
        "table": ParagraphStyle(
            "LabTable",
            parent=sample["BodyText"],
            fontName="Arial",
            fontSize=7.4,
            leading=9,
        ),
        "callout": ParagraphStyle(
            "LabCallout",
            parent=sample["BodyText"],
            fontName="Arial",
            fontSize=8,
            leading=10.5,
            leftIndent=3 * mm,
            rightIndent=3 * mm,
            spaceAfter=2 * mm,
        ),
    }
    return styles


def table(rows, widths, styles, compact=False):
    table_style = [
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#15365C")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("GRID", (0, 0), (-1, -1), 0.35, colors.HexColor("#AAB7C4")),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 5 if compact else 6),
        ("RIGHTPADDING", (0, 0), (-1, -1), 5 if compact else 6),
        ("TOPPADDING", (0, 0), (-1, -1), 3 if compact else 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 3 if compact else 4),
    ]
    for row_index in range(1, len(rows)):
        if row_index % 2 == 0:
            table_style.append(
                (
                    "BACKGROUND",
                    (0, row_index),
                    (-1, row_index),
                    colors.HexColor("#F2F5F8"),
                )
            )
    result = Table(rows, colWidths=widths, repeatRows=1, hAlign="LEFT")
    result.setStyle(TableStyle(table_style))
    return result


def p(text, styles, name="body"):
    return Paragraph(text, styles[name])


def page_chrome(canvas, document):
    canvas.saveState()
    width, height = A4
    canvas.setStrokeColor(colors.HexColor("#C8D1DA"))
    canvas.setLineWidth(0.5)
    canvas.line(18 * mm, 14 * mm, width - 18 * mm, 14 * mm)
    canvas.setFont("Arial", 7)
    canvas.setFillColor(colors.HexColor("#526477"))
    canvas.drawString(18 * mm, 9.5 * mm, "ADM Lab 1 | Apache Spark local")
    canvas.drawRightString(width - 18 * mm, 9.5 * mm, f"Trang {document.page}")
    canvas.restoreState()


def fmt(value, digits=3):
    if value is None:
        return "—"
    try:
        return f"{float(value):,.{digits}f}"
    except (TypeError, ValueError):
        return str(value)


def evidence_image(filename, max_width, max_height):
    image_path = REPORT_DIR / "figures" / filename
    if not image_path.is_file():
        raise FileNotFoundError(f"Evidence image not found: {image_path}")
    image = PDFImage(str(image_path))
    scale = min(
        max_width / image.imageWidth,
        max_height / image.imageHeight,
    )
    image.drawWidth = image.imageWidth * scale
    image.drawHeight = image.imageHeight * scale
    image.hAlign = "CENTER"
    return image


def build_report() -> Path:
    register_fonts()
    styles = make_styles()
    with ENVIRONMENT_JSON.open(encoding="utf-8") as file:
        environment = json.load(file)
    with EXPLORATION_JSON.open(encoding="utf-8") as file:
        exploration = json.load(file)

    student_suffix = re.sub(r"[^A-Za-z0-9_-]+", "_", STUDENT_ID).strip("_")
    file_suffix = student_suffix or "CHUA_CO_MA"
    output = REPORT_DIR / f"ADM_{file_suffix}_Lab01.pdf"
    REPORT_DIR.mkdir(parents=True, exist_ok=True)

    page_width, _ = A4
    content_width = page_width - 36 * mm
    story = [
        Spacer(1, 8 * mm),
        p("BÁO CÁO THỰC HÀNH LAB 01", styles, "title"),
        p(
            "THIẾT LẬP SPARK LOCAL VÀ KHẢO SÁT DỮ LIỆU BIKE SHARING",
            styles,
            "subtitle",
        ),
        p(
            "Học phần Thạc sĩ — Khai phá dữ liệu nâng cao<br/>"
            "Thực hành trên máy cá nhân, không dùng cloud computing",
            styles,
            "subtitle",
        ),
    ]
    info_rows = [
        [p("Thông tin", styles, "table_header"), p("Giá trị", styles, "table_header")],
        [p("Sinh viên", styles, "table"), p(escape(STUDENT_NAME), styles, "table")],
        [p("Mã học viên", styles, "table"), p(escape(STUDENT_ID) or "Chưa cung cấp", styles, "table")],
        [p("Lớp", styles, "table"), p(escape(STUDENT_CLASS), styles, "table")],
        [p("Ngày thực hiện", styles, "table"), p(date.today().strftime("%d/%m/%Y"), styles, "table")],
        [
            p("Repository", styles, "table"),
            p("https://github.com/ndkien98/advanced-data-mining", styles, "table"),
        ],
    ]
    story.extend(
        [
            table(info_rows, [38 * mm, content_width - 38 * mm], styles),
            Spacer(1, 4 * mm),
            p("1. Mục tiêu", styles, "heading"),
            p(
                "Thực hành quy trình KDD bằng Apache Spark ở chế độ local; xác nhận "
                "DataFrame, phép nhóm và lazy evaluation; khảo sát schema, số dòng, "
                "số cột và thống kê mô tả của Bike Sharing; nhận diện biến mục tiêu "
                "và nguy cơ Data Leakage.",
                styles,
            ),
            p("2. Môi trường và nguồn dữ liệu", styles, "heading"),
        ]
    )

    environment_rows = [
        [p("Thành phần", styles, "table_header"), p("Giá trị ghi nhận", styles, "table_header")],
        [p("Hệ điều hành", styles, "table"), p("Microsoft Windows 11 Home, build 26300, 64-bit", styles, "table")],
        [p("CPU / logical processors", styles, "table"), p("Intel Core i5-11300H @ 3.10 GHz / 8", styles, "table")],
        [p("RAM", styles, "table"), p("16 GiB lắp đặt; 15.74 GiB khả dụng theo Windows", styles, "table")],
        [p("Python / PySpark", styles, "table"), p(f"{environment['python_version']} / {environment['pyspark_version']}", styles, "table")],
        [p("Java", styles, "table"), p(environment["java_version"], styles, "table")],
        [p("Spark master", styles, "table"), p(f"{environment['spark_master']}, parallelism={environment['default_parallelism']}", styles, "table")],
    ]
    story.extend(
        [
            table(environment_rows, [48 * mm, content_width - 48 * mm], styles),
            Spacer(1, 3 * mm),
            p(
                "Nguồn dữ liệu: CSV synthetic có sẵn trong Starter, seed 2026, "
                "17.544 quan sát theo giờ trong giai đoạn 2011–2012. Nguồn synthetic "
                "không phải dữ liệu khảo sát thực tế. Tệp provenance: "
                "<b>data/PROVENANCE.md</b>.",
                styles,
            ),
            p(
                "Lưu ý: starter đóng gói có sẵn CSV; không chạy generator ghi đè "
                "nguồn này trong thí nghiệm.",
                styles,
                "callout",
            ),
            PageBreak(),
            p("3. Vị trí trong quy trình KDD", styles, "heading"),
        ]
    )

    pipeline = [
        [p("Bike Sharing<br/>CSV", styles, "table_header"),
         p("Lab 1<br/>Ingestion / khảo sát", styles, "table_header"),
         p("Lab 2<br/>Bronze / streaming", styles, "table_header"),
         p("Lab 3<br/>Cleaning / Silver", styles, "table_header"),
         p("Lab 4<br/>ML / metrics", styles, "table_header")]
    ]
    story.extend(
        [
            table(pipeline, [content_width / 5] * 5, styles, compact=True),
            Spacer(1, 2 * mm),
            p(
                "KDD gồm chọn dữ liệu, tiền xử lý/chuyển đổi, khai phá mẫu, đánh giá "
                "và trình bày tri thức. Lab 1 tập trung thiết lập môi trường, "
                "ingestion và khảo sát ban đầu; chưa làm sạch, streaming hay huấn "
                "luyện mô hình.",
                styles,
            ),
            p("4. Smoke test Spark local và thay đổi tham số", styles, "heading"),
            Preformatted(
                "spark.range(10000)\n"
                "  .withColumn('group_id', col('id') % group_count)\n"
                "  .groupBy('group_id').count().collect()",
                ParagraphStyle(
                    "LabCode",
                    fontName="Courier",
                    fontSize=8,
                    leading=10,
                    leftIndent=4 * mm,
                    backColor=colors.HexColor("#F2F5F8"),
                    borderPadding=4,
                ),
            ),
            Spacer(1, 2 * mm),
            p(
                "<b>spark.range</b> tạo DataFrame; <b>withColumn</b> là "
                "transformation lazy. <b>count()</b> và <b>collect()</b> là action, "
                "kích hoạt thực thi để kiểm chứng kết quả. <b>local[2]</b> dùng "
                "hai worker thread trên một máy, không tạo cluster nhiều máy.",
                styles,
            ),
        ]
    )
    smoke_rows = [
        [p("Cấu hình", styles, "table_header"), p("Tổng dòng", styles, "table_header"),
         p("Nhóm / dòng mỗi nhóm", styles, "table_header"), p("Partitions", styles, "table_header"),
         p("Thời gian thực tế", styles, "table_header")]
    ]
    for test in environment["tests"]:
        smoke_rows.append(
            [
                p(f"{test['group_count']} nhóm", styles, "table"),
                p(f"{test['rows']:,}", styles, "table"),
                p(f"{test['group_count']} × {test['rows_per_group']:,}", styles, "table"),
                p(str(test["partitions"]), styles, "table"),
                p(f"{test['elapsed_seconds']:.3f} s", styles, "table"),
            ]
        )
    story.extend(
        [
            Spacer(1, 2 * mm),
            table(smoke_rows, [31 * mm, 27 * mm, 52 * mm, 25 * mm, content_width - 135 * mm], styles, compact=True),
            Spacer(1, 2 * mm),
            p(
                "Cả hai cấu hình đạt đúng 10.000 dòng; cấu hình 5 nhóm cho 2.000 "
                "dòng/nhóm, cấu hình 10 nhóm cho 1.000 dòng/nhóm. Thời gian lần "
                "chạy đầu có chi phí khởi động/warm-up nên không dùng để so sánh "
                "hiệu năng. Kết quả đầy đủ ở reports/lab1_environment.json.",
                styles,
            ),
            PageBreak(),
            p("5. Khảo sát Bike Sharing", styles, "heading"),
            p(
                f"Spark đọc {exploration['rows']:,} dòng × {exploration['columns']} "
                "cột từ data/raw/hour.csv với header=True, inferSchema=True. "
                "Schema được suy luận phục vụ khảo sát ban đầu; Lab 2 cần quy định "
                "schema khi ingestion.",
                styles,
            ),
            p("Từ điển 17 thuộc tính", styles, "heading"),
        ]
    )

    dictionary = [
        ("instant", "Integer / ID", "Mã bản ghi; không mặc định là predictor."),
        ("dteday", "Date", "Ngày quan sát."),
        ("season", "Phân loại", "Mùa, mã 1–4."),
        ("yr", "Nhị phân", "0: 2011; 1: 2012."),
        ("mnth", "Integer", "Tháng, 1–12."),
        ("hr", "Integer", "Giờ, 0–23."),
        ("holiday", "Nhị phân", "Ngày lễ, 0/1."),
        ("weekday", "Phân loại", "Ngày trong tuần, 0–6."),
        ("workingday", "Nhị phân", "Ngày làm việc, 0/1."),
        ("weathersit", "Phân loại", "Mức điều kiện thời tiết."),
        ("temp", "Double", "Nhiệt độ chuẩn hóa."),
        ("atemp", "Double", "Nhiệt độ cảm nhận chuẩn hóa."),
        ("hum", "Double", "Độ ẩm chuẩn hóa."),
        ("windspeed", "Double", "Tốc độ gió chuẩn hóa."),
        ("casual", "Integer", "Lượt thuê không đăng ký."),
        ("registered", "Integer", "Lượt thuê đăng ký."),
        ("cnt", "Integer / mục tiêu", "Tổng lượt thuê trong giờ."),
    ]
    dictionary_rows = [
        [p("Thuộc tính", styles, "table_header"), p("Loại / vai trò", styles, "table_header"),
         p("Ý nghĩa", styles, "table_header")]
    ]
    for name, kind, meaning in dictionary:
        dictionary_rows.append(
            [p(name, styles, "table"), p(kind, styles, "table"), p(meaning, styles, "table")]
        )
    story.extend(
        [
            table(dictionary_rows, [35 * mm, 42 * mm, content_width - 77 * mm], styles, compact=True),
            PageBreak(),
            p("6. Thống kê mô tả và diễn giải", styles, "heading"),
        ]
    )

    stat_lookup = {row["summary"]: row for row in exploration["descriptive_statistics"]}
    metric_names = [("count", "Số quan sát"), ("mean", "Trung bình"),
                    ("stddev", "Độ lệch chuẩn"), ("min", "Giá trị nhỏ nhất"),
                    ("max", "Giá trị lớn nhất")]
    stat_columns = [("temp", "temp"), ("hum", "hum"),
                    ("windspeed", "windspeed"), ("cnt", "cnt")]
    stat_rows = [
        [p("Chỉ tiêu", styles, "table_header")]
        + [p(label, styles, "table_header") for _, label in stat_columns]
    ]
    for key, label in metric_names:
        row = [p(label, styles, "table")]
        for column, _ in stat_columns:
            raw_value = stat_lookup[key][column]
            row.append(p(fmt(raw_value, 3), styles, "table"))
        stat_rows.append(row)

    story.extend(
        [
            table(stat_rows, [38 * mm] + [(content_width - 38 * mm) / 4] * 4, styles),
            Spacer(1, 3 * mm),
            p(
                "Diễn giải: trung bình temp = 0.499, hum = 0.599 và windspeed = "
                "0.250 (các biến đã chuẩn hóa). Nhu cầu cnt trung bình là 143.093 "
                "lượt/giờ, độ lệch chuẩn 77.162, dao động 1–388. Đây là đặc tính "
                "của bộ mô phỏng trong Starter, không phải ước lượng nhu cầu xe "
                "đạp trong đời thực.",
                styles,
            ),
            p("7. Biến mục tiêu, đặc trưng và Data Leakage", styles, "heading"),
            p(
                "Biến mục tiêu là <b>cnt</b>. Ứng viên dự báo gồm season, mnth, hr, "
                "holiday, weekday, workingday, weathersit, temp, atemp, hum và "
                "windspeed, nhưng chỉ khi giá trị đó đã sẵn có tại thời điểm dự "
                "báo. <b>casual</b> và <b>registered</b> của chính giờ cần dự báo "
                "không được dùng làm đầu vào vì cnt = casual + registered; chúng "
                "làm lộ trực tiếp mục tiêu. instant là ID, không tự động là đặc "
                "trưng hữu ích.",
                styles,
            ),
            p("8. Thử nghiệm, cảnh báo và giới hạn", styles, "heading"),
            p(
                "Spark trên Windows phát cảnh báo không tìm thấy winutils.exe và "
                "Hadoop native library, nhưng cả smoke test và khảo sát đều chạy "
                "thành công. Không tải winutils.exe từ nguồn không rõ; nếu gặp lỗi "
                "native thực sự, có thể thử WSL2. Chương trình chưa làm sạch dữ "
                "liệu, lưu Parquet, streaming hay huấn luyện mô hình.",
                styles,
            ),
            PageBreak(),
            p("9. Tái lập, kết luận và khai báo", styles, "heading"),
            p(
                "Lệnh thực hành Windows (từ thư mục gốc; JAVA_HOME được đặt trong "
                "phiên PowerShell hiện tại):",
                styles,
            ),
            Preformatted(
                "$env:JAVA_HOME = \"$env:LOCALAPPDATA\\Programs\\EclipseAdoptium\\jdk-17.0.21.1+2\"\n"
                "$env:Path = \"$env:JAVA_HOME\\bin;$env:Path\"\n"
                ".\\.venv\\Scripts\\python.exe scripts\\lab1_smoke.py\n"
                ".\\.venv\\Scripts\\python.exe scripts\\lab1_explore.py",
                ParagraphStyle(
                    "LabCommands",
                    fontName="Courier",
                    fontSize=7.4,
                    leading=9.5,
                    leftIndent=4 * mm,
                    backColor=colors.HexColor("#F2F5F8"),
                    borderPadding=4,
                ),
            ),
            Spacer(1, 3 * mm),
            p(
                "Mã Starter gồm cấu hình Spark, generator và dữ liệu synthetic. "
                "Phần bổ sung gồm chương trình khảo sát, smoke test 5/10 nhóm, "
                "JSON evidence và báo cáo. AI hỗ trợ đọc yêu cầu, chỉnh smoke test "
                "và soạn báo cáo; sinh viên cần đọc, giải thích, kiểm tra và chịu "
                "trách nhiệm về bài nộp.",
                styles,
            ),
            p(
                "Kết luận: pipeline Spark local hoạt động, hai phép nhóm cho kết "
                "quả đúng kỳ vọng, schema có đủ 17 thuộc tính và các thống kê đã "
                "được tính từ dữ liệu bằng Spark.",
                styles,
            ),
            p(
                "Minh chứng: reports/lab1/lab1_environment.json, "
                "reports/lab1/lab1_exploration.json và "
                "reports/lab1/terminal_evidence.txt. Ảnh chụp terminal thật "
                "được lưu trong reports/lab1/figures/ (môi trường, smoke test "
                "và khảo sát), đồng thời được chèn ở Phụ lục B; ảnh chỉ chứa "
                "nội dung terminal.",
                styles,
            ),
            p(
                f"Sinh viên: {escape(STUDENT_NAME)}    "
                f"Mã học viên: {escape(STUDENT_ID)}    "
                f"Lớp: {escape(STUDENT_CLASS)}",
                styles,
            ),
            p(
                "GitHub: https://github.com/ndkien98/advanced-data-mining<br/>"
                "Tag Lab 1: lab01<br/>"
                "Commit Lab 1: 83a7e546806034cb8347081430f7ab21ac7e95f4<br/>"
                "Tài liệu UCI được tham khảo: Fanaee-T, H. (2013), Bike Sharing "
                "Dataset, UCI Machine Learning Repository, DOI 10.24432/C5W894. "
                "Bộ CSV đang dùng là synthetic, không phải dữ liệu UCI thật.",
                styles,
                "small",
            ),
            PageBreak(),
            p("Phụ lục A. Mẫu đầu vào từ Spark", styles, "heading"),
            p(
                "Trích 10 dòng đầu từ DataFrame sau khi đọc CSV. Toàn bộ 17 cột "
                "và 10 bản ghi được lưu trong reports/lab1/lab1_exploration.json.",
                styles,
            ),
        ]
    )

    sample_columns = [
        ("instant", "ID"),
        ("dteday", "Ngày"),
        ("hr", "Giờ"),
        ("temp", "Temp"),
        ("hum", "Hum"),
        ("cnt", "Cnt"),
    ]
    sample_rows = [
        [p(label, styles, "table_header") for _, label in sample_columns]
    ]
    for sample in exploration["sample"]:
        sample_rows.append(
            [p(str(sample[column]), styles, "table") for column, _ in sample_columns]
        )
    story.append(
        table(
            sample_rows,
            [20 * mm, 35 * mm, 20 * mm, 28 * mm, 28 * mm, content_width - 131 * mm],
            styles,
            compact=True,
        )
    )
    story.extend(
        [
            PageBreak(),
            p("Phụ lục B. Ảnh chụp minh chứng terminal", styles, "heading"),
            p(
                "Các ảnh dưới đây được chụp trực tiếp từ terminal khi chạy bài "
                "thực hành; không chứa khung chat.",
                styles,
            ),
            p("Hình B.1. Môi trường thực thi", styles, "small"),
            evidence_image("01_environment.png", content_width, 100 * mm),
            Spacer(1, 2 * mm),
            p("Hình B.2. Spark smoke test hai cấu hình", styles, "small"),
            evidence_image("02_spark_smoke.png", content_width, 100 * mm),
            Spacer(1, 2 * mm),
            p("Hình B.3. Khảo sát Bike Sharing", styles, "small"),
            evidence_image("03_exploration.png", content_width, 100 * mm),
        ]
    )

    document = SimpleDocTemplate(
        str(output),
        pagesize=A4,
        rightMargin=18 * mm,
        leftMargin=18 * mm,
        topMargin=16 * mm,
        bottomMargin=19 * mm,
        title="ADM Lab 1 - Spark local va Bike Sharing",
        author=STUDENT_NAME,
    )
    document.build(story, onFirstPage=page_chrome, onLaterPages=page_chrome)
    return output


if __name__ == "__main__":
    print(build_report())
