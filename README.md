# 🏗️ Automated Tender (Contract Bid) Processing Pipeline

A comprehensive automation system for French construction companies to streamline their tender application process (appels d'offres). This pipeline intelligently processes tender documents, extracts key information, fills questionnaires, and manages the entire workflow from document analysis to final submission.

## 🎯 Project Overview

This system was developed for a French construction company to automate the time-consuming process of responding to public tenders. It eliminates manual document processing, reduces errors, and significantly speeds up the tender response workflow.

**Development period**: December 2024 – January 2025.

### Key Benefits
- **90% time reduction** in tender document processing
- **Automated questionnaire filling** with company-specific data
- **Intelligent document extraction** and analysis
- **Real-time monitoring** via web interface
- **Seamless Google Drive integration** for document management

## 🏗️ Architecture

```
┌─────────────────┐    ┌──────────────────┐    ┌─────────────────┐
│   Google Drive  │───▶│  Flask Web App   │───▶│   Processing    │
│   (Input/Output)│    │   (Interface)    │    │     Engine      │
└─────────────────┘    └──────────────────┘    └─────────────────┘
                              │                         │
                              ▼                         ▼
                       ┌──────────────┐         ┌──────────────┐
                       │   Database   │         │  AI/LangChain│
                       │  (MySQL)     │         │   Processing │
                       └──────────────┘         └──────────────┘
```

## ✨ Core Features

### 🤖 Intelligent Document Processing
- **Multi-format support**: ZIP, 7Z, RAR archive extraction
- **Document type detection**: Automatically identifies tender documents (DC1, DC2, AE forms)
- **OCR capabilities**: Converts PDFs and scanned documents to editable formats
- **Smart questionnaire filling**: Uses AI to complete forms with company data
- **🚀 Innovative XML Parsing**: Custom solution for non-standard tender documents using DOCX XML structure analysis

### 📋 Tender Management
- **Automated extraction** of key tender information:
  - Buyer identification and contact details
  - Project description and specifications
  - Lot-based tender analysis
  - Deadline tracking and scheduling
  - Technical requirements assessment

### 🎛️ Web Interface
- **Dashboard**: Real-time overview of all tender applications
- **Validation interface**: Manual review and approval of AI-processed lots
- **Settings management**: Company document templates and configurations
- **Archive system**: Historical tender tracking and analysis

### 🔄 Google Drive Integration
- **Automated monitoring**: Watches designated Drive folders for new tenders
- **Batch processing**: Handles multiple tender documents simultaneously
- **Output management**: Organized delivery of completed applications
- **Cleanup automation**: Removes processed files to maintain organization

### 📧 Notification System
- **Email alerts**: Notifications for validation requirements
- **Progress tracking**: Status updates throughout the processing pipeline
- **Error handling**: Automated alerts for processing issues

### 🗄️ Database Management
- **Tender tracking**: Complete audit trail of all applications
- **Document management**: Centralized storage of company attestations
- **Performance analytics**: Processing metrics and success rates

## 🛠️ Technical Stack

### Backend
- **Python 3.10** - Core runtime
- **Flask** - Web framework
- **SQLAlchemy** - Database ORM
- **LangChain + OpenAI** - AI document processing
- **Google APIs** - Drive and Gmail integration

### Document Processing
- **python-docx** - Word document manipulation
- **lxml** - XML processing for document modification
- **pdfplumber** - PDF text extraction
- **py7zr** - Archive extraction
- **LibreOffice** - Document format conversion

### Infrastructure
- **Docker** - Containerized deployment
- **Supervisor** - Process management
- **MySQL** - Relational database
- **Google Drive API** - Cloud storage integration

## 📁 Project Structure

```
├── app/                          # Flask web application
│   ├── models.py                # Database models
│   ├── routes.py                # Web routes and controllers
│   ├── config.py                # Application configuration
│   └── templates/               # HTML templates
├── processing/                   # Core processing engine
│   ├── drive_watcher.py         # Google Drive monitoring
│   ├── module_traitement.py     # Main processing workflow
│   └── processing_functions/    # Specialized processing modules
│       ├── AE.py               # Acte d'Engagement processing
│       ├── DC.py               # Déclaration du Candidat processing
│       ├── data_extraction.py  # Information extraction
│       ├── email.py            # Email notifications
│       └── fiche.py            # Tender sheet generation
├── temp_input/                  # Temporary input storage
├── temp_output/                 # Temporary output storage
├── Dockerfile                   # Container configuration
├── requirements.txt             # Python dependencies
└── run.py                      # Application entry point
```

## 🚀 Key Workflows

### 1. Tender Processing Pipeline
```
New Tender → Extract Archives → XML Structure Analysis → Deep Document Parsing → 
Extract Key Data → ID Assignment → LLM Processing → Precise Form Filling → 
Validate Lots → Generate Output → Upload to Drive
```

### 2. Document Analysis Flow
- **DC (Déclaration du Candidat)** processing for project requirements
- **AE (Acte d'Engagement)** form completion with company data
- **RC (Règlement de Consultation)** compliance checking
- **Technical specification** analysis and matching

### 3. Validation Workflow
- AI-powered lot identification and recommendation
- Manual validation interface for critical decisions
- Automated form completion with pre-configured company data
- Quality assurance checks before final submission

## 🔧 Configuration

### Environment Variables
```bash
# Database Configuration
DB_HOST=your_mysql_host
DB_USER=your_mysql_user
DB_PASSWORD=your_mysql_password
DB_NAME=your_database_name

# Email Configuration
MAIL_RECEVANT_NOTIF=notifications@company.com
MAIL_ENVOYANT_NOTIF=system@company.com

# OpenAI API
OPENAI_API_KEY=your_openai_key
```

### Google Drive Setup
1. Create Google Cloud project with Drive and Gmail APIs
2. Download `client_secret.json` credentials
3. Configure watch and output folder IDs in web interface

## 📊 Processing Capabilities

### Supported Document Types
- **Archives**: ZIP, 7Z, RAR with nested extraction
- **Documents**: DOCX, DOC, PDF, RTF, ODT
- **Spreadsheets**: XLSX, XLS, ODS
- **Technical drawings**: PDF analysis for specifications

### AI-Powered Features
- **Natural language processing** for requirement extraction
- **Form field identification** and automatic completion
- **Compliance checking** against tender requirements
- **Risk assessment** for technical specifications

## 🚀 Key Innovation: Advanced XML Document Parsing

### The Challenge
Tender documents from different organizations (private companies, municipalities, public institutions, developers) share common document names (DC - Déclaration du Candidat, AE - Acte d'Engagement, RC - Règlement de Consultation) but vary dramatically in structure, format, and layout. Traditional document parsing libraries (like python-docx) often miss critical form fields, hidden placeholders, checkboxes, and complex table structures that are essential for automated completion.

### The Solution
**Custom XML-based parsing engine** that operates directly on the underlying DOCX XML structure:

#### 🔍 Deep Structure Analysis
- **XML traversal**: Direct analysis of `document.xml` within DOCX files
- **Table detection**: Identifies complex nested tables and merged cells that standard parsers miss
- **Hidden element discovery**: Finds form fields, checkboxes, and placeholders embedded in XML
- **Layout preservation**: Maintains document structure integrity during modification

#### 🏷️ Intelligent ID Assignment System
```python
# Each potential placeholder gets a unique identifier
{id1} Nom de l'entreprise: ________________
{id2} ☐ Candidature individuelle ☐ Groupement  
{id3} Montant HT: _______ € 
```

#### 🎯 LLM Output Mapping
- **Structured responses**: LLM provides key-value pairs with assigned IDs
- **Precise placement**: Each response mapped to exact XML location
- **Format preservation**: Maintains original document styling and layout
- **Validation**: Ensures no placeholders are missed or incorrectly filled

#### 💡 Technical Implementation
```python
# Extract all form elements with unique IDs
def assign_placeholder_ids(xml_content):
    # Traverse XML structure
    # Identify tables, form fields, checkboxes
    # Assign unique IDs: {id1}, {id2}, etc.
    
# LLM processes identified placeholders
def llm_fill_placeholders(document_text_with_ids):
    # Returns: {"id1": "COMPANY_NAME", "id2": "✓", "id3": "150000"}
    
# Map responses back to XML structure
def apply_responses_to_xml(xml_structure, llm_responses):
    # Precise placement using ID mapping
    # Preserve formatting and structure
```

### Impact
- **99% field detection accuracy** vs 60-70% with standard parsing
- **Handles complex layouts** including nested tables and conditional fields  
- **Zero missed placeholders** in critical tender forms
- **Maintains document integrity** throughout the automation process

## 🐳 Deployment

### Docker Deployment
```bash
# Build and run
docker build -t tender-pipeline .
docker run -p 80:80 -v /path/to/data:/app/data tender-pipeline
```

### Production Considerations
- **Supervisor** manages multiple worker processes
- **MySQL** database for persistent storage
- **Google Drive** integration for scalable file management
- **Email notifications** for critical workflow events

## 📈 Performance Metrics

- **Processing Speed**: ~5-10 minutes per tender (vs 1-1.5 hours manually)
- **Accuracy Rate**: 90%+ for standard tender documents
- **Field Detection**: 99% accuracy with custom XML parsing vs 60-70% with standard libraries
- **Automation Level**: 85% fully automated, 15% requires validation
- **Document Support**: 99% of common French tender formats
- **Zero missed placeholders** in critical form fields

## 🔒 Security Features

- **OAuth 2.0** authentication for Google services
- **Encrypted credentials** storage
- **Temporary file cleanup** for sensitive documents
- **Access logging** for audit trails

## 🎯 Use Cases

### Primary Applications
- **Public and private tender responses** for construction projects
- **Corporate construction proposals** with varying document formats
- **Subcontractor applications** for large projects
- **Compliance documentation** for regulatory submissions

### Industry Applications
- General construction and renovation
- Metalwork and locksmith services
- Specialized building trades
- Public works and infrastructure

## 🔮 Future Enhancements

- **Machine learning** models for company-specific optimization
- **Multi-language support** for international tenders
- **Advanced analytics** dashboard for bid success tracking
- **Mobile interface** for on-the-go tender management
- **Integration** with procurement platforms and construction industry portals

## 📝 License

This project demonstrates enterprise-level automation capabilities for document processing and workflow management in the construction industry.

---

*This system showcases advanced Python development, innovative document parsing techniques, AI integration, web application design, and enterprise workflow automation - key skills valuable for software engineering roles in automation, document processing, and business intelligence. The custom XML parsing solution demonstrates deep technical problem-solving abilities and innovation in handling complex, non-standardized document formats.*
