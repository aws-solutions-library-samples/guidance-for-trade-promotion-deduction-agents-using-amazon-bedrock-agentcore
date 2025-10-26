import json
import sys
import os

sys.path.append(os.path.join(os.path.dirname(__file__), '..', 'agents', 'categorization_agent'))
from categorization_agent import categorization_agent

def handler(event, context):
    """Lambda handler for categorization agent"""
    print(f"[CATEGORIZATION_AGENT_LAMBDA] Received event: {json.dumps(event)}")
    
    body = json.loads(event.get('body', '{}'))
    matched_data = body.get('matched_data')
    
    if not matched_data:
        return {
            'statusCode': 400,
            'body': json.dumps({'error': 'Missing matched_data'})
        }
    
    try:
        result = categorization_agent(matched_data)
        return {
            'statusCode': 200,
            'body': json.dumps({'result': str(result)})
        }
    except Exception as e:
        print(f"[CATEGORIZATION_AGENT_LAMBDA] Error: {str(e)}")
        return {
            'statusCode': 500,
            'body': json.dumps({'error': str(e)})
        }
