import unittest
from unittest.mock import patch, MagicMock
import requests
import os

# The new location of the function to test
from src.sentiment.fetchers.stocktwits_fetcher import get_sentiment_score, STOCKTWITS_API_URL

class TestStocktwitsFetcher(unittest.TestCase):

    @patch.dict('os.environ', {'STOCKTWITS_ACCESS_TOKEN': 'fake_token'})
    @patch('requests.get')
    def test_get_sentiment_score_success(self, mock_requests_get):
        """Test a successful fetch and VADER analysis of messages."""
        # Arrange
        mock_response = MagicMock()
        mock_json = {
            "messages": [
                {"body": "This is a great bullish message for $BTC.X"}, # Positive
                {"body": "I am selling all my $BTC.X, very very bearish."} # Negative
            ]
        }
        mock_response.json.return_value = mock_json
        mock_response.raise_for_status = MagicMock()
        mock_requests_get.return_value = mock_response

        asset_symbol = "BTC.X"

        # Act
        score = get_sentiment_score(asset_symbol=asset_symbol)

        # Assert
        self.assertIsNotNone(score)
        self.assertIsInstance(score, float)
        # VADER score for "great bullish" is positive, "very very bearish" is negative.
        # The average should be close to zero, but not exactly zero.
        self.assertNotEqual(score, 0.0)

    @patch.dict('os.environ', {'STOCKTWITS_ACCESS_TOKEN': 'fake_token'})
    @patch('requests.get')
    def test_get_sentiment_score_no_messages(self, mock_requests_get):
        """Test that a neutral score of 0.0 is returned for no messages."""
        # Arrange
        mock_response = MagicMock()
        mock_json = {"messages": []}
        mock_response.json.return_value = mock_json
        mock_response.raise_for_status = MagicMock()
        mock_requests_get.return_value = mock_response

        # Act
        score = get_sentiment_score(asset_symbol="DOGE.X")

        # Assert
        self.assertEqual(score, 0.0)

    @patch.dict('os.environ', {'STOCKTWITS_ACCESS_TOKEN': 'fake_token'})
    @patch('requests.get')
    def test_get_sentiment_score_api_error(self, mock_requests_get):
        """Test that None is returned on API request exception."""
        # Arrange
        mock_requests_get.side_effect = requests.exceptions.RequestException("API is down")

        # Act
        score = get_sentiment_score(asset_symbol="ETH.X")

        # Assert
        self.assertIsNone(score)

    def test_get_sentiment_score_no_token(self):
        """Test that None is returned if the access token is not configured."""
        # Arrange - no os.environ patch

        # Act
        score = get_sentiment_score(asset_symbol="BTC.X")

        # Assert
        self.assertIsNone(score)

if __name__ == '__main__':
    unittest.main()
