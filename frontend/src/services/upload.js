import { S3Client, PutObjectCommand } from "@aws-sdk/client-s3";
import { fromCognitoIdentityPool } from "@aws-sdk/credential-providers";

const REGION = process.env.REACT_APP_AWS_REGION || 'us-east-1';
const BUCKET = process.env.REACT_APP_S3_BUCKET || '';
const USER_POOL_ID = process.env.REACT_APP_USER_POOL_ID || '';
const IDENTITY_POOL_ID = process.env.REACT_APP_IDENTITY_POOL_ID || '';

export const uploadFiles = async (files, cognitoUser) => {
  return new Promise((resolve, reject) => {
    cognitoUser.getSession(async (err, session) => {
      if (err) return reject(err);

      const idToken = session.getIdToken().getJwtToken();
      const loginProvider = `cognito-idp.${REGION}.amazonaws.com/${USER_POOL_ID}`;

      const client = new S3Client({
        region: REGION,
        credentials: fromCognitoIdentityPool({
          clientConfig: { region: REGION },
          identityPoolId: IDENTITY_POOL_ID,
          logins: { [loginProvider]: idToken }
        }),
      });

      const sessionId = `upload-${Date.now()}`;
      const prefix = `user-uploads/${sessionId}/`;

      try {
        for (const file of files) {
          const body = await file.arrayBuffer();
          await client.send(new PutObjectCommand({
            Bucket: BUCKET,
            Key: `${prefix}${file.name}`,
            Body: body,
            ContentType: file.type || 'application/octet-stream',
          }));
        }
        resolve(`s3://${BUCKET}/${prefix}`);
      } catch (error) {
        reject(error);
      }
    });
  });
};
