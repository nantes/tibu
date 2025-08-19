from vaderSentiment.vaderSentiment import SentimentIntensityAnalyzer

# Define a custom lexicon with scores for financial/crypto terms
CRYPTO_LEXICON = {
    'rally': 3.0,
    'soaring': 3.0,
    'highs': 2.0,
    'moon': 3.5,
    'bullish': 3.0,
    'bearish': -3.0,
    'crashing': -3.0,
    'disaster': -3.0,
    'plummeting': -3.0,
    'dumping': -2.5,
}

# Create a single, reusable analyzer instance with the custom lexicon
_analyzer = SentimentIntensityAnalyzer()
_analyzer.lexicon.update(CRYPTO_LEXICON)

def analyze_sentiment(text: str) -> float:
    """
    Analyzes the sentiment of a given text using a VADER analyzer
    customized with a crypto/financial lexicon.

    :param text: The text string to analyze.
    :return: A float representing the compound sentiment score.
             Ranges from -1 (most negative) to +1 (most positive).
    """
    if not isinstance(text, str):
        return 0.0

    sentiment_dict = _analyzer.polarity_scores(text)
    return sentiment_dict['compound']
