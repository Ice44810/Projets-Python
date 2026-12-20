@echo off
REM Construit dist\coffre-mdp.exe puis l'installateur dist\windows\CoffreMDP-Setup-2.0.0.exe
REM Prérequis : Python 3.10+ (python.org, avec Tcl/Tk), Inno Setup 6 (jrsoftware.org)
cd /d "%~dp0\.."
python -m pip install --upgrade pyinstaller cryptography || exit /b 1
python -m PyInstaller --noconfirm --onefile --windowed --name coffre-mdp --icon packaging\coffre-mdp.ico ^
  --distpath dist --workpath build --specpath build src\generateur_mdp.py || exit /b 1
set ISCC="%ProgramFiles(x86)%\Inno Setup 6\ISCC.exe"
if not exist %ISCC% set ISCC="%LocalAppData%\Programs\Inno Setup 6\ISCC.exe"
%ISCC% packaging\coffre-mdp.iss || exit /b 1
echo.
echo Installateur pret : dist\windows\CoffreMDP-Setup-2.0.0.exe
