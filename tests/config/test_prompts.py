import pytest
import os
import json
from unittest.mock import patch, mock_open, MagicMock
from src.config.manager import ConfigManager

def test_get_prompt_loads_from_real_file():
    """
    Integration test: Verifies that ConfigManager actually loads the prompts.json file
    we created in the repository.
    """
    # Reset singleton to ensure it loads real files
    ConfigManager._instance = None
    ConfigManager._config = None
    if hasattr(ConfigManager, '_prompts'):
        del ConfigManager._prompts
        
    cm = ConfigManager()

    # Force reload if empty (though it should be loaded on first init)
    if not hasattr(cm, '_prompts') or not cm._prompts:
        # If it was initialized before prompts.json existed (unlikely in this run),
        # we might need to simulate re-init or just check if it works now.
        # But in a clean pytest run, it should init once.
        pass

    prompt = cm.get_prompt("risk_analyst")

    # Verify it returns the string and contains expected variables
    assert isinstance(prompt, str)
    assert len(prompt) > 0
    assert "$asset" in prompt
    assert "GESTOR DE RIESGOS" in prompt

def test_get_prompt_default():
    cm = ConfigManager()
    prompt = cm.get_prompt("non_existent_key_12345", default_text="DEFAULT_VALUE")
    assert prompt == "DEFAULT_VALUE"

def test_get_prompt_keys():
    cm = ConfigManager()
    expected_keys = [
        "risk_analyst",
        "growth_analyst",
        "portfolio_manager",
        "simple_analyst",
        "sentiment_analyst"
    ]

    for key in expected_keys:
        prompt = cm.get_prompt(key)
        assert prompt is not None, f"Prompt for {key} should not be None"
        assert prompt != "", f"Prompt for {key} should not be empty"
