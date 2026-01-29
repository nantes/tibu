@echo off
setlocal EnableDelayedExpansion
chcp 65001 >nul

set REPO=nantes/tibu
set BRANCH=iteration
set CURRENT_ITERATION=1
set MAX_ITERATIONS=50

:: Prompt compactado
set "MASTER_PROMPT=ROL: Arquitecto TIBURON-01. MISION: Mejora recursiva. 1. Lee AGENTS.md (Roadmap/Debt). 2. ELIGE TAREA. 3. IMPLEMENTA CODIGO. 4. ACTUALIZA AGENTS.md y .jules/bolt.md. 5. IMPORTANTE: Crea los commits."

:LOOP_START
if !CURRENT_ITERATION! gtr !MAX_ITERATIONS! goto LOOP_END

echo.
echo ========================================================
echo 🔨 RALPH WIGGUM MODE - Iteración !CURRENT_ITERATION!/!MAX_ITERATIONS!
echo ========================================================

:: --- 1. Sincronizar ---
echo 📥 Sincronizando rama base '%BRANCH%'...
git checkout %BRANCH% >nul 2>&1
git pull origin %BRANCH% >nul 2>&1

:: --- 2. Ejecutar Jules ---
echo 🤖 Jules trabajando...
call jules remote new --repo "%REPO%" --session "Iteracion !CURRENT_ITERATION!: !MASTER_PROMPT!"

:: --- 3. ESPERA Y DETECCIÓN (Solo Git) ---
echo 🕵️  Buscando ramas nuevas de Jules (Local o Remoto)...
set RETRY_COUNT=0
set MAX_RETRIES=40 

:WAIT_LOOP
set "FOUND_BRANCH="
set "IS_REMOTE=0"

:: A) Buscar rama LOCAL nueva
for /f "tokens=*" %%b in ('git branch --sort=-committerdate --format="%%(refname:short)"') do (
    set "CANDIDATE=%%b"
    if /i "!CANDIDATE!" neq "%BRANCH%" (
        if /i "!CANDIDATE!" neq "main" (
            if /i "!CANDIDATE!" neq "master" (
                 set "FOUND_BRANCH=!CANDIDATE!"
                 echo 🌿 Rama LOCAL detectada: !FOUND_BRANCH!
                 goto DO_MERGE
            )
        )
    )
)

:: B) Buscar rama REMOTA nueva
git fetch origin >nul 2>&1
for /f "tokens=2" %%b in ('git ls-remote --heads --sort=-committerdate origin ^| findstr /v "%BRANCH% main master HEAD"') do (
   set RAW_REF=%%b
   set "CANDIDATE=!RAW_REF:refs/heads/=!"
   
   set "FOUND_BRANCH=origin/!CANDIDATE!"
   set "BRANCH_NAME=!CANDIDATE!"
   set "IS_REMOTE=1"
   echo ☁️  Rama REMOTA detectada: !BRANCH_NAME!
   goto DO_MERGE
)

:: C) Esperar y reintentar
set /a RETRY_COUNT+=1
if !RETRY_COUNT! geq !MAX_RETRIES! (
    echo ❌ Se agotó el tiempo. No se detectaron cambios nuevos.
    echo ⏭️ Saltando iteración...
    goto NEXT_ITERATION
)

echo ... Buscando (%RETRY_COUNT%/%MAX_RETRIES%)...
timeout /t 15 /nobreak >nul
goto WAIT_LOOP

:DO_MERGE
echo 🌪️ Fusionando cambios en %BRANCH%...

:: Fusionamos la rama encontrada
git merge !FOUND_BRANCH! --no-edit

if %ERRORLEVEL% equ 0 (
    echo ✅ Fusión exitosa.
    echo 📤 Subiendo cambios a origin/%BRANCH%...
    git push origin %BRANCH%
    
    :: Limpieza local si aplica
    if "!IS_REMOTE!"=="0" (
        git branch -D !FOUND_BRANCH! >nul 2>&1
        echo 🧹 Rama local temporal eliminada.
    )
) else (
    echo ⚠️ CONFLICTO DE FUSIÓN DETECTADO.
    echo 🛑 El script se detendrá para que lo resuelvas manualmente.
    echo 💡 Tip: Usa 'git status' para ver los archivos, arréglalos, y luego 'git commit'.
    pause
    exit /b
)

:NEXT_ITERATION
set /a CURRENT_ITERATION+=1
goto LOOP_START

:LOOP_END
echo 🍩 Terminado.
pause