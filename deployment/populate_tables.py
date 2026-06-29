#!/usr/bin/env python3
"""
Script to populate DynamoDB tables with sample trade promotion data
"""

import boto3
import json
import os
from decimal import Decimal

def convert_floats_to_decimal(obj):
    """Recursively convert float values to Decimal for DynamoDB compatibility"""
    if isinstance(obj, float):
        return Decimal(str(obj))
    elif isinstance(obj, dict):
        return {k: convert_floats_to_decimal(v) for k, v in obj.items()}
    elif isinstance(obj, list):
        return [convert_floats_to_decimal(item) for item in obj]
    return obj

def load_config():
    """Load configuration from JSON file"""
    config_path = os.path.join(os.path.dirname(__file__), '..', 'config', 'tpd_config.json')
    with open(config_path, 'r') as f:
        config = json.load(f)
        return convert_floats_to_decimal(config)

def load_campaigns():
    """Load campaigns from JSON file"""
    campaigns_path = os.path.join(os.path.dirname(__file__), '..', 'config', 'campaigns.json')
    with open(campaigns_path, 'r') as f:
        campaigns = json.load(f)
        return convert_floats_to_decimal(campaigns)

def populate_campaigns_table(table_name):
    """Populate the campaigns table with data from JSON file"""
    dynamodb = boto3.resource('dynamodb')
    table = dynamodb.Table(table_name)
    
    campaigns = load_campaigns()
    
    for campaign in campaigns:
        table.put_item(Item=campaign)
        print(f"✅ Added campaign: {campaign['campaign_name']}")

def populate_config_table(table_name):
    """Populate the config table with reference data from JSON file"""
    dynamodb = boto3.resource('dynamodb')
    table = dynamodb.Table(table_name)
    
    # Load configuration from JSON file
    config = load_config()
    
    # Store each configuration section as a separate item
    for config_key, config_value in config.items():
        item = {
            "config_key": config_key,
            "config_value": config_value
        }
        table.put_item(Item=item)
        print(f"⚙️ Added config: {config_key}")

def main():
    """Main function to populate all tables"""
    campaigns_table = os.environ.get('CAMPAIGNS_TABLE', 'trade-promotion-campaigns')
    config_table = os.environ.get('CONFIG_TABLE', 'tpd-config')
    
    print("🚀 Populating trade promotion campaigns table...")
    populate_campaigns_table(campaigns_table)
    
    print("\n⚙️ Populating configuration table...")
    populate_config_table(config_table)
    
    print("\n🎉 All tables populated successfully!")

if __name__ == "__main__":
    main()
