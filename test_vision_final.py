
import os
import sys
import logging
import pandas as pd
from src.signals.llm_analysis import LLMAnalyzer
from src.signals.vision import VisualCortex
from src.data.mexc_fetcher import get_mexc_candles
from src.config.logger import setup_logger

setup_logger()
logger = logging.getLogger("VisionTest")

def test_final_vision():
    print("\n--- TEST DE VISIÓN FINAL (POST-REINICIO) ---")
    llm = LLMAnalyzer()
    vc = VisualCortex(llm_analyzer=llm)
    
    # 1. Obtener datos reales
    print("📥 Descargando velas de BTC...")
    df = get_mexc_candles("BTCUSDT", interval="1h", limit=100)
    
    if df.empty:
        print("❌ Error: No se pudieron obtener datos.")
        return

    # 2. Analizar
    print(f"🖼️ Enviando gráfico de {len(df)} velas a Llava...")
    result = vc.analyze_pattern(df, "BTCUSDT")
    
    # 3. Mostrar resultado
    print("\n" + "="*40)
    print("🧠 RESPUESTA DE LA IA VISUAL:")
    print(f"🔹 Patrón: {result.get('pattern', '???')}")
    print(f"🔹 Señal: {result.get('signal', 0)}")
    
    conf = result.get('confidence', 0)
    if isinstance(conf, (int, float)):
        print(f"🔹 Confianza: {conf * 100:.1f}%")
    else:
        print(f"🔹 Confianza: {conf}")
        
    print(f"🔹 Análisis: {result.get('reasoning', 'Sin respuesta')}")
    print("="*40 + "\n")

if __name__ == "__main__":
    test_final_vision()
