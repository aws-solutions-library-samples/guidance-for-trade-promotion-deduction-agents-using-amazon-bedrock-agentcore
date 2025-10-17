import { BedrockAgentCoreRuntimeClient, InvokeAgentRuntimeCommand } from "@aws-sdk/client-bedrock-agentcore-runtime";
import { fromCognitoIdentityPool } from "@aws-sdk/credential-providers";

const REGION = 'us-east-1';
const AGENT_ID = 'orchestrator_agentcore-Cxk3Kn5sS3';
const IDENTITY_POOL_ID = process.env.REACT_APP_IDENTITY_POOL_ID;

export const invokeAgent = async (s3Uri, onProgress) => {
  const client = new BedrockAgentCoreRuntimeClient({
    region: REGION,
    credentials: fromCognitoIdentityPool({
      clientConfig: { region: REGION },
      identityPoolId: IDENTITY_POOL_ID,
    }),
  });

  const command = new InvokeAgentRuntimeCommand({
    agentId: AGENT_ID,
    payload: { s3_uri: s3Uri },
  });

  const response = await client.send(command);
  
  if (response.stream) {
    for await (const event of response.stream) {
      if (event.chunk?.bytes) {
        const text = new TextDecoder().decode(event.chunk.bytes);
        onProgress(text);
      }
    }
  }
  
  return response;
};
