import json
import boto3

client = boto3.client('bedrock-agentcore')

def lambda_handler(event, context):
    body = json.loads(event['body'])
    s3_uri = body.get('s3_uri')
    
    response = client.invoke_agent_runtime(
        agentRuntimeArn='arn:aws:bedrock-agentcore:us-east-1:782267171941:runtime/orchestrator_agentcore-Cxk3Kn5sS3',
        payload=json.dumps({'s3_uri': s3_uri}).encode('utf-8'),
        contentType='application/json',
        accept='application/json'
    )
    
    result = response['response'].read().decode('utf-8')
    
    return {
        'statusCode': 200,
        'headers': {
            'Access-Control-Allow-Origin': '*',
            'Content-Type': 'application/json'
        },
        'body': result
    }
