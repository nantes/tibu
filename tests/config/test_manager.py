import unittest
from unittest.mock import patch, mock_open
import json
from src.config import manager

class TestConfigManager(unittest.TestCase):

    def test_is_paper_trading_mode(self):
        """Test the paper trading mode check."""
        # Test when flag is true
        with patch('src.config.manager.load_weights', return_value={'paper_trading_mode': True}):
            self.assertTrue(manager.is_paper_trading_mode())

        # Test when flag is false
        with patch('src.config.manager.load_weights', return_value={'paper_trading_mode': False}):
            self.assertFalse(manager.is_paper_trading_mode())

        # Test when flag is missing (should default to True for safety)
        with patch('src.config.manager.load_weights', return_value={'weights': {}}):
            self.assertTrue(manager.is_paper_trading_mode())

    def test_load_weights_success(self):
        """Test successful loading of weights from a JSON file."""
        mock_data = json.dumps({'signal_technical': 1.5})
        with patch('builtins.open', mock_open(read_data=mock_data)) as mock_file:
            weights = manager.load_weights()
            mock_file.assert_called_once_with(manager.CONFIG_FILE_PATH, 'r')
            self.assertEqual(weights['signal_technical'], 1.5)

    def test_load_weights_file_not_found(self):
        """Test that default weights are returned if the file is not found."""
        with patch('builtins.open', side_effect=FileNotFoundError):
            weights = manager.load_weights()
            self.assertEqual(weights['signal_technical'], 1.0)

    @patch('src.config.manager.json.dump')
    def test_save_weights(self, mock_json_dump):
        """Test successful saving of weights by checking json.dump call."""
        weights_to_save = {'signal_technical': 1.2}
        # We still need to mock open to prevent actual file I/O
        with patch('builtins.open', mock_open()) as mock_file:
            manager.save_weights(weights_to_save)

            # Assert that open was called for writing
            mock_file.assert_called_once_with(manager.CONFIG_FILE_PATH, 'w')

            # Assert that json.dump was called with the correct arguments
            self.assertTrue(mock_json_dump.called)
            # Get the arguments passed to json.dump
            # args[0] is the data, args[1] is the file handle
            call_args = mock_json_dump.call_args[0]
            self.assertEqual(call_args[0], weights_to_save)
            # Check if the second argument is the file handle from mock_open
            self.assertEqual(call_args[1], mock_file())

if __name__ == '__main__':
    unittest.main()
