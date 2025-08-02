# 🫁 Radiology Report Analyzer

A comprehensive Streamlit web application for analyzing and comparing chest X-ray radiology reports. This tool enables medical professionals and researchers to systematically annotate, compare, and track findings across current and prior radiology reports.

## 📋 Table of Contents

- [Features](#-features)
- [Requirements](#-requirements)
- [Installation](#-installation)
- [Data Requirements](#-data-requirements)
- [Usage](#-usage)
- [Application Features](#-application-features)
- [File Structure](#-file-structure)
- [Troubleshooting](#-troubleshooting)
- [Contributing](#-contributing)
- [License](#-license)

## ✨ Features

### Core Functionality
- **📊 Report Pair Analysis** - Compare current and prior radiology reports side-by-side
- **🔄 Cumulative Analysis** - Track progression of findings between report pairs
- **📝 Dynamic Forms** - Clinical criteria-driven data entry with validation
- **💾 Persistent Data** - Automatic saving and loading of analysis results
- **🔍 Interactive Navigation** - Easy browsing through multiple report pairs

### User Interface
- **🎨 Ultra-Compact Design** - Maximized screen real estate for data viewing
- **📱 Responsive Layout** - Three-column layout optimizing workflow
- **🚀 Fast Navigation** - Keyboard shortcuts and dropdown navigation
- **📋 Collapsible Metadata** - Organized patient and technical information

### Data Management
- **📂 CSV Import/Export** - Standard CSV format for data interchange
- **🔧 Configurable Criteria** - Customizable clinical assessment criteria
- **📈 Progress Tracking** - Individual and cumulative finding analysis
- **💽 Session Persistence** - Maintains state across navigation

## 🔧 Requirements

### System Requirements
- **Python 3.8+**
- **Web browser** (Chrome, Firefox, Safari, Edge)
- **4GB RAM minimum** (8GB recommended for large datasets)

### Python Dependencies
See `requirements.txt` for complete list:
```
streamlit>=1.28.0
pandas>=2.0.0
numpy>=1.24.0
```

## 🚀 Installation

### 1. Clone the Repository
```bash
git clone https://github.com/krishna-prabu-kgpian/chest-xray-report-viewer.git
cd chest-xray-report-viewer
```

### 2. Create Virtual Environment (Recommended)
```bash
# Create virtual environment
python -m venv venv

# Activate virtual environment
# Windows:
venv\Scripts\activate
# macOS/Linux:
source venv/bin/activate
```

### 3. Install Dependencies
```bash
pip install -r requirements.txt
```

### 4. Prepare Data Files
Ensure you have the required data files in the application directory:
- **Report data CSV** (e.g., `selected_with_priors.csv`) - *You need to provide this*
- **Clinical criteria CSV** (e.g., `copy_of_clinical_criteria.csv`) - *You need to provide this*

## 📁 Data Requirements

### Input Data Format

#### 1. Report Pairs CSV
Your main data file should contain radiology report pairs with the following columns:

**Required Columns:**
- `AccessionNumber` - Unique identifier for current report
- `cxr_prior` - Accession number of corresponding prior report
- `Notes` - Full text of the radiology report

**Optional Columns:**
- `patid` - Patient identifier
- `indication` - Study indication
- `current_date` - Date of current study
- `comparison` - Comparison study information
- `comparison_date` - Date of comparison study
- `comparison_modality` - Modality of comparison study

#### 2. Clinical Criteria CSV (`copy_of_clinical_criteria.csv`)
Define assessment criteria with these columns:
- `Finding` - Name of the radiological finding
- `Radiological_Descriptors` - Available descriptors (pipe-separated)
- `Laterality` - Laterality options (pipe-separated)
- `Anatomic_Site` - Anatomical locations (pipe-separated)
- `Size_Quantification` - Size measurement options (pipe-separated)
- `Stability` - Stability assessment options (pipe-separated)
- `Distribution` - Distribution pattern options (pipe-separated)

**Example clinical criteria format:**
```csv
Finding,Radiological_Descriptors,Laterality,Anatomic_Site,Size_Quantification,Stability,Distribution
Pneumonia,Consolidation|Ground-glass|Interstitial,Left|Right|Bilateral,Upper lobe|Lower lobe|Middle lobe,Small|Moderate|Large,Stable|Improved|Worsened,Focal|Diffuse|Multifocal
Pleural Effusion,Small|Moderate|Large,Left|Right|Bilateral,Costophrenic angle|Lateral|Posterior,Trace|Small|Moderate|Large,Stable|Increased|Decreased,Unilateral|Bilateral
```

## 🎯 Usage

### 1. Start the Application
```bash
streamlit run app_new.py
```

### 2. Initial Configuration
When you first open the application:

1. **Select Input File** - Choose your CSV file containing report pairs
2. **Configure Output File** - Specify filename for analysis results
3. **Start Analysis** - Click "🚀 Start Analysis" to begin

### 3. Navigation
- **Navigation Buttons** - Use First/Previous/Next/Last buttons
- **Jump to Pair** - Use dropdown to jump to specific report pairs
- **View Toggle** - Switch between Current Report and Prior Report views

### 4. Analysis Workflow

#### Individual Report Analysis
1. **Select Finding** - Choose from clinical criteria dropdown
2. **Fill Assessment Details** - Complete radiological descriptors, laterality, etc.
3. **Add Clinical Notes** - Enter observations and findings
4. **Save Finding** - Click "➕ Add [Current/Prior] Finding"

#### Cumulative Analysis
1. **Select Finding** - Choose finding for comparison analysis
2. **Set Progression** - Indicate overall progression (Worsening/Same/Improving)
3. **Complete Assessment** - Fill in comparative details
4. **Add Comparative Notes** - Document progression observations
5. **Save Analysis** - Click "➕ Add Cumulative Finding"

### 5. Data Export
Analysis results are automatically saved to CSV files:
- `[output_name]_individual.csv` - Individual report findings
- `[output_name]_cumulative.csv` - Cumulative progression analysis

## 🎨 Application Features

### Three-Column Layout
- **Left Column (Report Display)** - Full radiology report text with metadata
- **Middle Column (Individual Analysis)** - Current or prior report analysis forms  
- **Right Column (Cumulative Analysis)** - Comparative progression analysis

### Dynamic Forms
- **Criteria-Driven** - Forms adapt based on selected findings
- **Smart Validation** - Ensures data consistency and completeness
- **Auto-Save** - Preserves work automatically during navigation

### Session Management
- **Persistent State** - Maintains form data when switching between reports
- **Progress Tracking** - Shows existing findings and analysis status
- **Resume Capability** - Continue work from previous sessions

## 📂 File Structure

```
chest-xray-report-viewer/
├── app_new.py                          # Main application file
├── requirements.txt                    # Python dependencies
└── README.md                          # This file
```

**Note:** You'll need to provide your own data files:
- Clinical criteria CSV file (e.g., `copy_of_clinical_criteria.csv`)
- Report pairs data CSV file (e.g., `selected_with_priors.csv`)

Output files will be generated automatically:
- `[output_name]_individual.csv` - Individual findings output
- `[output_name]_cumulative.csv` - Cumulative analysis output

## 🛠 Troubleshooting

### Common Issues

#### "No CSV files found in current directory!"
**Solution:** Ensure your data CSV files are in the same directory as `app_new.py`

#### "Clinical criteria file not found!"
**Solution:** Create or place your clinical criteria CSV file (e.g., `copy_of_clinical_criteria.csv`) in the application directory

#### Application won't start
**Solutions:**
1. Check Python version: `python --version` (requires 3.8+)
2. Verify dependencies: `pip install -r requirements.txt`
3. Check file permissions in the directory

#### Slow performance with large datasets
**Solutions:**
1. Increase system RAM if possible
2. Process data in smaller batches
3. Close other applications to free memory

#### Data not saving
**Solutions:**
1. Check write permissions in the application directory
2. Ensure sufficient disk space
3. Verify CSV file format compliance

### Getting Help

1. **Check the Console** - Look for error messages in the terminal
2. **Verify Data Format** - Ensure CSV files match required format
3. **Restart Application** - Close and restart if experiencing issues
4. **Clear Browser Cache** - Refresh browser and clear cache if UI issues occur

## 🤝 Contributing

We welcome contributions to improve this radiology analysis tool:

1. **Fork the repository**
2. **Create feature branch** (`git checkout -b feature/improvement`)
3. **Commit changes** (`git commit -am 'Add new feature'`)
4. **Push to branch** (`git push origin feature/improvement`)
5. **Open Pull Request**

### Development Guidelines
- Follow PEP 8 style guidelines
- Add comments for complex logic
- Test with sample data before submitting
- Update documentation for new features

## 📄 License

This project is designed for educational and research purposes in medical imaging analysis. Please ensure compliance with relevant data privacy and medical research regulations in your jurisdiction.

## 🔗 Support

For questions, issues, or suggestions:
- **Open an Issue** - Use GitHub issues for bug reports
- **Feature Requests** - Suggest improvements via GitHub issues
- **Documentation** - Refer to code comments for implementation details

---

**Note:** This application is intended for research and educational purposes. Ensure proper data anonymization and compliance with healthcare data regulations (HIPAA, GDPR, etc.) when working with patient data.
