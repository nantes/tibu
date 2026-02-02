import sqlite3
import pandas as pd

DB_FILE = "data/tiburon_lair.db"

from src.trade_recorder.performance_analyzer import analyze_performance, update_kpi_file

def generate_report():
    """
    Generates a simple report from the trade log and performance metrics.
    """
    try:
        with sqlite3.connect(DB_FILE) as conn:
            df = pd.read_sql_query("SELECT * FROM trade_log", conn)

        if df.empty:
            print("--- INFORME DE CACERÍA ---")
            print("No se encontraron operaciones en el registro.")
            print("--------------------------")
            return

        print("--- INFORME DE CACERÍA ---")
        print(f"Total de decisiones de operación generadas: {len(df)}")

        decision_counts = df['decision'].value_counts()
        long_count = decision_counts.get('LONG', 0)
        short_count = decision_counts.get('SHORT', 0)

        print(f"\nDesglose de Decisiones:")
        print(f" - Decisiones de COMPRA (LONG): {long_count}")
        print(f" - Decisiones de VENTA (SHORT): {short_count}")

        # Integración de KPIs reales
        performance = analyze_performance(DB_FILE)

        # Persistir KPIs en archivo
        update_kpi_file(performance)
        print("(KPI.md actualizado automáticamente)")

        print("\nAnálisis de Resultados (KPIs):")
        if performance['total_trades'] > 0:
            print(f" - Trades Cerrados: {performance['total_trades']}")
            print(f" - Tasa de Acierto (Win Rate): {performance['win_rate']}%")

            print("\nWin Rate por Capa Sensorial:")
            for layer, metrics in performance['win_rate_by_layer'].items():
                print(f"   * {layer.capitalize()}: {metrics['win_rate']}% ({metrics['trades']} trades)")
        else:
            pending_count = len(df[df['outcome'] == 'PENDING'])
            print(f" - Trades Pendientes: {pending_count}")
            print("Aún no hay trades cerrados para calcular el Win Rate.")

        print("\n--- FIN DEL INFORME ---")

    except Exception as e:
        print(f"Error al generar el informe: {e}")

if __name__ == "__main__":
    generate_report()
