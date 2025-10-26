#!/usr/bin/env python3
"""
AgentCore-compatible Trade Promotion Deduction Orchestrator Agent
"""
import os
import json
from bedrock_agentcore.runtime import BedrockAgentCoreApp
from strands import Agent, tool
from strands.models import BedrockModel

app = BedrockAgentCoreApp()

@tool
def data_agent(s3_document_package_uri: str) -> str:
    """Extract and process deduction data from S3 document package."""
    print("[ORCHESTRATOR] 🔄 INVOKING: Data Agent")
    import sys
    sys.path.append(os.path.join(os.path.dirname(__file__), 'agents', 'data_agent'))
    from data_agent import data_agent as data_fn
    result = data_fn(s3_document_package_uri)
    print(f"[ORCHESTRATOR] ✅ RECEIVED: Data Agent response")
    return str(result)

@tool
def matching_agent(deduction_id: str) -> str:
    """Perform three-way matching validation for a deduction."""
    print(f"[ORCHESTRATOR] 🔄 INVOKING: Matching Agent")
    import sys
    sys.path.append(os.path.join(os.path.dirname(__file__), 'agents', 'matching_agent'))
    from matching_agent import matching_agent as matching_fn
    result = matching_fn(deduction_id)
    print(f"[ORCHESTRATOR] ✅ RECEIVED: Matching Agent response")
    return str(result)

@tool
def categorization_agent(matched_data: str) -> str:
    """Categorize a matched deduction based on promotion type and terms."""
    print("[ORCHESTRATOR] 🔄 INVOKING: Categorization Agent")
    import sys
    sys.path.append(os.path.join(os.path.dirname(__file__), 'agents', 'categorization_agent'))
    from categorization_agent import categorization_agent as categorization_fn
    result = categorization_fn(matched_data)
    print(f"[ORCHESTRATOR] ✅ RECEIVED: Categorization Agent response")
    return str(result)

def load_prompt(file_path):
    with open(file_path, 'r') as file:
        return file.read()

def load_config(file_path):
    with open(file_path, 'r') as file:
        return json.load(file)

agent_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'agents', 'orchestrator_agent')
ORCHESTRATOR_PROMPT = load_prompt(os.path.join(agent_dir, 'orchestrator_prompt.txt'))
CONFIG = load_config(os.path.join(agent_dir, 'config.json'))

@app.entrypoint
def orchestrator_handler(s3_document_package_uri: str) -> str:
    """AgentCore entrypoint for orchestrating the deduction processing workflow."""
    model_config = CONFIG["model"]
    model = BedrockModel(
        model_id=model_config["model_id"],
        temperature=model_config["temperature"],
        top_p=model_config["top_p"],
        max_tokens=model_config["max_tokens"]
    )
    
    orchestrator = Agent(
        system_prompt=ORCHESTRATOR_PROMPT,
        model=model,
        tools=[data_agent, matching_agent, categorization_agent]
    )
    
    query = f"Process trade promotion deduction document package from S3 URI: {s3_document_package_uri}"
    response = orchestrator(query)
    
    return str(response.message)

if __name__ == "__main__":
    app.run()
