@echo off
rem Chay truc tiep tren Windows + GPU NVIDIA (khong can Docker). Lan dau cai thu vien ~3 GB.
cd /d %~dp0
if not exist venv (
  python -m venv venv || goto :err
  venv\Scripts\python -m pip install --upgrade pip
  venv\Scripts\pip install torch torchvision --index-url https://download.pytorch.org/whl/cu126 || goto :err
  venv\Scripts\pip install -r requirements.txt || goto :err
)
if not exist models\.complete (
  echo Tai 3 model tu Hugging Face, khoang 13 GB, chi lam mot lan...
  venv\Scripts\python prep\fetch_models.py || goto :err
)
set MODELS_DIR=%cd%\models
set DATA_DIR=%cd%\data\corpus
set DEVICE=cuda:0
rem RTX 3060 12 GB: embedding tren CPU, reranker tren GPU. May 24 GB tro len: EMBED_DEVICE=cuda:0
if "%AUX_DEVICE%"=="" set AUX_DEVICE=cuda:0
if "%EMBED_DEVICE%"=="" set EMBED_DEVICE=cpu
if "%ACCESS_KEY%"=="" set ACCESS_KEY=
cd app
..\venv\Scripts\python -m uvicorn main:app --host 0.0.0.0 --port 9007
goto :eof
:err
echo Cai dat loi, xem thong bao o tren.
pause
