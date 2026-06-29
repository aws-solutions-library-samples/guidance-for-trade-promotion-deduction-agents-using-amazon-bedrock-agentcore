# Trade Promotion Deduction Agent - Frontend

React frontend to demonstrate the multi-agent trade promotion deduction processing system.

## Features

- **Real-time Agent Activity Log** - Watch agents process deductions step-by-step
- **Three-Way Matching Visualization** - See validation results across remittance, campaign, and sales data
- **Interactive Demo** - Simulates the complete agent workflow
- **Responsive Design** - Works on desktop and mobile

## Quick Start

```bash
# Install dependencies
npm install

# Start development server
npm start
```

The app will open at http://localhost:3000

## Demo Flow

1. Enter S3 URI for document package
2. Click "Process Deduction"
3. Watch agents work:
   - **Data Agent** extracts documents
   - **Categorization Agent** classifies deduction type
   - **Matching Agent** performs three-way validation
4. View detailed matching results with confidence scores

## Architecture

```
Orchestrator Agent
    ↓
Data Agent (S3 extraction)
    ↓
Categorization Agent (classify)
    ↓
Matching Agent (three-way match)
    ↓
Results (DynamoDB)
```

## Note

This is a **demonstration frontend** that simulates the agent workflow. To connect to actual AWS backend:

1. Deploy the CDK stack from `/deployment`
2. Create API Gateway endpoints
3. Update `App.js` to call real APIs instead of simulation
