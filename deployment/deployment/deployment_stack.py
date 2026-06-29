from constructs import Construct
from aws_cdk import (
    Stack,
    aws_s3 as s3,
    aws_s3_deployment as s3deploy,
    aws_dynamodb as dynamodb,
    RemovalPolicy,
    CfnOutput,
)

class DeploymentStack(Stack):

    def __init__(self, scope: Construct, construct_id: str, **kwargs) -> None:
        super().__init__(scope, construct_id, **kwargs)

        # Create S3 bucket for trade promotion deductions
        self.bucket = s3.Bucket(
            self, "TradePromotionDeductionsBucket",
            bucket_name=f"trade-promotion-deductions-{self.account}-{self.region}",
            removal_policy=RemovalPolicy.DESTROY,
            auto_delete_objects=True
        )

        # Deploy sample documents to the bucket (all scenario paths)
        for scenario in ["scenario1_perfect_match", "scenario2_high_variance", 
                         "scenario3_missing_agreement", "anyretailer_inc"]:
            s3deploy.BucketDeployment(
                self, f"SampleDocs_{scenario}",
                sources=[s3deploy.Source.asset("../assets/sample_documents")],
                destination_bucket=self.bucket,
                destination_key_prefix=f"deduction_document_packages/{scenario}/"
            )

        # Create DynamoDB table for trade promotion deductions
        self.deductions_table = dynamodb.Table(
            self, "TradePromotionDeductionsTable",
            table_name="trade-promotion-deductions",
            partition_key=dynamodb.Attribute(name="deduction_id", type=dynamodb.AttributeType.STRING),
            billing_mode=dynamodb.BillingMode.PAY_PER_REQUEST,
            removal_policy=RemovalPolicy.DESTROY
        )

        # Add GSI for retailer queries
        self.deductions_table.add_global_secondary_index(
            index_name="retailer-gsi",
            partition_key=dynamodb.Attribute(name="retailer_name_gsi", type=dynamodb.AttributeType.STRING),
            sort_key=dynamodb.Attribute(name="created_timestamp", type=dynamodb.AttributeType.STRING)
        )

        # Add GSI for manufacturer queries
        self.deductions_table.add_global_secondary_index(
            index_name="manufacturer-gsi",
            partition_key=dynamodb.Attribute(name="manufacturer_gsi", type=dynamodb.AttributeType.STRING),
            sort_key=dynamodb.Attribute(name="created_timestamp", type=dynamodb.AttributeType.STRING)
        )

        # Create campaigns table
        self.campaigns_table = dynamodb.Table(
            self, "CampaignsTable",
            table_name="trade-promotion-campaigns",
            partition_key=dynamodb.Attribute(name="campaign_id", type=dynamodb.AttributeType.STRING),
            billing_mode=dynamodb.BillingMode.PAY_PER_REQUEST,
            removal_policy=RemovalPolicy.DESTROY
        )

        # Add GSI for retailer campaigns
        self.campaigns_table.add_global_secondary_index(
            index_name="retailer-campaigns-gsi",
            partition_key=dynamodb.Attribute(name="retailer_id", type=dynamodb.AttributeType.STRING),
            sort_key=dynamodb.Attribute(name="created_date", type=dynamodb.AttributeType.STRING)
        )

        # Add GSI for manufacturer campaigns
        self.campaigns_table.add_global_secondary_index(
            index_name="manufacturer-campaigns-gsi",
            partition_key=dynamodb.Attribute(name="manufacturer_id", type=dynamodb.AttributeType.STRING),
            sort_key=dynamodb.Attribute(name="created_date", type=dynamodb.AttributeType.STRING)
        )

        # Create configuration table for reference data
        self.config_table = dynamodb.Table(
            self, "TPDConfigTable",
            table_name="tpd-config",
            partition_key=dynamodb.Attribute(name="config_key", type=dynamodb.AttributeType.STRING),
            billing_mode=dynamodb.BillingMode.PAY_PER_REQUEST,
            removal_policy=RemovalPolicy.DESTROY
        )

        # Create matching results table
        self.matching_results_table = dynamodb.Table(
            self, "MatchingResultsTable",
            table_name="trade-promotion-matching-results",
            partition_key=dynamodb.Attribute(name="matching_id", type=dynamodb.AttributeType.STRING),
            billing_mode=dynamodb.BillingMode.PAY_PER_REQUEST,
            removal_policy=RemovalPolicy.DESTROY
        )

        # Add GSI for matching results by retailer
        self.matching_results_table.add_global_secondary_index(
            index_name="retailer-matching-gsi",
            partition_key=dynamodb.Attribute(name="retailer_name", type=dynamodb.AttributeType.STRING),
            sort_key=dynamodb.Attribute(name="created_timestamp", type=dynamodb.AttributeType.STRING)
        )

        # Create categorization results table
        self.categorization_results_table = dynamodb.Table(
            self, "CategorizationResultsTable",
            table_name="trade-promotion-categorization-results",
            partition_key=dynamodb.Attribute(name="categorization_id", type=dynamodb.AttributeType.STRING),
            billing_mode=dynamodb.BillingMode.PAY_PER_REQUEST,
            removal_policy=RemovalPolicy.DESTROY
        )

        # Add GSI for categorization results by retailer
        self.categorization_results_table.add_global_secondary_index(
            index_name="retailer-categorization-gsi",
            partition_key=dynamodb.Attribute(name="retailer_name", type=dynamodb.AttributeType.STRING),
            sort_key=dynamodb.Attribute(name="created_timestamp", type=dynamodb.AttributeType.STRING)
        )

        # Create agent workflow status table
        self.workflow_status_table = dynamodb.Table(
            self, "AgentWorkflowStatusTable",
            table_name="AgentWorkflowStatus",
            partition_key=dynamodb.Attribute(name="deduction_id", type=dynamodb.AttributeType.STRING),
            billing_mode=dynamodb.BillingMode.PAY_PER_REQUEST,
            removal_policy=RemovalPolicy.DESTROY
        )

        # Outputs
        CfnOutput(self, "S3BucketName", value=self.bucket.bucket_name)
        CfnOutput(self, "DeductionsTableName", value=self.deductions_table.table_name)
        CfnOutput(self, "CampaignsTableName", value=self.campaigns_table.table_name)
        CfnOutput(self, "ConfigTableName", value=self.config_table.table_name)
        CfnOutput(self, "MatchingResultsTableName", value=self.matching_results_table.table_name)
        CfnOutput(self, "CategorizationResultsTableName", value=self.categorization_results_table.table_name)