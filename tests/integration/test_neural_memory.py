import pytest
import os
import sqlite3
import time
from unittest.mock import MagicMock, patch
from src.signals.llm_analysis import LLMAnalyzer
from src.database.manager import initialize_database, get_recent_neural_memories

TEST_DB = "data/test_neural_memory.db"

@pytest.fixture
def setup_environment():
    import logging
    import time
    logging.shutdown()
    time.sleep(0.1)
    if os.path.exists(TEST_DB):
        try:
            os.remove(TEST_DB)
        except Exception:
            pass
    initialize_database(TEST_DB)
    yield
    logging.shutdown()
    time.sleep(0.1)
    if os.path.exists(TEST_DB):
        try:
            os.remove(TEST_DB)
        except Exception:
            pass

@patch("src.signals.llm_analysis.ConfigManager")
@patch("src.database.manager.time.time")
def test_neural_memory_flow(mock_time, mock_config_manager_cls, setup_environment):
    # Configure Time Mock
    base_time = 1000000.0
    mock_time.return_value = base_time

    # Configure Config Mock
    mock_config = MagicMock()
    mock_config.get_database_path.return_value = TEST_DB
    mock_config.get_llm_config.return_value = {"provider": "ollama", "model": "test"}
    mock_config_manager_cls.return_value = mock_config

    with patch.object(LLMAnalyzer, '_initialize_provider') as mock_init_provider:
        mock_init_provider.return_value = MagicMock()
        analyzer = LLMAnalyzer()

    # 1. Save and Retrieve Normal Thought
    analyzer.save_thought("Thought 1") # Time 1000000

    # We verify context manually calling retrieval (no mock time needed for retrieval query sorting, only insertion)
    context = analyzer._get_neural_link_context()
    assert "USER: Thought 1" in context

    # 2. Save Pinned Thought
    mock_time.return_value += 100 # Time 1000100
    analyzer.save_thought("Core Memory", is_pinned=True)

    # 3. Save many thoughts to push out old ones
    for i in range(10):
        mock_time.return_value += 100
        analyzer.save_thought(f"Noise {i}")

    context = analyzer._get_neural_link_context()

    # "Core Memory" must be present (Pinned)
    assert "Core Memory" in context
    assert "[PINNED]" in context

    # "Thought 1" should be gone (limit=5, and it's old)
    assert "Thought 1" not in context

    # Recent noise should be present
    assert "Noise 9" in context
