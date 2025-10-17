// API Configuration
// Set REACT_APP_API_URL environment variable to use real backend
// Otherwise falls back to mock data for demonstration

import axios from 'axios';

const API_BASE_URL = process.env.REACT_APP_API_URL;
const USE_MOCK = !API_BASE_URL;

// Mock data for demonstration
const mockProcessDeduction = async (s3Uri) => {
  await new Promise(resolve => setTimeout(resolve, 2000));
  
  return {
    success: true,
    deduction_id: 'DED-2024-' + Math.floor(Math.random() * 10000),
    retailer: 'AnyRetailer Inc.',
    manufacturer: 'CleanCo Products',
    campaign_id: 'DS-2024-001',
    promotion_type: 'Buy 3, Get 1 Free',
    claimed_amount: 5000.00,
    validated_amount: 4875.00,
    variance: 2.5,
    units_sold: 8000,
    expected_volume: 7800,
    match_status: 'AUTO_APPROVED',
    confidence_score: 94.5,
    processing_time: '3.2s',
    agent_logs: [
      { agent: 'orchestrator', message: 'Workflow initiated', timestamp: Date.now() },
      { agent: 'data', message: 'Documents extracted from S3', timestamp: Date.now() + 1000 },
      { agent: 'matching', message: 'Three-way match completed', timestamp: Date.now() + 2000 },
      { agent: 'categorization', message: 'Classified as Off-Invoice', timestamp: Date.now() + 3000 }
    ]
  };
};

// Real API integration
const realProcessDeduction = async (s3Uri) => {
  const response = await axios.post(`${API_BASE_URL}/process`, { s3Uri });
  return response.data;
};

// Export the appropriate implementation
export const processDeduction = USE_MOCK ? mockProcessDeduction : realProcessDeduction;
