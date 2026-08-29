@echo off
title BRIXEN AI - MarianINC
color 0B
echo.
echo  ============================================
echo          BRIXEN AI ASSISTANT v1.0
echo          MarianINC
echo  ============================================
echo.
echo  Demarrage du serveur...
echo.

pip install flask flask-cors requests openai Pillow python-dotenv 2>nul

python app.py
pause
