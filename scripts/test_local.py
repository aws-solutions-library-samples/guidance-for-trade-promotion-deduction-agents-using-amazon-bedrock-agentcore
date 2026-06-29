#!/usr/bin/env python3
"""
Local testing script for trade promotion deduction agents
"""

import sys
sys.path.append('source')
from agents.orchestrator_agent.orchestrator_agent import orchestrator_agent


def test_with_sample_data():
    """Test the workflow with sample documents"""
    # Use the sample documents directory as test data
    sample_path = "assets/sample_documents/"
    
    # Real S3 URI with deployed documents
    test_s3_uri = "s3://trade-promotion-deductions-YOUR_ACCOUNT_ID-YOUR_REGION/deduction_document_packages/anyretailer_inc/"
    
    print("🧪 Testing Trade Promotion Deduction Agents Workflow")
    print("=" * 50)
    print(f"📁 Sample documents path: {sample_path}")
    print(f"☁️ Real S3 URI: {test_s3_uri}")
    print("-" * 50)
    
    try:
        # Test the orchestrator with mock data
        result = orchestrator_agent(test_s3_uri)
        print("✅ Test Results:")
        print(result)
        return True
    except Exception as e:
        print(f"❌ Test failed: {str(e)}")
        return False

if __name__ == "__main__":
    success = test_with_sample_data()
    sys.exit(0 if success else 1)
