import json
import boto3
from strands import tool

@tool
def get_campaign_by_id(campaign_id: str) -> str:
    """
    Retrieve a specific trade promotion campaign by ID from DynamoDB.
    
    Args:
        campaign_id: Campaign ID to retrieve
        
    Returns:
        Campaign data in JSON format
    """
    dynamodb = boto3.resource('dynamodb')
    try:
        table = dynamodb.Table('trade-promotion-campaigns')
        response = table.get_item(Key={'campaign_id': campaign_id})
        
        if 'Item' in response:
            return json.dumps(response['Item'], indent=2)
        else:
            return json.dumps({"error": f"Campaign {campaign_id} not found"}, indent=2)
    except Exception as e:
        return json.dumps({"error": str(e, indent=2)})

@tool
def get_campaigns_by_retailer(retailer_id: str) -> str:
    """
    Retrieve all campaigns for a specific retailer from DynamoDB.
    
    Args:
        retailer_id: Retailer ID to search for
        
    Returns:
        List of campaigns in JSON format
    """
    dynamodb = boto3.resource('dynamodb')
    try:
        table = dynamodb.Table('trade-promotion-campaigns')
        response = table.query(
            IndexName='retailer-campaigns-gsi',
            KeyConditionExpression='retailer_id = :retailer_id',
            ExpressionAttributeValues={':retailer_id': retailer_id}
        )
        
        campaigns = response.get('Items', [])
        return json.dumps({"campaigns": campaigns, "count": len(campaigns, indent=2)})
    except Exception as e:
        return json.dumps({"error": str(e, indent=2)})

@tool
def get_campaigns_by_manufacturer(manufacturer_id: str) -> str:
    """
    Retrieve all campaigns for a specific manufacturer from DynamoDB.
    
    Args:
        manufacturer_id: Manufacturer ID to search for
        
    Returns:
        List of campaigns in JSON format
    """
    dynamodb = boto3.resource('dynamodb')
    try:
        table = dynamodb.Table('trade-promotion-campaigns')
        response = table.query(
            IndexName='manufacturer-campaigns-gsi',
            KeyConditionExpression='manufacturer_id = :manufacturer_id',
            ExpressionAttributeValues={':manufacturer_id': manufacturer_id}
        )
        
        campaigns = response.get('Items', [])
        return json.dumps({"campaigns": campaigns, "count": len(campaigns, indent=2)})
    except Exception as e:
        return json.dumps({"error": str(e, indent=2)})

@tool
def get_campaign_by_deal_sheet(deal_sheet_id: str) -> str:
    """
    Retrieve campaign information by deal sheet ID from DynamoDB.
    
    Args:
        deal_sheet_id: Deal sheet ID to search for
        
    Returns:
        Campaign data in JSON format
    """
    dynamodb = boto3.resource('dynamodb')
    try:
        table = dynamodb.Table('trade-promotion-campaigns')
        response = table.scan(
            FilterExpression='deal_sheet_id = :deal_sheet_id',
            ExpressionAttributeValues={':deal_sheet_id': deal_sheet_id}
        )
        
        items = response.get('Items', [])
        if items:
            return json.dumps(items[0], indent=2)
        else:
            return json.dumps({"error": f"Campaign with deal sheet {deal_sheet_id} not found"}, indent=2)
    except Exception as e:
        return json.dumps({"error": str(e, indent=2)})

