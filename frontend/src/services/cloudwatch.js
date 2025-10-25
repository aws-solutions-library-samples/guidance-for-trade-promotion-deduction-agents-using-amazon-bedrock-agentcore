import { CloudWatchLogsClient, FilterLogEventsCommand } from "@aws-sdk/client-cloudwatch-logs";
import { fromCognitoIdentityPool } from "@aws-sdk/credential-providers";

const REGION = 'us-east-1';
const USER_POOL_ID = 'us-east-1_91mGa0Heo';
const IDENTITY_POOL_ID = 'us-east-1:71d94ec2-ef57-4206-81de-eabcf54a92f5';
const LOG_GROUPS = [
  '/aws/bedrock-agentcore/runtimes/orchestrator_agentcore-I0g6Ge8xM5-DEFAULT',
  '/aws/bedrock-agentcore/runtimes/data_agent_agentcore-bB8xO4DNeY-DEFAULT',
  '/aws/bedrock-agentcore/runtimes/matching_agent_agentcore-IuKzw595Yl-DEFAULT',
  '/aws/bedrock-agentcore/runtimes/categorization_agent-qf1EhMCYgR-DEFAULT'
];

export const pollCloudWatchLogs = async (cognitoUser, onLogEntry, startTime, sessionId) => {
  return new Promise((resolve, reject) => {
    cognitoUser.getSession(async (err, session) => {
      if (err) return reject(err);
      
      const idToken = session.getIdToken().getJwtToken();
      const loginProvider = `cognito-idp.${REGION}.amazonaws.com/${USER_POOL_ID}`;
      
      const client = new CloudWatchLogsClient({
        region: REGION,
        credentials: fromCognitoIdentityPool({
          clientConfig: { region: REGION },
          identityPoolId: IDENTITY_POOL_ID,
          logins: { [loginProvider]: idToken }
        }),
      });

      let lastTimestamp = startTime || Date.now();
      let pollCount = 0;
      const maxPolls = 120; // 2 minutes max (1 second intervals)
      
      console.log('Starting CloudWatch polling for session:', sessionId);
      
      const poll = async () => {
        try {
          // Poll all log groups in parallel
          const promises = LOG_GROUPS.map(logGroup => {
            const command = new FilterLogEventsCommand({
              logGroupName: logGroup,
              startTime: lastTimestamp,
              limit: 100
            });
            return client.send(command).catch(err => {
              console.warn(`Error fetching logs from ${logGroup}:`, err.message);
              return { events: [] };
            });
          });

          const responses = await Promise.all(promises);
          
          // Combine and sort all events by timestamp
          const allEvents = responses
            .flatMap(response => response.events || [])
            .sort((a, b) => a.timestamp - b.timestamp);
          
          if (allEvents.length > 0) {
            console.log(`Found ${allEvents.length} log events across all agents`);
            allEvents.forEach(event => {
              onLogEntry(event.message, event.timestamp, sessionId);
              lastTimestamp = Math.max(lastTimestamp, event.timestamp + 1);
            });
          }

          pollCount++;
          if (pollCount < maxPolls) {
            setTimeout(poll, 1000);
          } else {
            console.log('CloudWatch polling completed');
            resolve();
          }
        } catch (error) {
          console.error('CloudWatch polling error:', error);
          reject(error);
        }
      };

      poll();
    });
  });
};
