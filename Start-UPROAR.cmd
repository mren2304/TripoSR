@echo off
setlocal
cd /d "%~dp0"
set "PY=.uproar-env\Scripts\python.exe"
if exist ".uproar-env\ready-v1" if exist "%PY%" goto launch
echo Setting up UPROAR in this folder. Internet required. Allow several GB for downloads.
where uv >nul 2>&1
if not errorlevel 1 goto uvsetup
py -3.11 -m venv .uproar-env
if not errorlevel 1 goto packages
echo Install Python 3.11 x64 with Tcl/Tk and the Python launcher, or install uv, then reopen this file.
goto fail
:uvsetup
uv venv --python 3.11 --seed --allow-existing .uproar-env
if errorlevel 1 goto fail
:packages
"%PY%" -m pip install torch==2.6.0 torchvision==0.21.0 --index-url https://download.pytorch.org/whl/cu124
if errorlevel 1 goto fail
"%PY%" -m pip install -r uproar-requirements.txt
if errorlevel 1 goto fail
"%PY%" -c "import tkinter, torch, trimesh, plotly, skimage, xatlas, moderngl; print('CUDA available:', torch.cuda.is_available())"
if errorlevel 1 goto fail
echo ready>.uproar-env\ready-v1
:launch
"%PY%" uproar.py
if not errorlevel 1 exit /b 0
:fail
echo Setup or launch stopped. Keep this window open for the error above.
pause
exit /b 1
