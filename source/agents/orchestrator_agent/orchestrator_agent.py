import os
import json
import boto3
from strands import Agent, tool
from strands.models import BedrockModel

# Agent runtime ARNs
DATA_AGENT_ARN = "arn:aws:bedrock-agentcore:us-east-1:782267171941:runtime/data_agent_agentcore-bB8xO4DNeY/runtime-endpoint/DEFAULT"
MATCHING_AGENT_ARN = "arn:aws:bedrock-agentcore:us-east-1:782267171941:runtime/matching_agent_agentcore-IuKzw595Yl/runtime-endpoint/DEFAULT"
CATEGORIZATION_AGENT_ARN = "arn:aws:bedrock-agentcore:us-east-1:782267171941:runtime/categorization_agent-qf1EhMCYgR/runtime-endpoint/DEFAULT"

bedrock_client = boto3.client('bedrock-agentcore', region_name='us-east-1')

def load_prompt(file_path):
    """Load prompt from a text file."""
    with open(file_path, 'r') as file:
        return file.read()

def load_config(file_path):
    """Load configuration from a JSON file."""
    with open(file_path, 'r') as file:
        return json.load(file)

@tool
def data_agent(s3_document_package_uri: str) -> str:
    """Extract and process deduction data from S3 document package."""
    payload = {"s3_document_package_uri": s3_document_package_uri}
    response = bedrock_client.invoke_agent_runtime(
        agentRuntimeArn=DATA_AGENT_ARN,
        payload=json.dumps(payload).encode('utf-8')
    )
    return response['response'].read().decode('utf-8')

@tool
def matching_agent(deduction_id: str) -> str:
    """Perform three-way matching validation for a deduction."""
    payload = {"deduction_id": deduction_id}
    response = bedrock_client.invoke_agent_runtime(
        agentRuntimeArn=MATCHING_AGENT_ARN,
        payload=json.dumps(payload).encode('utf-8')
    )
    return response['response'].read().decode('utf-8')

@tool
def categorization_agent(matched_data: str) -> str:
    """Categorize a matched deduction based on promotion type and terms."""
    payload = {"matched_data": matched_data}
    response = bedrock_client.invoke_agent_runtime(
        agentRuntimeArn=CATEGORIZATION_AGENT_ARN,
        payload=json.dumps(payload).encode('utf-8')
    )
    return response['response'].read().decode('utf-8')

# Get the directory where this file is located
current_dir = os.path.dirname(os.path.abspath(__file__))

# Load the orchestrator prompt and configuration
ORCHESTRATOR_PROMPT = load_prompt(os.path.join(current_dir, 'orchestrator_prompt.txt'))
CONFIG = load_config(os.path.join(current_dir, 'config.json'))

@tool
def orchestrator_agent(s3_document_package_uri: str) -> str:
    """
    Orchestrates the trade promotion deduction processing workflow.
    
    Args:
        s3_document_package_uri: S3 URI of the uploaded trade promotion deduction document package
        
    Returns:
        Processing status and results from all agents
    """
    try:
        # Create a model instance using the configuration
        model_config = CONFIG["model"]
        model = BedrockModel(
            model_id=model_config["model_id"],
            temperature=model_config["temperature"],
            top_p=model_config["top_p"],
            max_tokens=model_config["max_tokens"]
        )
        
        # Import agent tools (these would be MCP server tools)
        
        # Create orchestrator agent with other agents as tools
        orchestrator = Agent(
            system_prompt=ORCHESTRATOR_PROMPT,
            model=model,
            tools=[data_agent, matching_agent, categorization_agent]
        )
        
        # Process the document package through the workflow
        query = f"Process trade promotion deduction document package from S3 URI: {s3_document_package_uri}"
        response = orchestrator(query)
        return str(response.message)
    except Exception as e:
        return f"Error in orchestration: {str(e)}"

if __name__ == "__main__":
    test_uri = "s3://trade-promotion-bucket/documents/package-001/"
    print("🧪 Testing orchestrator agent:")
    print(orchestrator_agent(test_uri))
