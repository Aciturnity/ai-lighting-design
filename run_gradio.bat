@echo off
cd /d "%~dp0"
echo Starting Lighting RAG Gradio App...
python lighting_rag_gradio.py
if %ERRORLEVEL% NEQ 0 (
    echo Error running the application
    pause
)
