@echo off
title KQ — Deploy to Render
cd /d "%~dp0"

echo ============================================
echo   KAIRO QUANT — DEPLOY TO RENDER
echo ============================================
echo.
echo PASO 1: Ve a https://github.com/new
echo         Nombre: kairoquant-demo
echo         Publico, NO inicializar con README
echo         Click "Create repository"
echo.
echo PASO 2: Copia la URL del repo (ej: https://github.com/TU_USER/kairoquant-demo.git)
echo.
set /p REPO_URL="Pega la URL del repo aqui: "
echo.
echo Subiendo codigo...
git init
git add -A
git commit -m "Kairo Quant Demo v1.0"
git branch -M main
git remote add origin %REPO_URL% 2>nul
git remote set-url origin %REPO_URL%
git push -u origin main --force
echo.
echo ============================================
echo   CODIGO SUBIDO!
echo ============================================
echo.
echo PASO 3: Ve a https://dashboard.render.com
echo         Click "New" - "Web Service"
echo         Conecta tu repo: kairoquant-demo
echo         Build: pip install -r requirements.txt
echo         Start: gunicorn app:app --bind 0.0.0.0:$PORT --workers 2 --timeout 120
echo         Plan: Free
echo         Click "Deploy"
echo.
echo PASO 4: En 2-3 min tendras tu URL publica:
echo         https://kairoquant-demo.onrender.com
echo.
echo Comparte ese link con tu hermana!
echo.
pause
