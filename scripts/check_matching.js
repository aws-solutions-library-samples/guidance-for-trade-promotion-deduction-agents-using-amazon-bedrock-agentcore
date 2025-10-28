// Quick test to see if matching_results field exists in DynamoDB
const AWS = require('aws-sdk');
const dynamodb = new AWS.DynamoDB.DocumentClient({ region: 'us-east-1' });

dynamodb.scan({
  TableName: 'trade-promotion-deductions',
  Limit: 1
}).promise()
  .then(data => {
    if (data.Items && data.Items[0]) {
      console.log('Has matching_results:', 'matching_results' in data.Items[0]);
      console.log('Keys:', Object.keys(data.Items[0]));
    }
  })
  .catch(err => console.error(err));
