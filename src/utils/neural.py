import os
import datetime
import logging

logger = logging.getLogger(__name__)

def process_neural_link(llm_analyzer, filepath: str = "NEURAL_LINK.md", context_data: dict = None):
    """
    Checks NEURAL_LINK.md. If the last message is from the user, generates a response
    using the LLM and appends it to the file.

    Args:
        llm_analyzer: Instance of LLMAnalyzer to generate responses.
        filepath: Path to the markdown file.
        context_data: Optional dictionary with system status/market data to inform the response.
    """
    if not os.path.exists(filepath):
        return

    try:
        with open(filepath, "r", encoding="utf-8") as f:
            lines = f.readlines()

        if not lines:
            return

        # Check last non-empty line to see if we already replied
        last_line = ""
        for line in reversed(lines):
            stripped = line.strip()
            if stripped:
                last_line = stripped
                break

        # Check if system has already responded
        if last_line.startswith("> **TIBURÓN:**") or "[SYSTEM ACKNOWLEDGMENT]" in last_line:
            return

        # Check if it's just instructions (no user input yet)
        if "INSTRUCCIONES PARA EL HUMANO" in last_line:
            return
        if "Escribe libremente debajo de la línea" in last_line:
            return

        # Extract the user message.
        # Strategy: Read from the bottom up until we hit a system message, the divider "---", or the instructions header.
        user_message_parts = []
        for line in reversed(lines):
            stripped = line.strip()
            if "INSTRUCCIONES PARA EL HUMANO" in line or "> **TIBURÓN:**" in line or "[SYSTEM ACKNOWLEDGMENT]" in line or line.startswith("---"):
                break
            if stripped:
                user_message_parts.insert(0, stripped)

        user_message = "\n".join(user_message_parts)

        if not user_message:
            return

        logger.info(f"🧠 NEURAL LINK: User input detected ('{user_message[:30]}...'). Generating response...")

        # Analyze for Core Memory keywords
        keywords = ["remember this", "recordar esto", "priority", "prioridad", "importante", "important", "memoria", "memory"]
        is_pinned = any(k in user_message.lower() for k in keywords)

        # Save User Message to DB (Hippocampus)
        llm_analyzer.save_thought(user_message, source="NEURAL_LINK_USER", is_pinned=is_pinned)

        # Generate Response
        context_summary = str(context_data) if context_data else "Estado: ACTIVO"
        response = llm_analyzer.generate_neural_response(user_message, context_summary)

        # Save Bot Response to DB
        llm_analyzer.save_thought(response, source="NEURAL_LINK_BOT", is_pinned=False)

        timestamp = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")
        formatted_response = f"\n\n> **TIBURÓN:** {response}\n> *{timestamp}*\n"

        with open(filepath, "a", encoding="utf-8") as f:
            f.write(formatted_response)

        logger.info(f"Neural Link replied at {timestamp}.")

    except Exception as e:
        logger.error(f"Failed to process Neural Link: {e}")
