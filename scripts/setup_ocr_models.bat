@echo off
title Sovereign AI Workbench - EasyOCR Model Setup
color 0A
cls
echo ==============================================================================
echo           EASYOCR LOCAL MODEL INITIALIZATION & CACHING SCRIPT
echo ==============================================================================
echo.
python scripts/setup_ocr_models.py
echo.
pause
