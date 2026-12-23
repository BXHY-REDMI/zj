@echo off
setlocal
where python >nul 2>nul || (echo Python 3.10+ is required. & exit /b 1)
where ffmpeg >nul 2>nul || (echo FFmpeg is required and must be on PATH. & exit /b 1)
where ffprobe >nul 2>nul || (echo FFprobe is required and must be on PATH. & exit /b 1)
python --version
python -m pip install setuptools
if errorlevel 1 exit /b 1
python -m pip install --no-build-isolation .
if errorlevel 1 exit /b 1
echo Cinema Cut Engine installed. Run: cinema-cut --help
