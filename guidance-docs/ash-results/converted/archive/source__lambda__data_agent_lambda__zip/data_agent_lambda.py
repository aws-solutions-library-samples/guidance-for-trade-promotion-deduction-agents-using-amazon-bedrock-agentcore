import json
import sys
import os

sys.path.append(os.path.join(os.path.dirname(__file__), '..', 'agents', 'data_agent'))
from data_agent import data_agent

def handler(event, context):
    """Lambda handler for data agent"""
    print(f"[DATA_AGENT_LAMBDA] Received event: {json.dumps(event)}")
    
    body = json.loads(event.get('body', '{}'))
    s3_uri = body.get('s3_document_package_uri')
    
    if not s3_uri:
        return {
            'statusCode': 400,
            'body': json.dumps({'error': 'Missing s3_document_package_uri'})
        }
    
    try:
        result = data_agent(s3_uri)
        return {
            'statusCode': 200,
            'body': json.dumps({'result': str(result)})
        }
    except Exception as e:
        print(f"[DATA_AGENT_LAMBDA] Error: {str(e)}")
        return {
            'statusCode': 500,
            'body': json.dumps({'error': str(e)})
        }
