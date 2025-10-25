// API Configuration for AgentCore Integration
import { BedrockAgentCoreClient, InvokeAgentCommand } from '@aws-sdk/client-bedrock-agentcore';
import { fromCognitoIdentityPool } from '@aws-sdk/credential-provider-cognito-identity';
import { CognitoIdentityClient } from '@aws-sdk/client-cognito-identity';

// Initialize AgentCore client with Cognito credentials
const agentCoreClient = new BedrockAgentCoreClient({
  region: process.env.REACT_APP_AWS_REGION || 'us-east-1',
  credentials: fromCognitoIdentityPool({
    client: new CognitoIdentityClient({ region: process.env.REACT_APP_AWS_REGION || 'us-east-1' }),
    identityPoolId: process.env.REACT_APP_IDENTITY_POOL_ID,
  }),
});

// Process deduction using AgentCore orchestrator agent
export const processDeduction = async (s3Uri) => {
  try {
    const command = new InvokeAgentCommand({
      agentId: process.env.REACT_APP_ORCHESTRATOR_AGENT_ID,
      payload: JSON.stringify({
        s3_document_package_uri: s3Uri
      })
    });

    const response = await agentCoreClient.send(command);
    
    // Parse the response from AgentCore
    const result = JSON.parse(new TextDecoder().decode(response.payload));
    
    return {
      success: true,
      ...result
    };
  } catch (error) {
    console.error('Error processing deduction:', error);
    throw new Error(`Failed to process deduction: ${error.message}`);
  }
};
