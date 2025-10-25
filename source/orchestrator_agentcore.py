#!/usr/bin/env python3
"""
AgentCore-compatible Trade Promotion Deduction Orchestrator Agent
"""
import os
import json
import boto3
from bedrock_agentcore.runtime import BedrockAgentCoreApp
from strands import Agent, tool
from strands.models import BedrockModel

# Agent runtime ARNs
DATA_AGENT_ARN = "arn:aws:bedrock-agentcore:us-east-1:782267171941:runtime/data_agent_agentcore-bB8xO4DNeY"
MATCHING_AGENT_ARN = "arn:aws:bedrock-agentcore:us-east-1:782267171941:runtime/matching_agent_agentcore-IuKzw595Yl"
CATEGORIZATION_AGENT_ARN = "arn:aws:bedrock-agentcore:us-east-1:782267171941:runtime/categorization_agent-qf1EhMCYgR"

bedrock_client = boto3.client('bedrock-agentcore', region_name='us-east-1')

@tool
def data_agent(s3_document_package_uri: str) -> str:
    """Extract and process deduction data from S3 document package."""
    print("[ORCHESTRATOR] 🔄 INVOKING: Data Agent with S3 URI")
    payload = {"s3_document_package_uri": s3_document_package_uri}
    response = bedrock_client.invoke_agent_runtime(
        agentRuntimeArn=DATA_AGENT_ARN,
        payload=json.dumps(payload).encode('utf-8')
    )
    result = response['response'].read().decode('utf-8')
    print(f"[ORCHESTRATOR] ✅ RECEIVED: Data Agent response ({len(result)} chars)")
    return result

@tool
def matching_agent(deduction_id: str) -> str:
    """Perform three-way matching validation for a deduction."""
    print(f"[ORCHESTRATOR] 🔄 INVOKING: Matching Agent with ID {deduction_id}")
    try:
        # Import the matching agent function directly
        import sys
        import os
        sys.path.append(os.path.join(os.path.dirname(__file__), 'agents', 'matching_agent'))
        from matching_agent import matching_agent as matching_fn
        
        result = matching_fn(deduction_id)
        print(f"[ORCHESTRATOR] ✅ RECEIVED: Matching Agent response ({len(str(result))} chars)")
        return str(result)
    except Exception as e:
        error_msg = f"DynamoDB permissions issue: {str(e)}"
        print(f"[ORCHESTRATOR] ❌ ERROR: Matching Agent failed - {error_msg}")
        return json.dumps({"error": error_msg, "deduction_id": deduction_id})

@tool
def categorization_agent(matched_data: str) -> str:
    """Categorize a matched deduction based on promotion type and terms."""
    print("[ORCHESTRATOR] 🔄 INVOKING: Categorization Agent")
    payload = {"matched_data": matched_data}
    response = bedrock_client.invoke_agent_runtime(
        agentRuntimeArn=CATEGORIZATION_AGENT_ARN,
        payload=json.dumps(payload).encode('utf-8')
    )
    result = response['response'].read().decode('utf-8')
    print(f"[ORCHESTRATOR] ✅ RECEIVED: Categorization Agent response ({len(result)} chars)")
    return result

# Initialize AgentCore App
app = BedrockAgentCoreApp()

def load_prompt(file_path):
    """Load prompt from a text file."""
    with open(file_path, 'r') as file:
        return file.read()

def load_config(file_path):
    """Load configuration from a JSON file."""
    with open(file_path, 'r') as file:
        return json.load(file)

# Get the directory where agent files are located
agent_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'agents', 'orchestrator_agent')

# Load the orchestrator prompt and configuration
ORCHESTRATOR_PROMPT = load_prompt(os.path.join(agent_dir, 'orchestrator_prompt.txt'))
CONFIG = load_config(os.path.join(agent_dir, 'config.json'))

@app.entrypoint
def orchestrator_agent_handler(payload, context):
    """
    AgentCore entrypoint for trade promotion deduction processing workflow.
    
    Args:
        s3_document_package_uri: S3 URI of the uploaded trade promotion deduction document package
        
    Returns:
        Processing status and results from all agents
    """
    try:
        # Extract S3 URI from payload
        s3_document_package_uri = payload.get('s3_document_package_uri') or payload.get('s3_uri')
        
        # Create a model instance using the configuration
        model_config = CONFIG["model"]
        model = BedrockModel(
            model_id=model_config["model_id"],
            temperature=model_config["temperature"],
            top_p=model_config["top_p"],
            max_tokens=model_config["max_tokens"]
        )
        
        # Create orchestrator agent with other agents as tools
        orchestrator = Agent(
            system_prompt=ORCHESTRATOR_PROMPT,
            model=model,
            tools=[data_agent, matching_agent, categorization_agent]
        )
        
        # Process the document package through the workflow
        query = f"Process trade promotion deduction document package from S3 URI: {s3_document_package_uri}"
        response = orchestrator(query)
        
        # Extract key information for single-line summary
        result_text = str(response.message)
        
        # Parse results for clean summary
        if "DEDUCTION_ID:" in result_text:
            deduction_id = result_text.split("DEDUCTION_ID:")[1].strip().split()[0]
            print(f"[ORCHESTRATOR] ✅ WORKFLOW_COMPLETE: {deduction_id} | status=processed | agents=3")
        
        return result_text
    except Exception as e:
        return f"Error in orchestration: {str(e)}"

if __name__ == "__main__":
    app.run()
