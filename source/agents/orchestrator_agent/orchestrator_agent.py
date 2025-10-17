import os
import sys
import json
from strands import Agent, tool
from strands.models import BedrockModel
from ..data_agent import data_agent
from ..matching_agent import matching_agent
from ..categorization_agent import categorization_agent

# Add tools directory to path
sys.path.append(os.path.join(os.path.dirname(__file__), '..', '..'))
from tools.data_tools import update_deduction_matching

def load_prompt(file_path):
    """Load prompt from a text file."""
    with open(file_path, 'r') as file:
        return file.read()

def load_config(file_path):
    """Load configuration from a JSON file."""
    with open(file_path, 'r') as file:
        return json.load(file)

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
            tools=[data_agent, matching_agent, categorization_agent, update_deduction_matching]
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
