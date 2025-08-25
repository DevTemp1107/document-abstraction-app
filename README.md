# Azure AI Agents Document Insights

A Streamlit-based web application that connects to Azure AI Project agents to analyze documents and extract insights using Azure's multi-agent system.

## Features

- 🤖 **Azure AI Agents Integration**: Connect directly to your Azure AI Project agents
- 📁 **Multi-format Document Support**: Upload and analyze PDF, images, DOCX, XLSX, TXT, and CSV files
- 🧵 **Thread Management**: Maintain conversation context across multiple document analyses
- 💬 **Interactive Results**: View agent responses in a structured, tile-based format
- 📊 **Processing History**: Track all your document analysis jobs
- 💾 **Export Options**: Download results as JSON or conversation as TXT
- 🔐 **Secure Authentication**: Uses Azure AD authentication with environment variables

## Prerequisites

- Python 3.8 or higher
- Azure AI Project with configured agents
- Azure AD application registration with appropriate permissions
- Valid Azure subscription

## Installation

1. **Clone or download the application files**

2. **Install required dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

3. **Set up environment variables**:
   Create a `.env` file in the project root with the following variables:
   ```env
   TENANT-ID=your-azure-tenant-id
   CLIENT-ID=your-azure-client-id
   CLIENT-SECRET=your-azure-client-secret
   AGENT-PROJECT-ENDPOINT=https://your-project-endpoint.services.ai.azure.com/api/projects/your_project_name
   ```

## Azure Setup Requirements

### 1. Azure AD App Registration
- Create an Azure AD application registration
- Generate a client secret
- Note down the Tenant ID and Client ID

### 2. Azure AI Project
- Create an Azure AI Project in Azure AI Studio
- Configure and deploy your agents
- Ensure your agents have the necessary instructions for document analysis
- Get the project endpoint URL

### 3. Permissions
Ensure your Azure AD application has the necessary permissions to:
- Access Azure AI Services
- Read and execute agents in your AI Project

## Usage

1. **Start the application**:
   ```bash
   streamlit run app.py
   ```

2. **Configure Connection**:
   - The app will load credentials from your `.env` file
   - Click "🔌 Connect to Project" to establish connection
   - Verify connection status in the sidebar

3. **Select Agent**:
   - Choose from available agents in your project
   - Each agent should have pre-configured instructions for document analysis

4. **Upload Documents**:
   - Support for multiple file formats: PDF, PNG, JPG, DOCX, XLSX, TXT, CSV
   - Multiple files can be uploaded simultaneously
   - File details are displayed before processing

5. **Analyze Documents**:
   - Click "🚀 Analyze Documents" to start processing
   - Monitor progress through status indicators
   - View results in structured tiles

6. **Manage Conversations**:
   - Use existing thread for follow-up questions
   - Create new thread for fresh conversations
   - View conversation history

## File Structure

```
project/
├── app.py              # Main Streamlit application
├── .env               # Environment variables (not in repo)
├── requirements.txt   # Python dependencies
└── README.md         # This file
```

## Configuration Details

### Environment Variables
- `TENANT-ID`: Your Azure AD tenant identifier
- `CLIENT-ID`: Azure AD application client ID
- `CLIENT-SECRET`: Azure AD application client secret
- `AGENT-PROJECT-ENDPOINT`: Full URL to your Azure AI Project

### Agent Configuration
Your agents should be configured with instructions for:
- Document text extraction
- Content analysis and summarization
- Key information identification
- Structured output formatting (preferably JSON)

## Features Walkthrough

### Document Processing
- **PDF Text Extraction**: Automatically extracts text from PDF files using PyPDF2
- **Multi-file Support**: Process multiple documents in a single request
- **File Validation**: Supports common document and image formats

### Agent Communication
- **Thread-based Conversations**: Maintains context across interactions
- **Structured Prompts**: Sends document content with analysis instructions
- **Response Handling**: Parses JSON responses for structured display

### Results Display
- **Tile-based Layout**: Clean, organized display of extracted information
- **Confidence Scores**: Shows confidence levels for extracted data
- **Hierarchical Structure**: Nested data displayed with proper indentation
- **Raw Data Access**: Full JSON download available

### Session Management
- **Processing History**: Keeps track of all analysis jobs
- **Thread Persistence**: Maintains active conversations
- **State Management**: Preserves connection and agent selection

## Troubleshooting

### Common Issues

**"Azure AI Projects SDK not installed"**
```bash
pip install azure-ai-projects azure-identity
```

**"Failed to connect to Azure AI Project"**
- Verify your `.env` file contains correct credentials
- Check if your Azure AD app has necessary permissions
- Ensure the project endpoint URL is correct

**"ItemPaged object is not subscriptable"**
- This error is handled in the current version
- If it persists, ensure you're using the latest version of azure-ai-projects

**"No agents available"**
- Verify your Azure AI Project has deployed agents
- Check if the credentials have access to the project
- Ensure agents are properly configured and running

### Performance Tips
- **File Size**: Keep uploaded files under 10MB for optimal performance
- **Thread Management**: Create new threads for unrelated document sets
- **Agent Selection**: Use specific agents trained for your document types

## API Rate Limits
- Be aware of Azure AI service rate limits
- The app handles most common scenarios automatically
- For high-volume usage, consider implementing retry logic

## Security Notes
- Never commit `.env` files to version control
- Rotate client secrets regularly
- Use least-privilege access for Azure AD applications
- Monitor Azure costs and usage

## Contributing
When contributing to this project:
1. Follow Python PEP 8 style guidelines
2. Test with multiple file types and sizes
3. Verify Azure connection handling
4. Update documentation for new features

## License
This project is provided as-is for educational and development purposes.

## Support
For issues related to:
- **Azure AI Services**: Check Azure documentation and support
- **Application bugs**: Review the troubleshooting section
- **Feature requests**: Consider the project scope and Azure capabilities

---

**Last Updated**: 08/25/2025
**Version**: 1.0.0  
**Compatible with**: Azure AI Projects SDK, Streamlit 1.28+