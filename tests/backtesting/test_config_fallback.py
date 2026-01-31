import pytest
from unittest.mock import MagicMock, patch
from src.backtesting.engine import BacktestConfigManager

@patch('src.backtesting.engine.ConfigManager')
def test_config_fallback(mock_config_manager_class):
    # Setup mock for the real singleton
    mock_real_config = MagicMock()
    mock_config_manager_class.return_value = mock_real_config

    # Setup real config default return
    mock_real_config.get_optimized_parameters.return_value = {"rsi_len": 14} # Default

    # Initialize wrapper
    config = BacktestConfigManager(db_path=":memory:")

    # 1. Test without overrides (Pass-through)
    assert config.get_optimized_parameters("Uptrend") == {"rsi_len": 14}
    mock_real_config.get_optimized_parameters.assert_called_with("Uptrend")

    # 2. Test with overrides for a different regime
    overrides = {"Downtrend": {"rsi_len": 9}}
    config.set_override("optimized_parameters", overrides)

    # Should get override for Downtrend
    assert config.get_optimized_parameters("Downtrend") == {"rsi_len": 9}

    # Should STILL get default for Uptrend (Fallback logic fix)
    # Reset mock to ensure it's called again
    mock_real_config.get_optimized_parameters.reset_mock()
    mock_real_config.get_optimized_parameters.return_value = {"rsi_len": 14}

    assert config.get_optimized_parameters("Uptrend") == {"rsi_len": 14}
    mock_real_config.get_optimized_parameters.assert_called_with("Uptrend")
