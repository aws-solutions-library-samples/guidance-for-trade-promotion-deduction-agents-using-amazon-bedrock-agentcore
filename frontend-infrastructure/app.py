#!/usr/bin/env python3
import aws_cdk as cdk
from frontend_stack import FrontendStack

app = cdk.App()
FrontendStack(app, "TradePromotionFrontendStack",
    env=cdk.Environment(
        account=app.node.try_get_context("account"),
        region=app.node.try_get_context("region") or "us-east-1"
    )
)

app.synth()
