"""Shared model configuration loader for trade-promotion-deduction agents."""
import os
import json

_SOURCE_DIR = os.path.dirname(os.path.abspath(__file__))
_MODEL_CONFIG_PATH = os.path.join(_SOURCE_DIR, 'model_config.json')

def _load_json(path):
    with open(path, 'r') as f:
        return json.load(f)

def get_model_id(agent_config=None):
    """Resolve model ID: env var BEDROCK_MODEL_ID → agent config → shared default."""
    env_id = os.environ.get('BEDROCK_MODEL_ID')
    if env_id:
        return env_id
    if agent_config and 'model_id' in agent_config.get('model', {}):
        return agent_config['model']['model_id']
    return _load_json(_MODEL_CONFIG_PATH)['default_model_id']
