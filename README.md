# Digital Forensics AI Assistant

A specialized AI-powered system designed to assist digital forensics investigators with evidence analysis, case management, and technical guidance. Built with FastAPI, Azure AI services, and advanced RAG (Retrieval-Augmented Generation) capabilities.

## 🎯 Project Overview

This project demonstrates the integration of multiple AI models (Llama 3.3 70B and GPT-4o) to create a comprehensive digital forensics assistant. The system provides specialized endpoints for different types of forensics analysis while maintaining conversation context and case document management.

## 🚀 Key Features

### AI Model Integration
- **Llama 3.3 70B**: Advanced reasoning for complex forensics analysis
- **GPT-4o**: Comprehensive forensics knowledge and technical guidance
- **Model Registry**: Dynamic model management and health monitoring

### Specialized Forensics Capabilities
- **Evidence Analysis**: Detailed analysis of digital artifacts and evidence
- **Malware Analysis**: Threat assessment and analysis procedures
- **Network Forensics**: Traffic analysis and intrusion detection guidance
- **Case Document Management**: RAG-powered document search and context generation

### Technical Architecture
- **FastAPI Framework**: High-performance, modern API with automatic documentation
- **Azure Integration**: Container Registry, App Service, Blob Storage
- **RAG System**: Enhanced document retrieval with forensics-specific terminology
- **Docker Containerization**: Production-ready deployment with security best practices

## 🛠️ Technology Stack

- **Backend**: FastAPI, Python 3.11
- **AI Models**: Azure OpenAI (GPT-4o), Azure AI Foundry (Llama 3.3 70B)
- **Storage**: Azure Blob Storage for case documents
- **Containerization**: Docker with distroless base image
- **Authentication**: JWT tokens and API key management
- **Monitoring**: Structured logging and health checks

## 📁 Project Structure

```
digital-forensics-ai/
├── src/                          # Main application code
│   ├── api/                      # FastAPI routes and main app
│   │   ├── main.py              # Application entry point
│   │   ├── enhanced_chat_routes.py # Forensics-specific endpoints
│   │   └── routes.py            # General API routes
│   ├── config/                   # Configuration management
│   │   └── settings.py          # Application settings
│   ├── models/                   # AI model clients
│   │   ├── base.py              # Abstract model interfaces
│   │   ├── llama_client.py      # Llama 3.3 70B client
│   │   └── gpt4o_client.py      # GPT-4o client
│   └── utils/                    # Utilities and services
│       ├── enhanced_rag_system.py # RAG implementation
│       ├── auth.py               # Authentication utilities
│       └── retry.py              # Retry logic
├── rag/                          # RAG management scripts
│   └── manage_variations.py     # Forensics terminology management
├── docker/                       # Container configuration
│   └── Dockerfile               # Production container setup
├── requirements.txt              # Python dependencies
└── README.md                    # This documentation
```

## 🔧 Installation & Setup

### Prerequisites
- Python 3.11+
- Docker
- Azure subscription with:
  - Container Registry (ACR)
  - App Service
  - Blob Storage
  - OpenAI/Foundry access

### Local Development

1. **Clone and Install Dependencies**
   ```bash
   git clone <repository-url>
   cd digital-forensics-ai
   pip install -r requirements.txt
   ```

2. **Run Locally**
   ```bash
   python -m src.api.main
   # Or using uvicorn
   uvicorn src.api.main:app --reload
   ```

## 🚀 Deployment

### Docker Deployment

1. **Build Docker Image**
   ```bash
   docker build --platform linux/amd64 -t digital-forensics-ai:latest -f docker/Dockerfile .
   ```

2. **Run Container**
   ```bash
   docker run -p 8000:8000 digital-forensics-ai:latest
   ```

### Azure Deployment

1. **Build and Push to ACR**
   ```bash
   docker build --platform linux/amd64 -t your-acr.azurecr.io/digital-forensics-ai:latest -f docker/Dockerfile .
   docker push your-acr.azurecr.io/digital-forensics-ai:latest
   ```

