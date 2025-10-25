import { BedrockAgentCoreClient, InvokeAgentRuntimeCommand } from "@aws-sdk/client-bedrock-agentcore";
import { fromCognitoIdentityPool } from "@aws-sdk/credential-providers";
import { pollCloudWatchLogs } from './cloudwatch';

const REGION = 'us-east-1';
const AGENT_ARN = 'arn:aws:bedrock-agentcore:us-east-1:782267171941:runtime/orchestrator_agentcore-I0g6Ge8xM5/runtime-endpoint/DEFAULT';
const USER_POOL_ID = 'us-east-1_91mGa0Heo';
const IDENTITY_POOL_ID = 'us-east-1:71d94ec2-ef57-4206-81de-eabcf54a92f5';

export const invokeAgent = async (s3Uri, cognitoUser, onProgress, onLogEntry) => {
  console.log('invokeAgent called with s3Uri:', s3Uri);
  return new Promise((resolve, reject) => {
    cognitoUser.getSession(async (err, session) => {
      if (err) {
        console.error('Session error:', err);
        return reject(err);
      }
      
      console.log('Got session, creating client');
      const idToken = session.getIdToken().getJwtToken();
      const loginProvider = `cognito-idp.${REGION}.amazonaws.com/${USER_POOL_ID}`;
      
      const client = new BedrockAgentCoreClient({
        region: REGION,
        credentials: fromCognitoIdentityPool({
          clientConfig: { region: REGION },
          identityPoolId: IDENTITY_POOL_ID,
          logins: { [loginProvider]: idToken }
        }),
      });

      const payloadString = JSON.stringify({ s3_document_package_uri: s3Uri });
      const encoder = new TextEncoder();
      const payloadBytes = encoder.encode(payloadString);

      const command = new InvokeAgentRuntimeCommand({
        agentRuntimeArn: AGENT_ARN,
        payload: payloadBytes,
        contentType: 'application/json',
        accept: 'application/json',
      });

      try {
        const startTime = Date.now();
        
        // Start log polling BEFORE agent invocation
        console.log('Starting log polling before agent invocation');
        pollCloudWatchLogs(cognitoUser, onLogEntry, startTime).catch(console.error);
        
        console.log('Sending command to agent');
        const response = await client.send(command);
        console.log('Got response from agent:', response);
        
        // Extract session ID from response metadata
        const sessionId = response.sessionId || response.$metadata?.requestId;
        console.log('AgentCore session ID:', sessionId);
        
        // Check if response has streaming data
        if (response.response && response.response.body) {
          console.log('Processing streaming response');
          let fullText = '';
          for await (const chunk of response.response.body) {
            if (chunk.chunk && chunk.chunk.bytes) {
              const decoder = new TextDecoder();
              const text = decoder.decode(chunk.chunk.bytes);
              fullText += text;
            }
          }
          console.log('Full response text length:', fullText.length);
          onProgress(fullText, sessionId);
        } else if (response.payload) {
          const decoder = new TextDecoder();
          const text = decoder.decode(response.payload);
          console.log('Decoded payload, length:', text.length);
          console.log('Calling onProgress callback with session ID');
          onProgress(text, sessionId);
        } else {
          console.log('No payload in response, waiting for logs with session ID:', sessionId);
          // Pass session ID to callback for correlation
          onProgress('', sessionId);
        }
        
        resolve({ ...response, sessionId });
      } catch (error) {
        console.error('Error invoking agent:', error);
        reject(error);
      }
    });
  });
};
