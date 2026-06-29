import boto3
import json
import time

import os

# Use the correct client
client = boto3.client('bedrock-agentcore', region_name='us-east-1')

orchestrator_id = os.environ.get("AGENTCORE_ORCHESTRATOR_ID", "YOUR_ORCHESTRATOR_AGENT_ID")
session_id = f"test-{int(time.time())}"

print(f"Invoking orchestrator agent: {orchestrator_id}")
print(f"Session ID: {session_id}\n")

# Create invocation
try:
    response = client.create_invocation(
        agentId=orchestrator_id,
        sessionId=session_id,
        inputText=json.dumps({
            "s3_document_package_uri": "s3://trade-promotion-documents-ACCOUNT_ID/sample-deduction-package/"
        })
    )
    
    print("=== INVOCATION CREATED ===")
    print(json.dumps(response, indent=2, default=str))
    invocation_id = response.get('invocationId')
    
    if invocation_id:
        print(f"\nInvocation ID: {invocation_id}")
        print("Waiting for processing...")
        time.sleep(25)
        
        # Get invocation steps
        print("\n=== INVOCATION STEPS ===")
        steps = client.list_invocation_steps(
            agentId=orchestrator_id,
            invocationId=invocation_id
        )
        print(json.dumps(steps, indent=2, default=str))
        
except Exception as e:
    print(f"Error invoking agent: {e}")

# Check DynamoDB
print("\n\n=== CHECKING DYNAMODB ===")
dynamodb = boto3.resource('dynamodb', region_name='us-east-1')
table = dynamodb.Table('trade-promotion-deductions')

response = table.scan(Limit=10)
if response['Items']:
    latest = sorted(response['Items'], key=lambda x: x.get('created_timestamp', ''), reverse=True)[0]
    print(json.dumps(latest, indent=2, default=str))
    
    print("\n=== VALIDATION ===")
    important_fields = [
        'deduction_id', 'total_deduction_amount', 'retailer_name', 
        'manufacturer_name', 'status', 'supporting_documents',
        'products', 'deduction_breakdown'
    ]
    
    for field in important_fields:
        if field in latest:
            print(f"✓ {field}: Present")
        else:
            print(f"✗ {field}: MISSING")
else:
    print("No records found in DynamoDB")
