---
title: "Hệ thống hỏi đáp trắc nghiệm chạy offline trên giáo trình Mạng truyền thông công nghiệp"
subtitle: "Báo cáo kỹ thuật, AI4Industry Challenge 2026"
author: "Đội: [điền tên đội và thành viên]"
lang: vi
---

# 1. Tóm tắt

Hệ thống nhận một câu hỏi trắc nghiệm, tìm các đoạn liên quan trong giáo trình, rồi trả về đáp án, điểm tin cậy của từng đáp án và số trang sách để đối chiếu. Hệ thống chạy trong một container, không cần mạng, phục vụ ở port 9007. Ba mô hình có tổng cộng 5,795 tỷ tham số (giới hạn của cuộc thi là 7 tỷ).

Trên hai bộ câu hỏi tự soạn gồm 100 câu và 221 câu, hệ thống đúng 95/100 và 219/221. Trên 10 câu mẫu của Ban tổ chức, hệ thống đúng 9/10 theo đáp án do đội tự xác định từ giáo trình. Mục 7 nêu các lý do khiến hai con số đầu lạc quan hơn so với đề thi thật.

# 2. Yêu cầu và giới hạn

| Yêu cầu | Cách đáp ứng |
|---|---|
| Tổng tham số không quá 7 tỷ | 5,795 tỷ, gồm cả mô hình embedding và reranker |
| Chạy offline | Mô hình và kho đoạn nằm sẵn trong image; đã kiểm tra bằng `docker run --network none` |
| Phục vụ ở port 9007 | FastAPI và một trang web để dán câu hỏi |
| Tối đa 90 giây mỗi câu | Trung bình 5 đến 7 giây, lâu nhất 57 giây trên RTX 3060 12 GB |

# 3. Mô hình

| Vai trò | Mô hình | Tham số (tỷ) | Giấy phép |
|---|---|---|---|
| Mô hình trả lời | Qwen/Qwen3.5-4B | 4,660 | Apache 2.0 |
| Embedding | AITeamVN/Vietnamese_Embedding_v2 | 0,568 | Apache 2.0 |
| Reranker | AITeamVN/Vietnamese_Reranker | 0,568 | Apache 2.0 |
| **Tổng** | | **5,795** | |

Việc nhận dạng chữ (OCR) giáo trình được làm một lần khi chuẩn bị dữ liệu, cũng bằng Qwen3.5-4B, nên không có mô hình thứ tư nào tham gia.

# 4. Kiến trúc

```
Chuẩn bị (một lần)
  PDF bản quét -> OCR -> chia đoạn theo trang và mục -> chỉ mục BM25 và vector

Lúc trả lời
  Câu hỏi dán vào
    -> nhận dạng loại câu (một đáp án, nhiều đáp án, đúng/sai)
    -> bộ giải công thức (nếu áp dụng được thì trả lời ngay)
    -> truy xuất: BM25 + vector -> hợp nhất -> reranker
    -> mô hình trả lời đọc các đoạn
    -> đáp án, điểm tin cậy, số trang
```

## 4.1. Kho đoạn

Mỗi trang của giáo trình được Qwen3.5-4B chép lại thành Markdown, với công thức và bảng. Trang nào bản chép ngắn bất thường so với bản của Tesseract thì dùng bản Tesseract (trang 104 và 254 của tệp PDF). Văn bản được chia thành 639 đoạn, mỗi đoạn khoảng 220 từ, gối nhau 50 từ, kèm số trang và tên mục.

## 4.2. Truy xuất

Mỗi truy vấn được tìm bằng hai cách: BM25 trên từ đơn và cặp từ liền nhau (nhiều từ tiếng Việt gồm hai âm tiết), và độ tương đồng vector. Hai danh sách được hợp nhất theo thứ hạng (reciprocal rank fusion), sau đó reranker xếp lại 30 đoạn đứng đầu. Ngoài truy vấn gồm câu hỏi và mọi đáp án, hệ thống truy vấn thêm cho từng cặp câu hỏi và đáp án. Mô hình trả lời đọc tối đa 7 đoạn.

## 4.3. Trả lời theo loại câu

