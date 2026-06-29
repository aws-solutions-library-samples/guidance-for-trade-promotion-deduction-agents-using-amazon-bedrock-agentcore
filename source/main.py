#!/usr/bin/env python3
"""
Trade Promotion Deduction Processing Application
Main entry point for the multi-agent workflow
"""

import sys
from agents.orchestrator_agent.orchestrator_agent import orchestrator_agent

def main():
    """Main application entry point"""
    if len(sys.argv) != 2:
        print("❌ Usage: python main.py <s3_document_package_uri>")
        print("💡 Example: python main.py s3://trade-promotion-bucket/documents/package-001/")
        sys.exit(1)
    
    s3_uri = sys.argv[1]
    print(f"🚀 Processing trade promotion deduction package: {s3_uri}")
    print("-" * 60)
    
    try:
        # Start the orchestrated workflow
        result = orchestrator_agent(s3_uri)
        print("✅ Processing Results:")
        print(result)
        
    except Exception as e:
        print(f"❌ Error processing document package: {str(e)}")
        sys.exit(1)

if __name__ == "__main__":
    main()
