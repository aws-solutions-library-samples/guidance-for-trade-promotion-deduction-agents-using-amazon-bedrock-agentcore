#!/usr/bin/env python3
"""
AgentCore-compatible Matching Agent
"""
import os
import json
from bedrock_agentcore.runtime import BedrockAgentCoreApp
from strands import Agent
from strands.models import BedrockModel
from agents.matching_agent.matching_agent import matching_agent

app = BedrockAgentCoreApp()

def load_prompt(file_path):
    with open(file_path, 'r') as file:
        return file.read()

def load_config(file_path):
    with open(file_path, 'r') as file:
        return json.load(file)

agent_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'agents', 'matching_agent')
MATCHING_PROMPT = load_prompt(os.path.join(agent_dir, 'matching_prompt.txt'))
CONFIG = load_config(os.path.join(agent_dir, 'config.json'))

@app.entrypoint
def matching_agent_handler(deduction_data: str) -> str:
    """
    AgentCore entrypoint for three-way matching validation.
    """
    try:
        result = matching_agent(deduction_data)
        return str(result)
    except Exception as e:
        return f"Error in matching agent: {str(e)}"

if __name__ == "__main__":
    app.run()
