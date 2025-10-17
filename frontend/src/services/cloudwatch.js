import { CloudWatchLogsClient, FilterLogEventsCommand } from "@aws-sdk/client-cloudwatch-logs";
import { fromCognitoIdentityPool } from "@aws-sdk/credential-providers";

const REGION = 'us-east-1';
const USER_POOL_ID = 'us-east-1_91mGa0Heo';
const IDENTITY_POOL_ID = 'us-east-1:71d94ec2-ef57-4206-81de-eabcf54a92f5';
const LOG_GROUP = '/aws/bedrock-agentcore/runtimes/orchestrator_agentcore-Cxk3Kn5sS3-DEFAULT';

export const pollCloudWatchLogs = async (cognitoUser, onLogEntry, startTime) => {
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
      
      const poll = async () => {
        try {
          const command = new FilterLogEventsCommand({
            logGroupName: LOG_GROUP,
            startTime: lastTimestamp,
            limit: 100
          });

          const response = await client.send(command);
          
          if (response.events && response.events.length > 0) {
            response.events.forEach(event => {
              onLogEntry(event.message, event.timestamp);
              lastTimestamp = Math.max(lastTimestamp, event.timestamp + 1);
            });
          }

          pollCount++;
          if (pollCount < maxPolls) {
            setTimeout(poll, 1000);
          } else {
            resolve();
          }
        } catch (error) {
          reject(error);
        }
      };

      poll();
    });
  });
};
