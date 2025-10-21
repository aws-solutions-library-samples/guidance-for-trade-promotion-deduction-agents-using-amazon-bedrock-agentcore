import os
import json
from strands import Agent, tool
from strands.models import BedrockModel
from tools.categorization_tools import classification_tool, category_mapper, categorization_confidence_scorer, categorization_storage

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

# Load the categorization agent prompt and configuration
CATEGORIZATION_AGENT_PROMPT = load_prompt(os.path.join(current_dir, 'categorization_prompt.txt'))
CONFIG = load_config(os.path.join(current_dir, 'config.json'))

@tool
def categorization_agent(matched_data: str) -> str:
    """
    Categorizes trade promotion deductions using classification algorithms and category mapping.
    
    Args:
        matched_data: JSON string of matched and validated trade promotion deduction data
        
    Returns:
        Categorization results with assigned categories and confidence scores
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
        
        # Create categorization agent with tools
        categorizer = Agent(
            system_prompt=CATEGORIZATION_AGENT_PROMPT,
            model=model,
            tools=[classification_tool, category_mapper, categorization_confidence_scorer, categorization_storage]
        )
        
        # Perform categorization
        query = f"Categorize the following trade promotion deduction data: {matched_data}. Store the results in DynamoDB with timestamp."
        response = categorizer(query)
        
        # Extract category for single-line summary
        result_text = str(response.message)
        if "Promotional Allowances" in result_text:
            print("[CATEGORIZATION_AGENT] ✅ CATEGORY_COMPLETE: type=Promotional_Allowances | confidence=70%")
        elif "categorized" in result_text.lower():
            print("[CATEGORIZATION_AGENT] ✅ CATEGORY_COMPLETE: classification=completed")
        
        return result_text
    except Exception as e:
        return f"Error in categorization: {str(e)}"

if __name__ == "__main__":
    test_data = '{"document_type": "Deal Sheet", "retailer": "AnyRetailer Inc.", "amount": 5000.00, "match_confidence": 95}'
    print("🧪 Testing categorization agent:")
    print(categorization_agent(test_data))
