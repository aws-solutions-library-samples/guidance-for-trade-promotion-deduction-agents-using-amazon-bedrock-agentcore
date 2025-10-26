# Frontend Setup - AgentCore Direct Integration

## Architecture
- **Authentication**: Cognito Identity Pool (unauthenticated access)
- **SDK**: AWS SDK for JavaScript v3
- **Communication**: Direct BedrockAgentCoreRuntime client calls
- **Streaming**: Real-time response handling via async iterators

## Setup

### 1. Install Dependencies
```bash
cd frontend
npm install
```

### 2. Cognito Configuration
Already configured with Identity Pool: `us-east-1:f5c22aba-cb9a-49b0-afbb-285982ca512e`

The `.env` file contains:
```
REACT_APP_IDENTITY_POOL_ID=us-east-1:f5c22aba-cb9a-49b0-afbb-285982ca512e
```

### 3. Start Development Server
```bash
npm start
```

## How It Works

### AgentCore Service (`services/agentcore.js`)
```javascript
import { BedrockAgentCoreRuntimeClient, InvokeAgentRuntimeCommand } from "@aws-sdk/client-bedrock-agentcore-runtime";
import { fromCognitoIdentityPool } from "@aws-sdk/credential-providers";

// Client with Cognito credentials
const client = new BedrockAgentCoreRuntimeClient({
  region: 'us-east-1',
  credentials: fromCognitoIdentityPool({
    identityPoolId: IDENTITY_POOL_ID,
  }),
});

// Invoke with streaming
const response = await client.send(command);
for await (const event of response.stream) {
  // Process chunks in real-time
}
```

### Security Model
- **No API Gateway**: Direct SDK calls to AgentCore Runtime
- **IAM Authentication**: Cognito provides temporary AWS credentials
- **Least Privilege**: Role only allows `bedrock-agentcore:InvokeAgentRuntime` on orchestrator agent

## Production Considerations

For production, replace unauthenticated Cognito with:
1. **Cognito User Pools** - Authenticated users with login
2. **IAM roles per user** - Fine-grained access control
3. **API Gateway** - Additional layer with rate limiting/WAF

## Testing

Test the agent invocation:
```bash
# From frontend directory
npm start
# Navigate to http://localhost:3000
# Click "Process Deductions" button
```

Expected behavior:
- Streaming logs appear in real-time
- Agent flow visualization updates as agents execute
- Final response displays complete processing summary
