# Backend Integration Guide

## Current Setup

The frontend is currently configured to use **mock data** for demonstration purposes.

## Deployed Backend

The backend infrastructure has been deployed with:
- **S3 Bucket**: `trade-promotion-deductions-782267171941-us-east-1`
- **DynamoDB Tables**: All 5 tables created and populated
- **Sample Documents**: Uploaded to S3

## Integration Options

### Option 1: Mock Mode (Current - Default)
The frontend runs with simulated data. No API required.

```bash
cd frontend
npm start
```

### Option 2: Real Backend via API Gateway (Requires Deployment)

To connect to the real backend, you need to:

1. **Deploy API Gateway + Lambda** (not yet deployed)
   - Create Lambda function with orchestrator agent code
   - Create API Gateway REST API
   - Configure CORS

2. **Configure Frontend**
   ```bash
   cd frontend
   REACT_APP_API_URL=https://your-api-gateway-url.execute-api.us-east-1.amazonaws.com npm start
   ```

### Option 3: Local Backend Testing

Run the backend locally and test via command line:

```bash
cd ../source
python3 main.py s3://trade-promotion-deductions-782267171941-us-east-1/deduction_document_packages/anyretailer_inc/
```

## Next Steps to Enable Full Integration

1. Add Lambda + API Gateway to CDK stack
2. Package agent code as Lambda layer
3. Deploy updated stack
4. Update frontend with API URL
5. Test end-to-end flow

## Current S3 URI

The frontend is pre-configured with the deployed S3 bucket:
```
s3://trade-promotion-deductions-782267171941-us-east-1/deduction_document_packages/anyretailer_inc/
```
