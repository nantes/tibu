import unittest
from unittest.mock import patch, MagicMock
import requests

from src.sentiment.social_fetcher import SocialFetcher, STOCKTWITS_API_URL

class TestSocialFetcher(unittest.TestCase):

    @patch('requests.get')
    def test_fetch_social_messages_success(self, mock_requests_get):
        """Test a successful fetch of messages from the Stocktwits API."""
        # Arrange
        mock_response = MagicMock()
        mock_json = {
            "messages": [
                {"body": "This is a bullish message for $BTC.X"},
                {"body": "I am selling all my $BTC.X, very bearish."},
                # Message without a body key
                {"user": "some_user"}
            ]
        }
        mock_response.json.return_value = mock_json
        mock_response.raise_for_status = MagicMock()
        mock_requests_get.return_value = mock_response

        fetcher = SocialFetcher()
        asset_symbol = "BTC.X"
        expected_url = STOCKTWITS_API_URL.format(symbol=asset_symbol)

        # Act
        messages = fetcher.fetch_social_messages_for_asset(asset_symbol)

        # Assert
        mock_requests_get.assert_called_once_with(url=expected_url, params={'limit': 30}, timeout=15)
        self.assertEqual(len(messages), 2)
        self.assertIn("This is a bullish message for $BTC.X", messages)
        self.assertIn("I am selling all my $BTC.X, very bearish.", messages)

    @patch('requests.get')
    def test_fetch_no_messages_found(self, mock_requests_get):
        """Test the case where the API returns an empty list of messages."""
        # Arrange
        mock_response = MagicMock()
        mock_json = {"messages": []}
        mock_response.json.return_value = mock_json
        mock_response.raise_for_status = MagicMock()
        mock_requests_get.return_value = mock_response

        fetcher = SocialFetcher()
        asset_symbol = "DOGE.X"

        # Act
        messages = fetcher.fetch_social_messages_for_asset(asset_symbol)

        # Assert
        self.assertEqual(len(messages), 0)

    @patch('requests.get')
    def test_fetch_api_request_exception(self, mock_requests_get):
        """Test that an empty list is returned on a request exception."""
        # Arrange
        mock_requests_get.side_effect = requests.exceptions.RequestException("API is down")
        fetcher = SocialFetcher()
        asset_symbol = "ETH.X"

        # Act
        messages = fetcher.fetch_social_messages_for_asset(asset_symbol)

        # Assert
        self.assertEqual(len(messages), 0)

    @patch('requests.get')
    def test_fetch_malformed_response(self, mock_requests_get):
        """Test that an empty list is returned on a malformed JSON response."""
        # Arrange
        mock_response = MagicMock()
        # Response missing the 'messages' key
        mock_json = {"data": []}
        mock_response.json.return_value = mock_json
        mock_response.raise_for_status = MagicMock()
        mock_requests_get.return_value = mock_response

        fetcher = SocialFetcher()
        asset_symbol = "ADA.X"

        # Act
        messages = fetcher.fetch_social_messages_for_asset(asset_symbol)

        # Assert
        self.assertEqual(len(messages), 0)

    def test_fetch_with_no_symbol(self):
        """Test that calling fetch with no symbol returns an empty list."""
        # Arrange
        fetcher = SocialFetcher()

        # Act
        messages = fetcher.fetch_social_messages_for_asset("")

        # Assert
        self.assertEqual(len(messages), 0)

if __name__ == '__main__':
    unittest.main()
