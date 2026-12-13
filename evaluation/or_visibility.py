"""OR scoring and configuration."""
from dataclasses import asdict
from or_current import Config as ORConfig, score_event, aggregate_events

def config_dict(config=None):
    return asdict(config or ORConfig())
