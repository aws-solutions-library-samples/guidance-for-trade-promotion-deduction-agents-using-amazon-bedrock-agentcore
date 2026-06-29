import { DynamoDBClient, ScanCommand } from "@aws-sdk/client-dynamodb";
import { unmarshall } from "@aws-sdk/util-dynamodb";
import { fromCognitoIdentityPool } from "@aws-sdk/credential-providers";

const REGION = process.env.REACT_APP_AWS_REGION || 'us-east-1';
const TABLE_NAME = process.env.REACT_APP_DEDUCTIONS_TABLE || 'trade-promotion-deductions';
const USER_POOL_ID = process.env.REACT_APP_USER_POOL_ID || '';
const IDENTITY_POOL_ID = process.env.REACT_APP_IDENTITY_POOL_ID || '';

export const getLatestDeduction = async (cognitoUser, workflowSessionId = null) => {
  return new Promise((resolve, reject) => {
    cognitoUser.getSession(async (err, session) => {
      if (err) return reject(err);
      
      const idToken = session.getIdToken().getJwtToken();
      const loginProvider = `cognito-idp.${REGION}.amazonaws.com/${USER_POOL_ID}`;
      
      const client = new DynamoDBClient({
        region: REGION,
        credentials: fromCognitoIdentityPool({
          clientConfig: { region: REGION },
          identityPoolId: IDENTITY_POOL_ID,
          logins: { [loginProvider]: idToken }
        }),
      });

      try {
        const command = new ScanCommand({
          TableName: TABLE_NAME
        });

        const response = await client.send(command);
        
        if (response.Items && response.Items.length > 0) {
          // Get the most recent item by created_timestamp
          let items = response.Items.map(item => unmarshall(item));
          
          // Filter by workflow_session_id if provided
          if (workflowSessionId) {
            items = items.filter(item => item.workflow_session_id === workflowSessionId);
          }
          
          items.sort((a, b) => new Date(b.created_timestamp) - new Date(a.created_timestamp));
          resolve(items[0]);
        } else {
          resolve(null);
        }
      } catch (error) {
        console.error('Error scanning DynamoDB:', error);
        reject(error);
      }
    });
  });
};
