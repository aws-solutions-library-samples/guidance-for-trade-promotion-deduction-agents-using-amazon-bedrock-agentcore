# Frontend Demo Guide

## Overview

A minimal React frontend demonstrating the Trade Promotion Deduction Agent system powered by Amazon Bedrock AgentCore.

## What It Shows

✅ **Multi-Agent Workflow** - Visualizes 4 agents working together
✅ **Real-time Processing** - Live agent activity logs
✅ **Three-Way Matching** - Shows validation across remittance, campaign, and sales data
✅ **Results Dashboard** - Displays confidence scores and matching details

## Quick Start

```bash
cd frontend
npm install
npm start
```

Visit: http://localhost:3000

## Features

### 1. Agent Activity Log
Watch agents process deductions in real-time:
- 🤖 **Orchestrator** - Coordinates workflow
- 📄 **Data Agent** - Extracts S3 documents
- 🏷️ **Categorization Agent** - Classifies deduction type
- 🔍 **Matching Agent** - Performs three-way validation

### 2. Results Panel
Shows detailed matching results:
- Deduction ID and status
- Claimed vs validated amounts
- Variance analysis
- Confidence score (85%+ for auto-approval)
- Processing time

### 3. Interactive Demo
- Enter S3 URI
- Click "Process Deduction"
- Watch the workflow execute
- View comprehensive results

## Architecture Visualization

```
┌─────────────────┐
│  Orchestrator   │
└────────┬────────┘
         │
    ┌────▼────┐
    │  Data   │ → Extract from S3
    └────┬────┘
         │
  ┌──────▼──────┐
  │Categorization│ → Classify type
  └──────┬───────┘
         │
   ┌─────▼─────┐
   │ Matching  │ → Three-way match
   └─────┬─────┘
         │
    ┌────▼────┐
    │ Results │ → DynamoDB
    └─────────┘
```

## Current State

**Demo Mode** - Simulates agent workflow with mock data

## To Connect Real Backend

1. Deploy CDK stack: `cd deployment && cdk deploy`
2. Create API Gateway endpoints for agent invocation
3. Update `src/api.js` with actual API URLs
4. Set environment variables in `.env`

## File Structure

```
frontend/
├── public/
│   └── index.html
├── src/
│   ├── App.js          # Main component
│   ├── App.css         # Styling
│   ├── api.js          # API calls (mock)
│   └── index.js        # Entry point
├── package.json
└── README.md
```

## Technologies

- React 18
- CSS Grid/Flexbox
- Axios (for future API integration)

## Demo Data

The simulation shows:
- Retailer: AnyRetailer Inc.
- Campaign: Buy 3, Get 1 Free
- Claimed: $5,000
- Validated: $4,875
- Confidence: 94.5%
- Status: AUTO_APPROVED

This matches the sample data in `/assets/sample_documents/`
