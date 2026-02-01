import unittest
import os
import shutil
from unittest.mock import MagicMock
from src.utils.neural import process_neural_link

class TestNeuralChat(unittest.TestCase):
    def setUp(self):
        self.test_file = "TEST_NEURAL_LINK.md"
        # Create a dummy file with instructions
        with open(self.test_file, "w", encoding="utf-8") as f:
            f.write("# NEURAL LINK\n\n### INSTRUCCIONES PARA EL HUMANO:\nEscribe libremente debajo de la línea.\n")

        self.mock_llm = MagicMock()
        self.mock_llm.generate_neural_response.return_value = "Entendido. Ejecutando protocolo."

    def tearDown(self):
        if os.path.exists(self.test_file):
            os.remove(self.test_file)

    def test_no_user_input(self):
        """Should not respond if only instructions are present."""
        process_neural_link(self.mock_llm, filepath=self.test_file)
        self.mock_llm.generate_neural_response.assert_not_called()

    def test_user_input_triggers_response(self):
        """Should respond to new user input."""
        with open(self.test_file, "a", encoding="utf-8") as f:
            f.write("\nHola Tiburon, como esta el mercado?\n")

        process_neural_link(self.mock_llm, filepath=self.test_file)

        self.mock_llm.generate_neural_response.assert_called_once()
        args = self.mock_llm.generate_neural_response.call_args[0]
        self.assertIn("Hola Tiburon", args[0])

        with open(self.test_file, "r", encoding="utf-8") as f:
            content = f.read()

        self.assertIn("> **TIBURÓN:** Entendido. Ejecutando protocolo.", content)

    def test_system_already_responded(self):
        """Should not respond if the last message is from the system."""
        with open(self.test_file, "a", encoding="utf-8") as f:
            f.write("\nHola\n\n> **TIBURÓN:** Ya respondi.\n")

        process_neural_link(self.mock_llm, filepath=self.test_file)
        self.mock_llm.generate_neural_response.assert_not_called()

    def test_legacy_acknowledgment_ignored(self):
        """Should respond if previous ack was legacy but new user text exists."""

        with open(self.test_file, "a", encoding="utf-8") as f:
            f.write("\nUser Message 1\n[SYSTEM ACKNOWLEDGMENT]\nUser Message 2\n")

        process_neural_link(self.mock_llm, filepath=self.test_file)
        self.mock_llm.generate_neural_response.assert_called_once()

    def test_multiline_user_message(self):
        with open(self.test_file, "a", encoding="utf-8") as f:
            f.write("\nLine 1\nLine 2\n")

        process_neural_link(self.mock_llm, filepath=self.test_file)
        args = self.mock_llm.generate_neural_response.call_args[0]
        self.assertIn("Line 1\nLine 2", args[0])

if __name__ == '__main__':
    unittest.main()