2. **Deploy to App Service**
   ```bash
   az webapp config container set \
     --name your-app-service \
     --resource-group your-resource-group \
     --docker-custom-image-name your-acr.azurecr.io/digital-forensics-ai:latest
   ```

## 📡 API Endpoints

### Forensics Analysis Endpoints
- `POST /api/v1/forensics-chat/analyze-evidence` - Evidence analysis
- `POST /api/v1/forensics-chat/malware-analysis` - Malware analysis
- `POST /api/v1/forensics-chat/network-forensics` - Network forensics

### Case Management
- `POST /api/v1/forensics-chat/case-documents/upload` - Upload case documents
- `GET /api/v1/forensics-chat/case-documents/search` - Search case documents
- `GET /api/v1/forensics-chat/context/generate` - Generate analysis context

### System Endpoints
- `GET /api/v1/health` - Health check
- `GET /api/v1/forensics-chat/status` - System status
- `GET /docs` - API documentation (Swagger UI)

## 🔍 Usage Examples

### Evidence Analysis
```bash
curl -X POST "https://your-app.azurewebsites.net/api/v1/forensics-chat/analyze-evidence" \
  -H "X-API-Key: your-api-key" \
  -H "Content-Type: application/json" \
  -d '{
    "model": "llama",
    "messages": [{"role": "user", "content": "How do I analyze Windows registry artifacts for evidence of malware?"}],
    "max_tokens": 2000,
    "temperature": 0.3
  }'
```

### Case Document Upload
```bash
curl -X POST "https://your-app.azurewebsites.net/api/v1/forensics-chat/case-documents/upload" \
  -H "X-API-Key: your-api-key" \
  -H "Content-Type: application/json" \
  -d '{
    "title": "Case Evidence Report",
    "content": "Detailed analysis of digital evidence...",
    "doc_type": "evidence"
  }'
```

## 🧪 Testing

### Health Check
```bash
curl -X GET "https://your-app.azurewebsites.net/api/v1/health" \
  -H "X-API-Key: your-api-key"
```

### System Status
```bash
curl -X GET "https://your-app.azurewebsites.net/api/v1/forensics-chat/status" \
  -H "X-API-Key: your-api-key"
```

## 📊 Key Technical Achievements

### Model Integration
- Successfully integrated two different AI models (Llama 3.3 70B and GPT-4o)
- Implemented model registry pattern for dynamic model management
- Added specialized forensics prompts for each model

### RAG System
- Built custom RAG system with forensics-specific terminology
- Implemented document search with relevance scoring
- Added context generation for improved analysis responses

### Production Readiness
- Docker containerization with security best practices
- Comprehensive error handling and logging
- Health checks and monitoring endpoints
- Rate limiting and authentication

### API Design
- RESTful API design with clear endpoint separation
- Specialized endpoints for different forensics analysis types
- Comprehensive API documentation with Swagger UI

## 🔮 Future Enhancements

### Planned Features
- **Vector Search**: Semantic search using embeddings for better document retrieval
- **Multi-Modal Analysis**: Support for image and file analysis
- **Timeline Analysis**: Automated timeline generation from case documents
- **Report Generation**: Automated forensics report generation
- **Integration APIs**: Connect with popular forensics tools

### Technical Improvements
- **Microservices Architecture**: Decompose into specialized services
- **Event-Driven Processing**: Async processing for large case files
- **Advanced Caching**: Redis integration for improved performance
- **Comprehensive Testing**: Unit, integration, and E2E test suites

## 📞 Support

### Documentation
- API Documentation: `https://your-app.azurewebsites.net/docs`
- Health Check: `https://your-app.azurewebsites.net/api/v1/health`
- System Status: `https://your-app.azurewebsites.net/api/v1/forensics-chat/status`

---

**Note**: This system is designed for educational and demonstration purposes. For production use in actual forensics investigations, ensure compliance with legal requirements and consult with legal professionals.
