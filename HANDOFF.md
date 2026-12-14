# Bàn giao trạng thái (14/12/2026, sáng)

Mục tiêu và kế hoạch: PLAN.md. Hạn nộp 16/12, thi 18/12.

## Đã chạy và đã đo (máy lab, RTX 3060 12 GB, /home/tutay/Tutay/AI4I/ai4i)
- Cấu hình thi: E_auto, chỉ chữ, ngưỡng nhiều đáp án 0,3. Bộ 100 câu: 95/100. Bộ 221 câu: 219/221. 10 câu mẫu BTC: 9/10 (đáp án do mình xác định).
- Image `ai4i-rag:local` (36 GB trên đĩa) chạy được với `--network none`. Code đổi thì cập nhật bằng `docker build -f Dockerfile.update -t ai4i-rag:local .` (tránh build lại 13 GB trọng số, đĩa máy gần đầy).
- Báo cáo: report/BaoCao.docx (nguồn report/BaoCao.md). Còn trống tên đội.

- Trang web mới (hai cột, đồng hồ 90 s, dán ảnh Ctrl+V, nút loại đáp án, đoạn sách làm căn cứ). Phông Be Vietnam Pro (OFL) nằm trong app/static/fonts.
- Ảnh chụp câu hỏi (ảnh dựng, `eval/test_screenshots.py`, 110 câu, GPU): 100/110 sau khi sửa tách câu đúng/sai không chữ cái (chạy lại riêng 2 ảnh lỗi). Có nhãn loại câu 64/66, không nhãn 36/44. Trung vị 8,9 s, lâu nhất 32 s. Câu nhiều đáp án không nhãn dễ bị coi là một đáp án: bấm chọn loại câu.
- Câu 2 trong bộ mẫu: sách trang 6 xác nhận đáp án A, B, C; máy trả A, B.

## Nộp bài (form BTC, 14/12)
- Repo công khai: https://github.com/oktutay/ai4i-rag. Slide: report/Slide.pdf, báo cáo: report/BaoCao.pdf (dựng lại bằng `python report/make_pdfs.py`, rồi `git add -f`).
- Image đã tách mỗi model một lớp (lớn nhất 9,34 GB), 15,1 GB khi nén, chạy offline ra đáp án câu mẫu như cũ. Build lại đầy đủ làm đĩa lên 100%: chạy `docker builder prune -af` ngay sau đó.
- Slide và báo cáo chưa có tên đội.

## CHƯA làm
- docker login, gắn tag và push image; sửa REPLACE_DOCKERHUB_USER trong docker-compose.yml.
- Hỏi BTC (PLAN.md mục 9).
- Người trong đội soát đáp án hai bộ câu hỏi.

## Lưu ý đã học
- KHÔNG đưa ảnh trang vào model (USE_IMAGES=0): ảnh + đoạn chữ dài làm model trả lời D gần như mọi câu.
- Offline: cần USE_HUB_KERNELS=0; reranker cần sentencepiece.
- RTX 3060: EMBED_DEVICE=cpu, nếu để cả ba model trên GPU sẽ tràn bộ nhớ.
- Đánh giá: `bash eval/run_all.sh` (khoảng 1,5 giờ).
- Sách in sai: Token Ring/Token Bus ghi 802.4/802.5 ngược chuẩn thật.
- Key Kaggle (kaggle_access_token.txt) không đưa vào gói chia sẻ.
