# Chạy trên máy có GPU (RTX 3060)

Cần: Windows, driver NVIDIA mới, Python 3.11 hoặc 3.12 (cách 1) hoặc Docker Desktop + WSL2 (cách 2). Ổ đĩa trống >= 40 GB.

## Cách 1: chạy trực tiếp (nhanh nhất để thử)
1. Giải nén cả thư mục.
2. Bấm đúp `start_gpu.bat`. Lần đầu nó tự cài thư viện (~3 GB) và tải 3 model (~13 GB), cần mạng; bị đứt thì chạy lại, nó tải tiếp.
3. Mở http://localhost:9007 . Lần đầu bấm trả lời sẽ nạp model và tính vector cho sách (vài phút), sau đó lưu lại.
Đặt khóa truy cập (tuỳ chọn, khi mở ra Internet): `set ACCESS_KEY=abc123` trước khi chạy, rồi vào `/?key=abc123`.

## Cách 2: bằng Docker (giống cách BTC chạy)
Tải model trước (`pip install huggingface_hub` rồi `python prep\fetch_models.py`), sau đó `docker compose -f docker-compose.local.yml up --build`
Thử `docker run --rm --gpus all nvidia/cuda:12.6.0-base-ubuntu22.04 nvidia-smi` trước để chắc Docker thấy GPU.

## Mở cho nhóm thử
`tools\cloudflared.exe tunnel --url http://localhost:9007` (nhớ đặt ACCESS_KEY).

## Cập nhật khi có OCR mới
Chỉ cần chép đè thư mục `data\corpus` (nhỏ), xoá `data\corpus\vectors.pt` rồi chạy lại.

## Biến môi trường
DEVICE (mặc định cuda:0), AUX_DEVICE (embedding + reranker; cpu trên 3060), USE_IMAGES=0/1, MAX_CHUNKS=7.
