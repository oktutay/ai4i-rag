# Kế hoạch AI4Industry Challenge 2026

Lập ngày 13/12/2026. Mốc cứng: **16/12 nộp** báo cáo + mã nguồn/checkpoint, **18/12 thi**.

## 1. Mục tiêu theo thứ tự

1. Nộp được hệ thống hợp lệ: `docker-compose up -d` chạy, port 9007, offline, tổng model ≤ 7B.
2. Trả lời đúng nhiều nhất trong 90 giây mỗi câu.
3. Báo cáo có số liệu so sánh, để tranh giải "RAG sáng tạo nhất".

## 2. Model (đếm trên Hugging Face ngày 13/12)

| Vai trò | Chọn | Tham số | Phương án so sánh |
|---|---|---|---|
| Trả lời + đọc ảnh trang | Qwen/Qwen3.5-4B | 4,66B | Qwen3-4B (4,02B, chỉ đọc chữ) |
| Embedding | AITeamVN/Vietnamese_Embedding_v2 | 0,57B | BAAI/bge-m3, Qwen3-Embedding-0.6B |
| Rerank | AITeamVN/Vietnamese_Reranker | 0,57B | bge-reranker-v2-m3 |
| **Tổng** | | **5,80B** | |

Không dùng được: Qwen2.5-7B-Instruct (7,62B), gemma-4-E4B-it (8,00B).
Tất cả model chọn ở trên có giấy phép Apache 2.0 hoặc MIT.

## 3. Kiến trúc

```
Chuẩn bị (một lần, trên Kaggle)
  PDF scan -> OCR -> đoạn theo mục + số trang + ảnh trang -> index (BM25 + vector)

Lúc thi (1 container, port 9007)
  Câu hỏi (dán chữ hoặc ảnh chụp)
    -> nhận dạng dạng câu (1 đáp án / nhiều / đúng-sai / tính toán)
    -> truy xuất theo câu hỏi và theo từng đáp án (BM25 + vector -> rerank)
    -> Qwen3.5-4B đọc đoạn chữ + ảnh trang gốc
    -> chấm từng đáp án
    -> đáp án + độ tin cậy + trang sách
```

Quyết định kỹ thuật:

- **Không dùng Open Notebook.** Tự viết FastAPI + một trang HTML.
- **transformers, không vLLM.** Một người dùng nên không cần throughput; image nhỏ hơn, cùng mã chạy trên Kaggle (T4) và L40S.
- **Không vector DB.** Sách 271 trang, index giữ trong RAM.

## 4. Điểm sáng tạo

| # | Ý tưởng | Giải quyết | Giữ lại khi |
|---|---|---|---|
| A | **Đọc ảnh trang gốc**: OCR chỉ dùng để tìm trang, model trả lời nhìn thẳng bản scan | OCR hỏng công thức và bảng; không tốn thêm tham số | Điểm câu công thức/bảng tăng |
| B | **Chấm từng đáp án** (đúng/sai kèm độ tin cậy) | Một cơ chế cho mọi dạng câu | Hơn cách hỏi thẳng, đo riêng từng dạng |
| C | **Bộ giải công thức**: model rút số, Python tính | Câu tính toán | Đúng trên bộ câu tính toán |
| D | **Từ điển viết tắt** lấy từ "Danh mục thuật ngữ" | Câu hỏi chỉ ghi viết tắt | Truy xuất tăng |
| E | **Đọc câu hỏi từ ảnh chụp** | Gõ lại câu hỏi tốn thời gian trong 90 giây | BTC cho phép |
| F | **Nút loại đáp án đối thủ đã chọn sai** | Lượt chuyển sang đội mình | Luật đúng như mình hiểu |

Mọi ý tưởng phải qua bộ đánh giá mới giữ. Bảng bật/tắt từng ý chính là phần thực nghiệm của báo cáo.

## 5. Bộ đánh giá

- Khoảng 150 câu từ sách, đủ 5 chương và 4 dạng, có đáp án và số trang.
- Claude soạn nháp, thành viên trong đội soát đáp án (cần người, không bỏ được).
- 10 câu mẫu của BTC giữ riêng, không dùng để chỉnh.
- Đo: độ đúng theo dạng, tỉ lệ tìm đúng trang, thời gian mỗi câu.

## 6. Lịch

| Ngày | Việc | Cổng cuối ngày |
|---|---|---|
| 13/12 tối | OCR Tesseract toàn sách; bộ khung repo; thử Qwen3.5-4B chạy trên Kaggle T4 | Model chạy được trên Kaggle |
| 14/12 | Index + truy xuất + trả lời; soạn bộ đánh giá; **đẩy image khung lên Docker Hub** | Có điểm baseline; pull image về chạy được |
| 15/12 | Thử A, B, C, D, rồi E, F; chọn cấu hình; image đầy đủ; thử tắt mạng | **Đóng băng mã và model lúc tối** |
| 16/12 | Hoàn thiện báo cáo, nộp | Đã nộp |
| 17/12 | Tập thi: bấm giờ 90 giây, phân vai | |

Fine-tune (LoRA) chỉ làm nếu sáng 15/12 điểm còn thấp và lỗi nằm ở model chứ không ở truy xuất.

## 7. Môi trường

- **Kaggle**: CLI 2.2.5 đăng nhập được; còn 30 giờ GPU T4 x2 (làm mới 19/12). Sách tải lên dạng dataset riêng tư.
- **Máy này**: không có GPU NVIDIA, RAM 20 GB, ổ C còn 53 GB; Docker Desktop đang tắt; chưa thấy đăng nhập Docker Hub.

## 8. Rủi ro

| Rủi ro | Cách xử lý |
|---|---|
| **Không có chỗ thử container trên GPU** (máy này không có GPU, Kaggle không chạy Docker) | Ghim cùng phiên bản thư viện đã chạy trên Kaggle; thử image bằng CPU trên máy này; xin BTC deploy thử sớm; nếu được thì thuê GPU 1 giờ |
| Image lớn (ước chừng trên 15 GB), đẩy từ mạng nhà lâu | Đẩy lớp nền và trọng số từ 14/12; nếu quá chậm thì ghép lớp từ Kaggle bằng `crane` |
| Driver GPU của BTC cũ | Hỏi phiên bản driver/CUDA trước khi chọn image nền |
| Qwen3.5 lỗi số học ở fp16 trên T4 | Kiểm tra ngay tối 13/12; lỗi thì dùng Qwen3-4B hoặc lượng tử hóa |
| Image công khai làm lộ nội dung giáo trình | Hỏi BTC cách nộp image riêng tư |

## 9. Cần hỏi BTC

1. Giờ chốt nộp ngày 16/12, và sau đó có được cập nhật image không?
2. Câu hỏi được đưa cho đội bằng cách nào? Có được chụp ảnh màn hình, người trong đội có được sửa đáp án của máy không?
3. Giới hạn 7B tính cả embedding, reranker, OCR không?
4. Được dùng mô hình thương mại để soạn câu hỏi luyện tập lúc phát triển không?
5. Phiên bản driver/CUDA, dung lượng đĩa của server; có deploy thử được không?
6. Được đẩy image chứa giáo trình lên Docker Hub công khai không?

## 10. Cần bạn làm

1. Tạo tài khoản Docker Hub, tự chạy `docker login` (đừng gửi mật khẩu vào chat).
2. Gửi các câu hỏi ở mục 9.
3. Cử ít nhất 1 người soát đáp án ngày 14/12.
