"""So sánh tìm cả cụm từ với tìm theo nghĩa trên sáu đoạn văn mẫu."""
import argparse
from pathlib import Path
import sys
from time import perf_counter

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from smartfile.embeddings.e5 import E5Encoder, MODEL_ID, model_directory, prepare
from smartfile.paths import search_key

DEFAULT_QUERY = "Làm sao để nhóm rút kinh nghiệm sau mỗi đợt làm việc?"
SAMPLES = (
    ("SQLite", "SQLite lưu chỉ mục tên tệp, đường dẫn và ngày sửa để tra cứu nhanh."),
    ("Sprint Retrospective", "Cuối mỗi Sprint, đội Scrum họp để nhìn lại những việc đã làm tốt, "
     "những khó khăn và thống nhất cách cải thiện cho vòng tiếp theo."),
    ("Sao lưu", "Sao chép dữ liệu quan trọng sang ổ cứng dự phòng để khôi phục khi máy bị hỏng."),
    ("Lịch họp", "Thư mời họp nhóm ghi rõ giờ bắt đầu, phòng họp và danh sách người tham gia."),
    ("GPU", "Bộ nhớ đồ họa VRAM chứa trọng số mô hình khi chạy suy luận trên GPU."),
    ("OCR", "Optical character recognition converts scanned images of printed pages into searchable text."),
)


def rank(encoder, query, samples=SAMPLES):
    vector = encoder.encode_query(query)
    passages = encoder.encode_passages([body for _, body in samples])
    scores = (passages @ vector).tolist()
    return sorted(zip(scores, samples, strict=True), key=lambda item: -item[0])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("query", nargs="?", default=DEFAULT_QUERY, help="Câu hỏi tiếng Việt hoặc tiếng Anh")
    parser.add_argument("--download", action="store_true", help="Cho phép tải E5 vào models/ nếu thiếu")
    parser.add_argument("--device", choices=["auto", "cpu", "cuda"], default="auto")
    args = parser.parse_args()
    query = args.query.strip()
    try:
        prepare(query, query=True)
        directory = model_directory(ROOT / "models", args.download)
        encoder = E5Encoder(directory, args.device)
        print(f"Mô hình: {MODEL_ID} | Thiết bị: {encoder.device} | Số chiều: {encoder.model.config.hidden_size}")
        print(f"Truy vấn: {query}")
        matches = [name for name, body in SAMPLES if search_key(query) in search_key(body)]
        print(f"Khớp nguyên cụm trong {len(SAMPLES)} đoạn: {len(matches)}", ", ".join(matches))
        start = perf_counter()
        results = rank(encoder, query)
        seconds = perf_counter() - start
        print("Top 3 theo nghĩa (điểm cosine)")
        for i, (score, (name, body)) in enumerate(results[:3], 1):
            print(f"{i}. {score:.4f} | {name}\n   {body}")
        print(f"Mã hóa và xếp hạng: {seconds:.3f} giây")
    except ImportError as exc:
        print(f"Thiếu thư viện trong môi trường Python: {exc}", file=sys.stderr)
        return 1
    except (ValueError, OSError, RuntimeError) as exc:
        print(f"Lỗi: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
