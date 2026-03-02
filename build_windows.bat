@echo off
setlocal

if not exist venv (
    py -m venv venv
)

call venv\Scripts\activate
python -m pip install --upgrade pip
pip install -r requirements.txt

pyinstaller --noconfirm --onefile --windowed --name DisparadorWhatsApp whatsapp_disparador.py

echo.
echo Build concluido. Executavel em: dist\DisparadorWhatsApp.exe
pause
