import os
import datetime
import logging

logger = logging.getLogger(__name__)

def acknowledge_neural_link(filepath: str = "NEURAL_LINK.md"):
    """
    Checks NEURAL_LINK.md and appends a system acknowledgment if the last message
    is from the user (i.e., not a system acknowledgment).
    """
    if not os.path.exists(filepath):
        return

    try:
        with open(filepath, "r", encoding="utf-8") as f:
            lines = f.readlines()

        if not lines:
            return

        # Check last non-empty line
        last_line = ""
        for line in reversed(lines):
            if line.strip():
                last_line = line.strip()
                break

        # If already acknowledged, do nothing
        if "[SYSTEM ACKNOWLEDGMENT]" in last_line:
            return

        # If it's just instructions, do nothing (check for the header)
        if "INSTRUCCIONES PARA EL HUMANO" in last_line:
            return

        # Append Acknowledgment
        timestamp = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")
        ack_message = f"\n> [SYSTEM ACKNOWLEDGMENT]: Transmission received at {timestamp}. Logic updating.\n"

        with open(filepath, "a", encoding="utf-8") as f:
            f.write(ack_message)

        logger.info(f"Neural Link acknowledged at {timestamp}.")

    except Exception as e:
        logger.error(f"Failed to acknowledge Neural Link: {e}")
