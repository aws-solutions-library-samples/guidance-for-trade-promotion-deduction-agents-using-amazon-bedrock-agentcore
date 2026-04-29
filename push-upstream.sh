#!/bin/bash
set -e
cd /Users/dxconnel/Code/trade-promotion-deduction

echo "Enter your GitHub PAT for aws-solutions-library-samples:"
read -s TOKEN

git remote set-url upstream "https://signumfidei:${TOKEN}@github.com/aws-solutions-library-samples/guidance-for-trade-promotion-deduction-agents-using-amazon-bedrock-agentcore.git"
echo "Fetching upstream main..."
git fetch upstream main
echo "Rebasing onto upstream/main..."
git rebase upstream/main
echo "Pushing branch..."
git push upstream security-fixes-and-guidance-docs
echo "✅ Done! Branch pushed to aws-solutions-library-samples"

# Clean token from remote URL
git remote set-url upstream https://github.com/aws-solutions-library-samples/guidance-for-trade-promotion-deduction-agents-using-amazon-bedrock-agentcore.git
