import json
import boto3
import time
from datetime import datetime, timedelta

logs_client = boto3.client('logs')
agentcore_client = boto3.client('bedrock-agentcore')

LOG_GROUP = '/aws/bedrock-agentcore/runtimes/orchestrator_agentcore-Cxk3Kn5sS3-DEFAULT'
AGENT_ARN = 'arn:aws:bedrock-agentcore:us-east-1:782267171941:runtime/orchestrator_agentcore-Cxk3Kn5sS3'

def lambda_handler(event, context):
    body = json.loads(event['body'])
    s3_uri = body.get('s3_uri')
    
    # Start agent invocation
    response = agentcore_client.invoke_agent_runtime(
        agentRuntimeArn=AGENT_ARN,
        payload=json.dumps({'s3_uri': s3_uri}).encode('utf-8'),
        contentType='application/json',
        accept='application/json'
    )
    
    # Stream logs while agent is processing
    start_time = int((datetime.now() - timedelta(seconds=10)).timestamp() * 1000)
    logs_seen = set()
    
    def generate_logs():
        nonlocal start_time
        
        for _ in range(60):  # Poll for up to 60 iterations (2 minutes)
            try:
                log_response = logs_client.filter_log_events(
                    logGroupName=LOG_GROUP,
                    startTime=start_time,
                    limit=50
                )
                
                for event in log_response.get('events', []):
                    event_id = event['eventId']
                    if event_id not in logs_seen:
                        logs_seen.add(event_id)
                        yield f"data: {json.dumps({'log': event['message'], 'timestamp': event['timestamp']})}\n\n"
                        start_time = event['timestamp'] + 1
                
                time.sleep(2)  # Poll every 2 seconds
            except Exception as e:
                yield f"data: {json.dumps({'error': str(e)})}\n\n"
                break
        
        # Send final agent response
        result = response['payload'].read().decode('utf-8')
        yield f"data: {json.dumps({'result': result, 'done': True})}\n\n"
    
    return {
        'statusCode': 200,
        'headers': {
            'Content-Type': 'text/event-stream',
            'Access-Control-Allow-Origin': '*',
            'Cache-Control': 'no-cache'
        },
        'body': generate_logs(),
        'isBase64Encoded': False
    }
