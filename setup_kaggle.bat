@echo off
rem Cai Kaggle CLI va dat key (file kaggle_access_token.txt di kem goi, KHONG chia se cho ai).
cd /d %~dp0
python -m pip install kaggle || goto :err
if not exist "%USERPROFILE%\.kaggle" mkdir "%USERPROFILE%\.kaggle"
if exist ..\kaggle_access_token.txt (
  copy /y ..\kaggle_access_token.txt "%USERPROFILE%\.kaggle\access_token"
) else (
  echo Khong thay ..\kaggle_access_token.txt - chep file key vao %USERPROFILE%\.kaggle\access_token
)
kaggle config view
kaggle quota
goto :eof
:err
pause
