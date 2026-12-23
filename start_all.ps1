# Start both FastAPI backend (port 8000) and Vite React frontend (port 5173)
Start-Process powershell -ArgumentList "-NoExit", "-Command", "Set-Location 'D:\Ai-ml Project'; & '.\.venv\Scripts\uvicorn.exe' app.main:app --reload --port 8000"
Start-Process powershell -ArgumentList "-NoExit", "-Command", "Set-Location 'D:\Ai-ml Project\web'; npm run dev"
Write-Host "Started FastAPI (http://127.0.0.1:8000/docs) and React UI (http://localhost:5173)"
