import { CloudWatchLogsClient, FilterLogEventsCommand } from "@aws-sdk/client-cloudwatch-logs";
import { fromCognitoIdentityPool } from "@aws-sdk/credential-providers";

const REGION = process.env.REACT_APP_AWS_REGION || 'us-east-1';
const LOG_GROUP = process.env.REACT_APP_LOG_GROUP || '';
const USER_POOL_ID = process.env.REACT_APP_USER_POOL_ID || '';
const IDENTITY_POOL_ID = process.env.REACT_APP_IDENTITY_POOL_ID || '';

export const pollLogs = async (cognitoUser, onLog, durationSeconds = 120) => {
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

      const startTime = Date.now() - 10000;
      const seenEvents = new Set();
      let nextToken = undefined;
      
      const pollInterval = setInterval(async () => {
        try {
          const command = new FilterLogEventsCommand({
            logGroupName: LOG_GROUP,
            startTime,
            nextToken,
            limit: 50
          });
          
          const response = await client.send(command);
          
          for (const event of response.events || []) {
            if (!seenEvents.has(event.eventId)) {
              seenEvents.add(event.eventId);
              onLog(event.message);
            }
          }
          
          nextToken = response.nextToken;
        } catch (error) {
          console.error('Log polling error:', error);
        }
      }, 2000);
      
      setTimeout(() => {
        clearInterval(pollInterval);
        resolve();
      }, durationSeconds * 1000);
    });
  });
};
