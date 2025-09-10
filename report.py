import sqlite3
import pandas as pd

DB_FILE = "data/tiburon_lair.db"

def generate_report():
    """
    Generates a simple report from the trade log.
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

        print("\nAnálisis de Resultados:")
        print("El 'outcome' de todas las operaciones es 'PENDING'.")
        print("El sistema de backtest actual no implementa el cierre de operaciones ni la evaluación de ganancias/pérdidas.")
        print("Por lo tanto, no es posible calcular métricas de rendimiento como la tasa de acierto o el P/L.")

        print("\n--- FIN DEL INFORME ---")

    except Exception as e:
        print(f"Error al generar el informe: {e}")

if __name__ == "__main__":
    generate_report()
