import logging
import mplfinance as mpf
import pandas as pd
import io
import base64
import requests
import matplotlib.pyplot as plt
from src.signals.llm_analysis import LLMAnalyzer

logger = logging.getLogger(__name__)

class VisualCortex:
    """
    The Visual Cortex of the bot. 
    Generates charts from market data and uses a Vision-LLM (Llava) to detect patterns.
    """
    def __init__(self, llm_analyzer: LLMAnalyzer):
        self.llm = llm_analyzer
        self.vision_model = "moondream"

    def analyze_pattern(self, df: pd.DataFrame, symbol: str) -> dict:
        """
        Generates a candlestick chart and sends it to the vision model.
        Returns a dict with pattern, signal, confidence and reasoning.
        """
        if df.empty or len(df) < 20:
            return {"pattern": "Insufficient Data", "signal": "NEUTRAL", "signal_value": 0, "confidence": 0, "reasoning": "Not enough candles."}

        # 1. Generate Chart (last 60 candles)
        plot_df = df.tail(60).copy()
        
        # Ensure column names are correct for mplfinance
        plot_df.columns = [c.capitalize() for t in [plot_df.columns] for c in t]
        if 'Timestamp' in plot_df.columns:
            plot_df.set_index(pd.to_datetime(plot_df['Timestamp'], unit='ms'), inplace=True)

        # Create plot without showing it
        mc = mpf.make_marketcolors(up='g', down='r', inherit=True)
        s  = mpf.make_mpf_style(marketcolors=mc)
        
        # Plot to a buffer
        # 2. Encode to Base64 with reduced size to avoid model collapse
        buf = io.BytesIO()
        mpf.plot(plot_df, type='candle', style=s, volume=True, 
                 title=f"\n{symbol} Analysis", savefig=dict(fname=buf, format='png', dpi=70))
        buf.seek(0)
        img_b64 = base64.b64encode(buf.read()).decode('utf-8')
        plt.close('all') # Cleanup memory

        # Simple prompt optimized for Moondream (QA style works better than complex JSON instructions)
        prompt = f"Describe the trend in this candlestick chart for {symbol}. Is it going up (bullish), down (bearish), or sideways?"

        try:
            payload = {
                "model": self.vision_model,
                "prompt": prompt,
                "images": [img_b64],
                "stream": False
            }
            
            url = "http://localhost:11434/api/generate"
            logger.debug(f"Sending vision request to {url} with model {self.vision_model}")
            
            response = requests.post(url, json=payload, timeout=120)
            
            if response.status_code == 404:
                logger.warning(f"Visual Cortex: Model {self.vision_model} not found.")
                return {"pattern": "Model Missing", "signal": "NEUTRAL", "signal_value": 0, "confidence": 0}
            
            response.raise_for_status()
            raw_text = response.json().get("response", "").strip()
            logger.debug(f"DEBUG: Moondream Output: {raw_text}")
            
            # Manual parsing of Moondream's natural language response
            signal = "NEUTRAL"
            confidence = 0.5
            lower_text = raw_text.lower()
            
            if "up" in lower_text or "bullish" in lower_text or "rising" in lower_text:
                signal = "BULLISH"
                confidence = 0.8
            elif "down" in lower_text or "bearish" in lower_text or "falling" in lower_text:
                signal = "BEARISH"
                confidence = 0.8
            
            analysis = {
                "pattern": "Trend Analysis", 
                "signal": signal, 
                "signal_value": 1 if signal == "BULLISH" else (-1 if signal == "BEARISH" else 0),
                "confidence": confidence, 
                "reasoning": raw_text
            }
            
            logger.info(f"👁️ Visual Result: {analysis.get('signal')} - {raw_text[:50]}...")
            return analysis

        except Exception as e:
            logger.error(f"Visual Cortex analysis failed: {e}")
            return {"pattern": "Error", "signal": "NEUTRAL", "signal_value": 0, "confidence": 0, "reasoning": str(e)}
