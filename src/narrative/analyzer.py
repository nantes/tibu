from ..sentiment import news_fetcher

def analyze_narratives(narratives: list) -> dict:
    """
    Analyzes the prominence of different narratives based on news article counts.

    :param narratives: A list of strings, where each string is a narrative keyword.
    :return: A dictionary with narratives as keys and their news counts as values,
             sorted in descending order of counts.
    """
    narrative_counts = {}

    print("\nAnalyzing narrative prominence...")
    for narrative in narratives:
        print(f"  - Searching for '{narrative}'...")
        # We use a small page_size because we only care about totalResults, not the articles themselves.
        news_data = news_fetcher.get_crypto_news(query=narrative, page_size=1)
        count = news_data.get('totalResults', 0)
        narrative_counts[narrative] = count

    # Sort the dictionary by value (count) in descending order
    sorted_narratives = dict(sorted(narrative_counts.items(), key=lambda item: item[1], reverse=True))

    return sorted_narratives
