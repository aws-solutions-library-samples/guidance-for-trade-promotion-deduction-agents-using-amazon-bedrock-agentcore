import json
import sys
import os

# Add source directory to path
sys.path.insert(0, '/opt/python')

from agents.orchestrator_agent.orchestrator_agent import orchestrator_agent

def handler(event, context):
    """
    Lambda handler for processing trade promotion deductions via API Gateway
    """
    try:
        # Parse request body
        body = json.loads(event.get('body', '{}'))
        s3_uri = body.get('s3Uri')
        
        if not s3_uri:
            return {
                'statusCode': 400,
                'headers': {
                    'Content-Type': 'application/json',
                    'Access-Control-Allow-Origin': '*',
                    'Access-Control-Allow-Headers': 'Content-Type',
                    'Access-Control-Allow-Methods': 'POST,OPTIONS'
                },
                'body': json.dumps({'error': 's3Uri is required'})
            }
        
        # Process the deduction
        result = orchestrator_agent(s3_uri)
        
        return {
            'statusCode': 200,
            'headers': {
                'Content-Type': 'application/json',
                'Access-Control-Allow-Origin': '*',
                'Access-Control-Allow-Headers': 'Content-Type',
                'Access-Control-Allow-Methods': 'POST,OPTIONS'
            },
            'body': json.dumps({
                'success': True,
                'result': str(result)
            })
        }
        
    except Exception as e:
        return {
            'statusCode': 500,
            'headers': {
                'Content-Type': 'application/json',
                'Access-Control-Allow-Origin': '*',
                'Access-Control-Allow-Headers': 'Content-Type',
                'Access-Control-Allow-Methods': 'POST,OPTIONS'
            },
            'body': json.dumps({
                'success': False,
                'error': str(e)
            })
        }