- **Câu một đáp án và câu đúng/sai.** Hệ thống không để mô hình sinh văn bản mà đọc xác suất của từng chữ cái đáp án ở token đầu tiên.
- **Câu nhiều đáp án (chấm từng đáp án).** Mỗi đáp án được hỏi riêng "đúng hay sai". Đáp án có điểm từ 0,3 trở lên được chọn; nếu không đáp án nào đạt thì chọn đáp án có điểm cao nhất.
- **Câu tính toán.** Bộ giải công thức viết bằng Python tính trực tiếp các dạng thời gian bit, trễ lan truyền, CRC và bit chẵn lẻ, và chỉ trả lời khi đúng một đáp án khớp kết quả. Các câu tính toán khác được mô hình giải từng bước.

## 4.4. Hỗ trợ người dùng

Trang web nhận câu hỏi dạng chữ hoặc **ảnh chụp** (mô hình trả lời chép lại ảnh thành chữ, người dùng sửa được). Trang hiển thị điểm tin cậy của từng đáp án, cảnh báo khi độ tin cậy thấp, các đoạn giáo trình làm căn cứ kèm ảnh trang sách, đồng hồ 90 giây, nút loại một đáp án rồi trả lời lại, và một máy tính 17 công thức của giáo trình dùng được mà không cần mô hình. Kết quả đo phần đọc ảnh ở mục 5.6.

# 5. Thực nghiệm

## 5.1. Bộ câu hỏi

| Bộ | Số câu | Một đáp án | Nhiều đáp án | Đúng/sai |
|---|---|---|---|---|
| Bộ A | 100 | 40 | 30 | 30 |
| Bộ B | 221 | 179 | 12 | 30 |

Cả hai bộ được soạn bằng mô hình ngôn ngữ từ nội dung giáo trình, và đáp án **chưa được người soát lại**. Trong bản gốc của Bộ A, đáp án đúng tập trung ở các phương án đầu (29/40 câu một đáp án có đáp án A), nên thứ tự phương án đã được xáo bằng seed cố định.

## 5.2. So sánh các cấu hình

Hỏi trực tiếp chỉ cho ra một chữ cái, nên về cấu trúc không thể đúng câu nhiều đáp án. Vì vậy bảng dưới tách hai nhóm câu. Ở các cấu hình trong bảng này ngưỡng chọn đáp án là 0,5.

| Cấu hình | Một đáp án và đúng/sai, Bộ A | Một đáp án và đúng/sai, Bộ B | Nhiều đáp án, Bộ A | Nhiều đáp án, Bộ B |
|---|---|---|---|---|
| Không dùng giáo trình | 59/70 | 168/209 | không áp dụng | không áp dụng |
| Truy xuất, hỏi trực tiếp | 70/70 | 208/209 | không áp dụng | không áp dụng |
| Thêm truy vấn theo từng đáp án | 70/70 | 208/209 | không áp dụng | không áp dụng |
| Chấm từng đáp án cho mọi loại câu | 70/70 | 206/209 | 24/30 | 11/12 |
| Cấu hình kết hợp (dùng khi thi) | 70/70 | 208/209 | 24/30 | 11/12 |

Nhận xét:

- Truy xuất từ giáo trình là yếu tố đóng góp lớn nhất.
- Trang đúng nằm trong các đoạn được truy xuất ở 100/100 câu của Bộ A và 211/221 câu của Bộ B (sai lệch tối đa một trang).
- Truy vấn theo từng đáp án **không làm tăng** độ đúng ở hỏi trực tiếp trên hai bộ này.
- Chấm từng đáp án cần cho câu nhiều đáp án, nhưng kém hơn hỏi trực tiếp một chút ở câu một đáp án (206 so với 208). Do đó cấu hình kết hợp chọn cách trả lời theo loại câu.

## 5.3. Ngưỡng chọn đáp án

Ở ngưỡng 0,5, có 5 trong 6 lỗi của câu nhiều đáp án trên Bộ A là chọn thiếu. Quét ngưỡng từ 0,10 đến 0,70 cho kết quả tốt nhất hoặc gần tốt nhất trong khoảng 0,25 đến 0,35; ngưỡng được đặt là 0,3. Khi đó câu nhiều đáp án đạt 25/30 (Bộ A) và 11/12 (Bộ B).

