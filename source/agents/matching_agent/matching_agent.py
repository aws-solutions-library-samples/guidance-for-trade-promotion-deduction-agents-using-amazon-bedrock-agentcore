import os
import sys
import json
from strands import Agent, tool
from strands.models import BedrockModel

# Add the source directory to the path to import tools
sys.path.append(os.path.join(os.path.dirname(__file__), '..', '..'))
from tools.matching_tools import auto_match_deductions, three_way_matcher, amount_verifier, matching_storage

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
def matching_agent(processed_data: str, sales_data: str = None) -> str:
    """
    Performs three-way matching validation on processed trade promotion data.
    
    Args:
        processed_data: JSON string of processed trade promotion deduction data
        sales_data: Sales/POS data for validation, typically from the Scan Back Data Report
        
    Returns:
        Three-way matching results with auto-match decision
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
        
        # Create matching agent with three-way matching tools
        matcher = Agent(
            system_prompt=MATCHING_AGENT_PROMPT,
            model=model,
            tools=[auto_match_deductions, three_way_matcher, amount_verifier, matching_storage]
        )
        
        # Perform three-way matching operations
        sales_info = f" with sales data: {sales_data}" if sales_data else ""
        query = f"Perform three-way matching validation on: {processed_data}{sales_info}. Use auto_match_deductions for comprehensive analysis."
        response = matcher(query)
        return str(response.message)
    except Exception as e:
        return f"Error in three-way matching: {str(e)}"

if __name__ == "__main__":
    test_data = '{"deal_sheet_id": "DS-2024-001", "retailer_name": "AnyRetailer Inc.", "product_sku": "AC-CLEAN-500ML", "total_deduction_amount": 5000.00, "units_sold": 8000}'
    print("🧪 Testing three-way matching agent:")
    print(matching_agent(test_data))
