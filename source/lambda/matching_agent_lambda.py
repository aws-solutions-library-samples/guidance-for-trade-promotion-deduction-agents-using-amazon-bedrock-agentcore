import json
import sys
import os

sys.path.append(os.path.join(os.path.dirname(__file__), '..', 'agents', 'matching_agent'))
from matching_agent import matching_agent

def handler(event, context):
    """Lambda handler for matching agent"""
    print(f"[MATCHING_AGENT_LAMBDA] Received event: {json.dumps(event)}")
    
    body = json.loads(event.get('body', '{}'))
    deduction_id = body.get('deduction_id')
    
    if not deduction_id:
        return {
            'statusCode': 400,
            'body': json.dumps({'error': 'Missing deduction_id'})
        }
    
    try:
        result = matching_agent(deduction_id)
        return {
            'statusCode': 200,
            'body': json.dumps({'result': str(result)})
        }
    except Exception as e:
        print(f"[MATCHING_AGENT_LAMBDA] Error: {str(e)}")
        return {
            'statusCode': 500,
            'body': json.dumps({'error': str(e)})
        }