## 5.4. Kết quả của cấu hình dùng khi thi

| Bộ | Đúng | Tỷ lệ |
|---|---|---|
| Bộ A | 95/100 | 95,0% |
| Bộ B | 219/221 | 99,1% |
| 10 câu mẫu của Ban tổ chức | 9/10 | 90% |

## 5.5. Đọc ảnh trang sách: đã thử và loại bỏ

Một ý tưởng ban đầu là đưa kèm ảnh trang gốc để mô hình trả lời đọc công thức và bảng mà OCR có thể làm hỏng. Trên 7 câu một đáp án và đúng/sai trong bộ câu mẫu, chỉ dùng văn bản đúng 7/7, còn kèm ảnh trang chỉ đúng 2/7: mô hình chọn phương án D gần như bất kể nội dung. Lỗi xuất hiện khi ảnh đi cùng đoạn văn bản dài; chúng tôi chưa xác định được nguyên nhân trong thư viện. Ảnh trang vì thế chỉ dùng để hiển thị cho người dùng.

## 5.6. Câu hỏi đưa vào dưới dạng ảnh chụp

Chúng tôi dựng ảnh cho 110 câu (10 câu mẫu và 100 câu của Bộ A) theo năm kiểu trình bày, gửi từng ảnh và cả bản chữ của cùng câu đó vào container trên RTX 3060. Đây là ảnh dựng từ HTML, không phải ảnh chụp bằng máy ảnh. Thời gian trả lời một ảnh có trung vị 8,9 giây, lâu nhất 32,1 giây.

- Ảnh có nhãn loại câu (ví dụ "(Chọn nhiều đáp án)"): đúng 64/66.
- Ảnh không có nhãn: đúng 36/44. Lỗi chủ yếu là câu nhiều đáp án bị hiểu thành một đáp án; người dùng có thể chọn lại loại câu trên trang.

Lần đo đầu đúng 98/110 (bản chữ 104/110). Hai ảnh câu đúng/sai không có chữ cái không tách được đáp án; sau khi sửa bộ tách câu, chạy lại đúng hai ảnh này đều trả lời đúng, tổng là 100/110.

# 6. Triển khai

- Image được dựng từ `pytorch/pytorch:2.8.0-cuda12.6-cudnn9-runtime`, chứa mã nguồn, mô hình, kho đoạn, ảnh trang và vector của các đoạn.
- Mô hình được nạp ngay khi container khởi động (khoảng 15 giây trên máy thử).
- Các biến `HF_HUB_OFFLINE=1`, `TRANSFORMERS_OFFLINE=1` và `USE_HUB_KERNELS=0` chặn mọi lần tải từ mạng.
- Khởi động: `docker compose up -d`, rồi mở `http://<máy chủ>:9007`.
- Trên card 12 GB đặt `EMBED_DEVICE=cpu`. Trên card lớn hơn không cần đặt gì.

# 7. Hạn chế

- Hai bộ câu hỏi do mô hình ngôn ngữ soạn từ giáo trình, nên câu chữ thường gần với văn bản gốc và dễ truy xuất hơn đề do người ra.
- Đáp án của hai bộ chưa được người soát.
- Ngưỡng 0,3 được chọn trên chính hai bộ này, và chỉ tạo khác biệt 1 câu.
- Quyết định không dùng ảnh trang dựa trên bộ câu mẫu, nên 9/10 trên bộ đó không hoàn toàn độc lập.
- Bộ giải công thức chưa được đo tách riêng.
- Câu hỏi về cấu trúc trong hình vẽ (khối nào nằm trong khối nào) còn yếu, vì OCR không giữ được quan hệ đó.
- Chưa thử trên GPU L40S của Ban tổ chức.

# 8. Cách chạy lại thực nghiệm

```
python prep/fetch_models.py      # tải ba mô hình (cần mạng, một lần)
python eval/parse_test100.py     # tạo Bộ A từ tệp đề (Bộ B đã có sẵn trong data/)
bash eval/run_all.sh             # chạy mọi cấu hình
python eval/tune_multi.py        # quét ngưỡng
python eval/sample10.py          # 10 câu mẫu
```
