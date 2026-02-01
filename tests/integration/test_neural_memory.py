import pytest
import os
import sqlite3
import time
from unittest.mock import MagicMock, patch
from src.signals.llm_analysis import LLMAnalyzer
from src.database.manager import initialize_database, get_recent_neural_memories

TEST_DB = "data/test_neural_memory.db"
TEST_LINK = "TEST_NEURAL_LINK.md"

@pytest.fixture
def setup_environment():
    # Setup
    if os.path.exists(TEST_DB):
        os.remove(TEST_DB)
    if os.path.exists(TEST_LINK):
        os.remove(TEST_LINK)

    initialize_database(TEST_DB)

    # Create initial NEURAL_LINK
    with open(TEST_LINK, "w") as f:
        f.write("Initial Thought")

    yield

    # Teardown
    if os.path.exists(TEST_DB):
        os.remove(TEST_DB)
    if os.path.exists(TEST_LINK):
        os.remove(TEST_LINK)

@patch("src.signals.llm_analysis.ConfigManager")
def test_neural_memory_persistence(mock_config_manager_cls, setup_environment):
    # Configure Mock
    mock_config = MagicMock()
    mock_config.get_database_path.return_value = TEST_DB
    # Mock LLM config to avoid API calls or errors during init
    mock_config.get_llm_config.return_value = {"provider": "ollama", "model": "test"}
    mock_config_manager_cls.return_value = mock_config

    # Initialize Analyzer
    # We mock the provider initialization to avoid network calls
    with patch.object(LLMAnalyzer, '_initialize_provider') as mock_init_provider:
        mock_init_provider.return_value = MagicMock()
        analyzer = LLMAnalyzer()
        analyzer.neural_link_path = TEST_LINK

    # 1. First Run: Should read file and save to DB
    context = analyzer._get_neural_link_context()

    assert "USER: Initial Thought" in context

    # Verify DB
    memories = get_recent_neural_memories(db_file=TEST_DB)
    assert len(memories) == 1
    assert memories[0]['content'] == "Initial Thought"

    # 2. Second Run (No Change): Should NOT save duplicate
    # We wait a split second to ensure timestamp would be different if it were saved
    time.sleep(1.1)
    context = analyzer._get_neural_link_context()

    memories = get_recent_neural_memories(db_file=TEST_DB)
    assert len(memories) == 1 # Still 1

    # 3. Third Run (Change Content): Should save new entry
    with open(TEST_LINK, "w") as f:
        f.write("Second Thought")

    context = analyzer._get_neural_link_context()

    memories = get_recent_neural_memories(db_file=TEST_DB)
    assert len(memories) == 2
    assert memories[0]['content'] == "Second Thought" # Latest first
    assert memories[1]['content'] == "Initial Thought"

    # Verify Context String contains both
    assert "USER: Initial Thought" in context
    assert "USER: Second Thought" in context
