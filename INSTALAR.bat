@echo off
cd /d "%~dp0"
setlocal
set "DEST=%LOCALAPPDATA%\VendaFacil\Programa"
set "PYEXE="
for %%P in ("%LOCALAPPDATA%\Programs\Python\Python38\python.exe" "%LOCALAPPDATA%\Programs\Python\Python38-32\python.exe" "%ProgramFiles%\Python38\python.exe" "%ProgramFiles(x86)%\Python38-32\python.exe" "C:\Python38\python.exe") do if exist "%%~P" set "PYEXE=%%~P"
if not defined PYEXE for /f "delims=" %%P in ('py -3.8 -c "import sys; print(sys.executable)" 2^>nul') do set "PYEXE=%%P"
if not defined PYEXE (
 echo Instale o Python 3.8.10 seguindo o manual e tente novamente.
 pause
 exit /b 1
)
"%PYEXE%" -c "import tkinter,sqlite3,sys; assert sys.version_info[:2]==(3,8)"
if errorlevel 1 (
 echo Python 3.8 com Tcl/Tk nao encontrado.
 pause
 exit /b 1
)
if not exist "%DEST%" mkdir "%DEST%"
copy /y "%~dp0app.pyw" "%DEST%\app.pyw" >nul || goto erro
copy /y "%~dp0banco.py" "%DEST%\banco.py" >nul || goto erro
for %%P in ("%PYEXE%") do set "PYW=%%~dpPpythonw.exe"
if not exist "%PYW%" goto erro
cscript //nologo "%~dp0atalhos.vbs" "%PYW%" "%DEST%\app.pyw" "%DEST%"
if errorlevel 1 goto erro
echo Instalacao concluida. O programa abrira automaticamente no login.
start "" "%PYW%" "%DEST%\app.pyw"
pause
exit /b 0
:erro
echo Falha na instalacao. Confira as permissoes e os arquivos extraidos.
pause
exit /b 1
