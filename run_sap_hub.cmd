@echo off
if "%1"=="--minimized" goto :inicio

start /min "" cmd /c "%~f0" --minimized
exit /b

:inicio
cd "C:\Users\nfernandez\OneDrive - grupokaufmann\Documentos\GitHub\SAP-Scripts"

call conda activate sandbox

@REM python sap_master.py
start "" pythonw sap_master.py

exit