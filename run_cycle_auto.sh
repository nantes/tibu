#!/bin/bash

# ================= CONFIGURACIÓN =================
REPO="nantes/tibu"
BRANCH="iteration"
MAX_ITERATIONS=50
PROMPT_FILE="prompt_context.txt"
# =================================================

# Colores
GREEN='\033[0;32m'
BLUE='\033[0;34m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m'

echo -e "${GREEN}===============================================${NC}"
echo -e "${GREEN}   🦈 TIBURÓN-01: MODO AUTOMÁTICO (CHAIN)      ${NC}"
echo -e "${GREEN}===============================================${NC}"

# Limpieza al salir
cleanup() {
    rm -f "$PROMPT_FILE" ".branches_before" ".branches_now"
}
trap cleanup EXIT

# Asegurarnos de estar en la rama correcta y sincronizados
git checkout $BRANCH > /dev/null 2>&1
git pull origin $BRANCH > /dev/null 2>&1

for ((i=1; i<=MAX_ITERATIONS; i++))
do
    echo -e "\n${YELLOW}🔨 ITERACIÓN $i / $MAX_ITERATIONS${NC}"
    
    # 1. GENERAR EL PROMPT (Con memoria del roadmap)
    echo "ROL: Arquitecto TIBURÓN-01.
CONTEXTO: Estás en la Iteración $i de $MAX_ITERATIONS.
IMPORTANTE: El código base ha cambiado. Asegúrate de trabajar sobre la última versión.
TAREA:
1. Lee AGENTS.md (sección Roadmap o Technical Debt).
2. Selecciona UNA tarea pendiente.
3. Implementa el código necesario.
4. Actualiza AGENTS.md (mueve la tarea a 'Recent Fixes').
5. Actualiza .jules/bolt.md con el log.
OBJETIVO: Crea una rama remota con tus cambios. NO crees Pull Requests." > "$PROMPT_FILE"

    # 2. CAPTURAR ESTADO ANTERIOR DE RAMAS
    git ls-remote --heads origin > .branches_before

    # 3. EJECUTAR JULES
    echo -e "${BLUE}🤖 Lanzando a Jules...${NC}"
    PROMPT_CONTENT=$(cat "$PROMPT_FILE")
    
    # Lanzamos en segundo plano para no bloquear, pero esperamos el PID
    jules remote new --repo "$REPO" --session "Iteracion $i: $PROMPT_CONTENT" &
    JULES_PID=$!
    wait $JULES_PID
    
    # 4. ESPERA ACTIVA (POLLING)
    echo -e "${YELLOW}⏳ Esperando nueva rama de Jules...${NC}"
    FOUND_BRANCH=""
    RETRIES=0
    MAX_RETRIES=60 # 15 minutos aprox

    while [ $RETRIES -lt $MAX_RETRIES ]; do
        sleep 15
        
        git ls-remote --heads origin > .branches_now
        
        # Buscar rama nueva que no estaba antes
        NEW_BRANCH_LINE=$(grep -vFf .branches_before .branches_now | grep "refs/heads/" | head -n 1)
        
        if [ ! -z "$NEW_BRANCH_LINE" ]; then
            RAW_REF=$(echo "$NEW_BRANCH_LINE" | awk '{print $2}')
            FOUND_BRANCH=${RAW_REF#"refs/heads/"}
            
            # Filtros de seguridad
            if [[ "$FOUND_BRANCH" != "$BRANCH" && "$FOUND_BRANCH" != "main" ]]; then
                echo -e "${GREEN}🚀 Rama detectada: $FOUND_BRANCH${NC}"
                break
            fi
        fi
        echo -n "."
        RETRIES=$((RETRIES+1))
    done

    # 5. LÓGICA DE APLICACIÓN AUTOMÁTICA
    if [ ! -z "$FOUND_BRANCH" ]; then
        echo -e "\n${BLUE}📥 Aplicando cambios (Bulldozer Auto-Mode)...${NC}"
        
        # Traemos la referencia
        git fetch origin "$FOUND_BRANCH" > /dev/null 2>&1
        
        # SOBRESCRIBIMOS los archivos locales con los de Jules
        # Esto evita conflictos de merge. "Lo que dice Jules va a misa".
        git checkout "origin/$FOUND_BRANCH" -- .
        
        # Auto-Commit
        echo -e "${BLUE}💾 Guardando cambios en local...${NC}"
        git add .
        git commit -m "Jules Auto: Cambios importados de $FOUND_BRANCH (Iteración $i)"
        
        # Auto-Push (CRÍTICO PARA LA SIGUIENTE ITERACIÓN)
        echo -e "${GREEN}📤 Subiendo a origin/$BRANCH...${NC}"
        git push origin $BRANCH
        
        if [ $? -eq 0 ]; then
            echo -e "${GREEN}✅ Iteración $i completada y sincronizada.${NC}"
            
            # Limpieza: Borrar la rama temporal de Jules para no acumular basura
            echo -e "${YELLOW}🧹 Borrando rama temporal remota...${NC}"
            git push origin --delete "$FOUND_BRANCH" > /dev/null 2>&1
        else
            echo -e "${RED}❌ Error al hacer push. El script se detendrá.${NC}"
            exit 1
        fi
        
    else
        echo -e "\n${RED}❌ Jules no creó rama a tiempo. Saltando iteración...${NC}"
    fi
    
    echo -e "${BLUE}🏁 Fin de ciclo $i. Iniciando siguiente en 5s...${NC}\n"
    sleep 5
done