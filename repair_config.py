import json
import os

config_content = {
    "database_path": "data/tiburon_lair.db",
    "target_slug": "bitcoin",
    "target_cashtag": "$BTC",
    "trading_mode": "swing",
    "timeframes": {
        "swing": {
            "primary": "1d",
            "secondary": "1h"
        },
        "intraday": {
            "primary": "1h",
            "secondary": "15m"
        }
    },
    "paper_trading_mode": True,
    "simulation_mode": True,
    "asset_mapping": {
        "bitcoin": {
            "mexc": "BTCUSDT",
            "bybit": "BTCUSDT",
            "cashtag": "$BTC",
            "stocktwits": "BTC.X"
        }
    },
    "simulation_mode_config": {
        "initial_balance_usdt": 10000.0
    },
    "mexc_recv_window": 5000,
    "sensory_health_threshold": 0.5,
    "circuit_breaker_failure_threshold": 0.3,
    "circuit_breaker_cooldown_seconds": 300,
    "volatility_min_threshold_pct": 0.005,
    "volatility_max_threshold_pct": 10.0,
    "sentiment": {
        "sources": [
            "santiment",
            "newsapi",
            "cryptopanic",
            "coingecko"
        ],
        "fusion_weights": {
            "santiment": 0.5,
            "newsapi": 0.25,
            "cryptopanic": 0.15,
            "coingecko": 0.1
        },
        "cryptopanic": {
            "filter": "hot",
            "fetch_interval_seconds": 28800
        },
        "coingecko": {
            "fetch_interval_seconds": 3600
        },
        "frenzy_threshold": 2.0,
        "frenzy_multiplier": 1.5,
        "baseline_window": 200,
        "extreme_threshold": 0.8
    },
    "whale_alert": {
        "enabled": False,
        "min_value_usd": 500000,
        "fetch_interval_seconds": 3600
    },
    "notifications": {
        "telegram": {
            "enabled": True,
            "bot_token": "REDACTED",
            "chat_id": "REDACTED"
        },
        "discord": {
            "enabled": False,
            "webhook_url": ""
        }
    },
    "llm": {
        "enabled": True,
        "reasoning_mode": "simple",
        "provider": "ollama",
        "model": "qwen2.5:7b",
        "openai": {
            "api_key": "env:OPENAI_API_KEY",
            "model": "gpt-4o"
        },
        "anthropic": {
            "api_key": "env:ANTHROPIC_API_KEY",
            "model": "claude-3-opus-20240229"
        },
        "gemini": {
            "api_key": "env:GEMINI_API_KEY",
            "model": "gemini-1.5-pro-latest"
        },
        "ollama": {
            "base_url": "http://localhost:11434/api/generate",
            "model": "llama3"
        },
        "agent_roles": {
            "risk_analyst": {
                "provider": "ollama",
                "model": "qwen2.5:7b"
            },
            "growth_analyst": {
                "provider": "ollama",
                "model": "qwen2.5:7b"
            },
            "portfolio_manager": {
                "provider": "ollama",
                "model": "qwen2.5:7b"
            }
        }
    },
    "full_cycle_interval_seconds": 60,
    "light_cycle_enabled": True,
    "light_cycles_per_full_cycle": 10,
    "light_cycle_interval_seconds": 360,
    "risk_per_trade_pct": 0.01,
    "learning_rate": 0.05,
    "echo_similarity_threshold": 0.8,
    "fng_aggression_factor": 0.1,
    "weights": {
        "Uptrend": {
            "technical": 0.3,
            "sentiment": 0.2,
            "derivatives": 0.15,
            "onchain": 0.15,
            "vision": 0.1,
            "echo": 0.1
        },
        "Downtrend": {
            "technical": 0.25,
            "sentiment": 0.25,
            "derivatives": 0.2,
            "onchain": 0.1,
            "vision": 0.1,
            "echo": 0.1
        },
        "Sideways": {
            "technical": 0.2,
            "sentiment": 0.3,
            "derivatives": 0.1,
            "onchain": 0.2,
            "vision": 0.1,
            "echo": 0.1
        }
    },
    "strategy": {
        "name": "ConfluenceStrategy",
        "params": {
            "confluence_threshold": 0.1,
            "rsi_len": 15,
            "sma_len": 35,
            "bband_len": 19,
            "confluence_n_signals": 1
        }
    }
}

try:
    with open('config.json', 'w') as f:
        json.dump(config_content, f, indent=4)
    
    # Verification
    with open('config.json', 'r') as f:
        loaded = json.load(f)
    print("SUCCESS: config.json repaired and verified.")
except Exception as e:
    print(f"ERROR: Failed to repair config.json: {e}")