#!/usr/bin/env python3
"""
Update tpd-config DynamoDB table with configuration data from tpd_config.json
"""

import json
import os
import boto3
from decimal import Decimal

def convert_floats_to_decimal(obj):
    """Convert float values to Decimal for DynamoDB compatibility"""
    if isinstance(obj, float):
        return Decimal(str(obj))
    elif isinstance(obj, dict):
        return {k: convert_floats_to_decimal(v) for k, v in obj.items()}
    elif isinstance(obj, list):
        return [convert_floats_to_decimal(v) for v in obj]
    return obj

def update_config_table():
    """Update DynamoDB table with config data from JSON file"""
    
    # Load config from JSON file
    with open('config/tpd_config.json', 'r') as f:
        config_data = json.load(f)
    
    # Initialize DynamoDB
    dynamodb = boto3.resource('dynamodb')
    table = dynamodb.Table(os.environ.get('CONFIG_TABLE', 'tpd-config'))
    
    # Update each config section
    for config_key, config_value in config_data.items():
        try:
            # Convert floats to Decimal for DynamoDB
            converted_value = convert_floats_to_decimal(config_value)
            
            # Put item in DynamoDB
            table.put_item(
                Item={
                    'config_key': config_key,
                    'config_value': converted_value
                }
            )
            print(f"✅ Updated {config_key}")
            
        except Exception as e:
            print(f"❌ Failed to update {config_key}: {str(e)}")
    
    print(f"\n🎉 Configuration update complete!")

if __name__ == "__main__":
    print("🚀 Updating tpd-config DynamoDB table...")
    update_config_table()
