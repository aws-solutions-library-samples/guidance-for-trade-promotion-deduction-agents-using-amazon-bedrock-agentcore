#!/usr/bin/env python3
"""
AgentCore-compatible Data Agent
"""
import os
import json
from bedrock_agentcore.runtime import BedrockAgentCoreApp
from strands import Agent
from strands.models import BedrockModel
from agents.data_agent.data_agent import data_agent

app = BedrockAgentCoreApp()

def load_prompt(file_path):
    with open(file_path, 'r') as file:
        return file.read()

def load_config(file_path):
    with open(file_path, 'r') as file:
        return json.load(file)

agent_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'agents', 'data_agent')
DATA_PROMPT = load_prompt(os.path.join(agent_dir, 'data_prompt.txt'))
CONFIG = load_config(os.path.join(agent_dir, 'config.json'))

@app.entrypoint
def data_agent_handler(s3_document_package_uri: str) -> str:
    """
    AgentCore entrypoint for data extraction and processing.
    """
    try:
        result = data_agent(s3_document_package_uri)
        return str(result)
    except Exception as e:
        return f"Error in data agent: {str(e)}"

if __name__ == "__main__":
    app.run()