@tool
def validate_campaign_data(extracted_data: str) -> str:
    """
    Validate extracted deduction data against campaign information from DynamoDB.
    
    Args:
        extracted_data: Extracted deduction data in JSON format
        
    Returns:
        Validation results with campaign comparison
    """
    try:
        data = json.loads(extracted_data)
        deal_sheet_id = data.get('deal_sheet_id')
        
        if not deal_sheet_id:
            return json.dumps({"error": "No deal sheet ID found in extracted data"}, indent=2)
        
        # Get campaign data
        campaign_response = get_campaign_by_deal_sheet(deal_sheet_id)
        campaign_data = json.loads(campaign_response)
        
        if "error" in campaign_data:
            return json.dumps({"validation_status": "failed", "reason": "Campaign not found"}, indent=2)
        
        validation_results = {
            "validation_status": "passed",
            "campaign_match": True,
            "discrepancies": [],
            "campaign_data": campaign_data
        }
        
        # Validate key fields
        validations = [
            ("retailer_name", "retailer_name"),
            ("manufacturer", "manufacturer_name"),
            ("product_sku", "product_sku"),
            ("promotion_type", "promotion_type"),
            ("unit_cost", "unit_cost")
        ]
        
        for data_field, campaign_field in validations:
            if data_field in data and campaign_field in campaign_data:
                data_value = str(data[data_field]).strip()
                campaign_value = str(campaign_data[campaign_field]).strip()
                
                if data_value != campaign_value:
                    validation_results["discrepancies"].append({
                        "field": data_field,
                        "extracted_value": data_value,
                        "campaign_value": campaign_value
                    })
        
        if validation_results["discrepancies"]:
            validation_results["validation_status"] = "warning"
        
        return json.dumps(validation_results, indent=2)
    except Exception as e:
        return json.dumps({"error": str(e, indent=2)})

@tool
def get_all_campaigns(status_filter: str = None) -> str:
    """
    Retrieve all campaigns from DynamoDB with optional status filtering.
    
    Args:
        status_filter: Optional status to filter by (Active, Completed, Planned)
        
    Returns:
        List of all campaigns in JSON format
    """
    dynamodb = boto3.resource('dynamodb')
    try:
        table = dynamodb.Table('trade-promotion-campaigns')
        
        if status_filter:
            response = table.scan(
                FilterExpression='#status = :status',
                ExpressionAttributeNames={'#status': 'status'},
                ExpressionAttributeValues={':status': status_filter}
            )
        else:
            response = table.scan()
        
        campaigns = response.get('Items', [])
        return json.dumps({"campaigns": campaigns, "count": len(campaigns, indent=2)})
    except Exception as e:
        return json.dumps({"error": str(e, indent=2)})

@tool
def calculate_expected_deduction(campaign_id: str, actual_units_sold: int) -> str:
    """
    Calculate expected deduction amount based on campaign data and actual sales.
    
    Args:
        campaign_id: Campaign ID to get promotion details
        actual_units_sold: Actual units sold during promotion
        
    Returns:
        Expected deduction calculation in JSON format
    """
    try:
        # Get campaign data
        campaign_response = get_campaign_by_id(campaign_id)
        campaign_data = json.loads(campaign_response)
        
        if "error" in campaign_data:
            return json.dumps({"error": "Campaign not found"}, indent=2)
        
        promotion_type = campaign_data.get('promotion_type', '')
        unit_cost = float(campaign_data.get('unit_cost', 0))
        
        calculation = {
            "campaign_id": campaign_id,
            "promotion_type": promotion_type,
            "unit_cost": unit_cost,
            "actual_units_sold": actual_units_sold,
            "expected_deduction": 0,
            "calculation_method": ""
        }
        
        # Calculate based on promotion type
        if "Buy 3, Get 1 Free" in promotion_type:
            free_units = actual_units_sold // 4
            calculation["expected_deduction"] = free_units * unit_cost
            calculation["calculation_method"] = f"Free units: {free_units} × ${unit_cost}"
            
        elif "20% Off" in promotion_type:
            discount_amount = actual_units_sold * unit_cost * 0.20
            calculation["expected_deduction"] = discount_amount
            calculation["calculation_method"] = f"{actual_units_sold} units × ${unit_cost} × 20%"
            
        elif "Buy 2, Get 1 at 50% Off" in promotion_type:
            discounted_units = actual_units_sold // 3
            discount_amount = discounted_units * unit_cost * 0.50
            calculation["expected_deduction"] = discount_amount
            calculation["calculation_method"] = f"Discounted units: {discounted_units} × ${unit_cost} × 50%"
            
        elif "$1.00 Off When You Buy 3" in promotion_type:
            qualifying_sets = actual_units_sold // 3
            calculation["expected_deduction"] = qualifying_sets * 1.00
            calculation["calculation_method"] = f"Qualifying sets: {qualifying_sets} × $1.00"
        
        calculation["expected_deduction"] = round(calculation["expected_deduction"], 2)
        return json.dumps(calculation, indent=2)
        
    except Exception as e:
        return json.dumps({"error": str(e, indent=2)})
