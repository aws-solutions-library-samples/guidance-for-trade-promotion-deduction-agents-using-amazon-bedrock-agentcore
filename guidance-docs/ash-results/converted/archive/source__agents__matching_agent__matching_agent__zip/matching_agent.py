import os
import sys
import json
import boto3
from strands import Agent, tool
from strands.models import BedrockModel

# Add the source directory to the path to import tools
sys.path.append(os.path.join(os.path.dirname(__file__), '..', '..'))
from tools.matching_tools import auto_match_deductions, three_way_matcher, amount_verifier, matching_storage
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

# Load the matching agent prompt and configuration
MATCHING_AGENT_PROMPT = load_prompt(os.path.join(current_dir, 'matching_prompt.txt'))
CONFIG = load_config(os.path.join(current_dir, 'config.json'))

@tool
def matching_agent(deduction_id: str) -> str:
    """
    Performs three-way matching validation on processed trade promotion data.
    
    Args:
        deduction_id: The deduction ID to fetch from DynamoDB and perform matching on
        
    Returns:
        Three-way matching results with auto-match decision
    """
    try:
        print(f"[MATCHING_AGENT] 🔄 FETCHING: Deduction {deduction_id} from DynamoDB")
        # Fetch deduction data from DynamoDB
        dynamodb = boto3.resource('dynamodb', region_name='us-east-1')
        table = dynamodb.Table('trade-promotion-deductions')
        status_table = dynamodb.Table('AgentWorkflowStatus')
        
        response = table.get_item(Key={'deduction_id': deduction_id})
        if 'Item' not in response:
            error_msg = f"Deduction {deduction_id} not found in database"
            print(f"[MATCHING_AGENT] ❌ ERROR: {error_msg}")
            return f"Error: {error_msg}"
        
        print(f"[MATCHING_AGENT] ✅ FETCHED: Deduction data retrieved successfully")
        deduction_data = response['Item']
        
        # Update status to matching
        try:
            status_table.update_item(
                Key={'workflow_id': deduction_id},
                UpdateExpression='SET #status = :status, current_step = :step',
                ExpressionAttributeNames={'#status': 'status'},
                ExpressionAttributeValues={':status': 'IN_PROGRESS', ':step': 'matching'}
            )
            print(f"[MATCHING_AGENT] 📊 STATUS: Updated to IN_PROGRESS/matching")
        except Exception as e:
            print(f"[MATCHING_AGENT] ⚠️ WARNING: Status update failed: {str(e)}")
        
        processed_data = json.dumps(deduction_data, default=str)
        
        # Create a model instance using the configuration
        model_config = CONFIG["model"]
        model = BedrockModel(
            model_id=model_config["model_id"],
            temperature=model_config["temperature"],
            top_p=model_config["top_p"],
            max_tokens=model_config["max_tokens"]
        )
        
        # Create matching agent with three-way matching tools
        matcher = Agent(
            system_prompt=MATCHING_AGENT_PROMPT,
            model=model,
            tools=[auto_match_deductions, three_way_matcher, amount_verifier, matching_storage, update_deduction_matching]
        )
        
        # Perform three-way matching operations
        query = f"Perform three-way matching validation on: {processed_data}. Use auto_match_deductions for comprehensive analysis."
        response = matcher(query)
        
        # Update status to completed
        try:
            status_table.update_item(
                Key={'workflow_id': deduction_id},
                UpdateExpression='SET #status = :status, matching_result = :result',
                ExpressionAttributeNames={'#status': 'status'},
                ExpressionAttributeValues={':status': 'IN_PROGRESS', ':result': str(response.message)[:500]}
            )
            print(f"[MATCHING_AGENT] 📊 STATUS: Updated with matching result")
        except Exception as e:
            print(f"[MATCHING_AGENT] ⚠️ WARNING: Status update failed: {str(e)}")
        
        # Extract key metrics for single-line summary
        result_text = str(response.message)
        if ("criteria_passed=4/4" in result_text or "4/4" in result_text) and ("auto_matched" in result_text.lower() or "auto-matched" in result_text.lower()):
            print("[MATCHING_AGENT] ✅ MATCH_COMPLETE: criteria=4/4 | confidence=high | status=auto_matched")
        else:
            print("[MATCHING_AGENT] ⚠️ MATCH_COMPLETE: criteria=partial | status=manual_review")
        
        return result_text
    except Exception as e:
        error_msg = f"Error in three-way matching: {str(e)}"
        print(f"[MATCHING_AGENT] ❌ ERROR: {error_msg}")
        return error_msg

if __name__ == "__main__":
    test_data = '{"deal_sheet_id": "DS-2024-001", "retailer_name": "AnyRetailer Inc.", "product_sku": "AC-CLEAN-500ML", "total_deduction_amount": 5000.00, "units_sold": 8000}'
    print("🧪 Testing three-way matching agent:")
    print(matching_agent(test_data))
