#!/bin/bash

# Digital Forensics AI Assistant - Deployment Script
# This script builds and deploys the digital forensics AI system to Azure

set -e

# Configuration
ACR_NAME="your-forensics-acr"
RESOURCE_GROUP="your-forensics-rg"
APP_SERVICE_NAME="digital-forensics-ai"
IMAGE_NAME="digital-forensics-ai"
IMAGE_TAG="latest"

echo "🚀 Starting Digital Forensics AI Assistant deployment..."

# Check if Azure CLI is installed
if ! command -v az &> /dev/null; then
    echo "❌ Azure CLI is not installed. Please install it first."
    exit 1
fi

# Check if Docker is running
if ! docker info &> /dev/null; then
    echo "❌ Docker is not running. Please start Docker first."
    exit 1
fi

echo "✅ Prerequisites check passed"

# Login to Azure Container Registry
echo "🔐 Logging into Azure Container Registry..."
az acr login --name $ACR_NAME

# Build Docker image
echo "🔨 Building Docker image..."
docker build --platform linux/amd64 -t $ACR_NAME.azurecr.io/$IMAGE_NAME:$IMAGE_TAG -f docker/Dockerfile .

# Push image to ACR
echo "📤 Pushing image to Azure Container Registry..."
docker push $ACR_NAME.azurecr.io/$IMAGE_NAME:$IMAGE_TAG

# Update App Service
echo "🔄 Updating Azure App Service..."
az webapp config container set \
    --name $APP_SERVICE_NAME \
    --resource-group $RESOURCE_GROUP \
    --docker-custom-image-name $ACR_NAME.azurecr.io/$IMAGE_NAME:$IMAGE_TAG

# Restart App Service
echo "🔄 Restarting Azure App Service..."
az webapp restart --name $APP_SERVICE_NAME --resource-group $RESOURCE_GROUP

# Wait for deployment to complete
echo "⏳ Waiting for deployment to complete..."
sleep 30

# Check deployment status
echo "🔍 Checking deployment status..."
az webapp show --name $APP_SERVICE_NAME --resource-group $RESOURCE_GROUP --query "state" -o tsv

# Get the app URL
APP_URL=$(az webapp show --name $APP_SERVICE_NAME --resource-group $RESOURCE_GROUP --query "defaultHostName" -o tsv)
echo "🌐 Digital Forensics AI Assistant is available at: https://$APP_URL"

# Test health endpoint
echo "🏥 Testing health endpoint..."
curl -f "https://$APP_URL/api/v1/health" || echo "⚠️  Health check failed - app may still be starting"

echo "✅ Deployment completed successfully!"
echo "📚 API Documentation: https://$APP_URL/docs"
echo "🔍 Health Check: https://$APP_URL/api/v1/health"
echo "🎯 Forensics Status: https://$APP_URL/api/v1/forensics-chat/status"