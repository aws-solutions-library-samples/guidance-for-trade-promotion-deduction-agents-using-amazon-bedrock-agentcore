import os
import json
import uuid
from strands import Agent, tool
from strands.models import BedrockModel
from tools.data_tools import (
    document_processor,
    data_cleaner, 
    data_validator, 
    format_final_deduction_record,
    dynamodb_storage
)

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

# Load the data agent prompt and configuration
DATA_AGENT_PROMPT = load_prompt(os.path.join(current_dir, 'data_prompt.txt'))
CONFIG = load_config(os.path.join(current_dir, 'config.json'))

@tool
def data_agent(document_package_uri: str) -> str:
    """
    Process trade promotion deduction document packages following the complete workflow:
    1. Identify documents and types from S3 URI
    2. Extract deduction data from all documents
    3. Clean and standardize data
    4. Validate data integrity
    5. Format final deduction record
    6. Store in DynamoDB
    
    Args:
        document_package_uri: S3 URI of the document package to process
        
    Returns:
        Complete processing results with deduction record ID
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
        
        # Create data processing agent with workflow tools
        data_processor = Agent(
            system_prompt=DATA_AGENT_PROMPT,
            model=model,
            tools=[
                document_processor,
                data_cleaner,
                data_validator,
                format_final_deduction_record,
                dynamodb_storage
            ]
        )
        
        # Generate workflow session ID
        workflow_session_id = f"WF-{str(uuid.uuid4())[:8].upper()}"
        print(f"[DATA_AGENT] 🔄 SESSION: {workflow_session_id}")
        os.environ['WORKFLOW_SESSION_ID'] = workflow_session_id
        
        # Execute the complete workflow
        query = f"Process the trade promotion deduction document package from {document_package_uri}. Follow the complete workflow: identify documents, extract data, clean data, validate data, format record, and store in DynamoDB."
        response = data_processor(query)
        
        # Extract deduction ID for single-line summary
        result_text = str(response.message)
        if "DEDUCTION_ID:" in result_text:
            deduction_id = result_text.split("DEDUCTION_ID:")[1].strip().split()[0]
            print(f"[DATA_AGENT] ✅ EXTRACTION_COMPLETE: {deduction_id} | documents=processed | status=stored")
            print(f"DEDUCTION_ID: {deduction_id}")
            print(f"WORKFLOW_SESSION_ID: {workflow_session_id}")
        
        return result_text
    except Exception as e:
        return f"Error in data processing workflow: {str(e)}"

if __name__ == "__main__":
    test_uri = "s3://trade-promotion-bucket/documents/package-001/"
    print("🧪 Testing data agent workflow:")
    print(data_agent(test_uri))
