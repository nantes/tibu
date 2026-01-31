#!/usr/bin/env python3
import sys
import os
import logging
from src.oracle.tiburon_oracle import TiburonOracle

# Configure logging to suppress noisy logs from other modules
logging.basicConfig(level=logging.WARNING, format='%(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger("OracleCLI")
logger.setLevel(logging.INFO)

def main():
    if len(sys.argv) < 2:
        print("Usage: python -m src.scripts.ask_oracle \"Your question here\"")
        print("Example: python -m src.scripts.ask_oracle \"What was the last trade outcome?\"")
        sys.exit(1)

    question = sys.argv[1]

    print(f"\n🔮 Asking the Oracle: {question}...\n")

    try:
        oracle = TiburonOracle()
        answer = oracle.ask(question)
        print("--------------------------------------------------")
        print(f"🦈 Oracle says:\n{answer}")
        print("--------------------------------------------------")
    except Exception as e:
        logger.error(f"Failed to consult the Oracle: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()
