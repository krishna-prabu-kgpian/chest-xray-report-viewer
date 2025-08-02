import streamlit as st
import pandas as pd
import numpy as np
import os
import re
import html
from datetime import datetime

def load_clinical_criteria():
    """Load and parse the clinical criteria CSV file"""
    try:
        # Check if file exists first
        if not os.path.exists('copy_of_clinical_criteria.csv'):
            st.error("Clinical criteria file 'copy_of_clinical_criteria.csv' not found!")
            return {}
            
        df = pd.read_csv('copy_of_clinical_criteria.csv', skiprows=2)  # Skip header rows
        
        # Validate minimum required columns
        if df.empty:
            st.error("Clinical criteria file is empty!")
            return {}
        
        # Clean column names
        df.columns = ['Finding', 'Radiological_Descriptors', 'Laterality', 'Anatomic_Site', 
                     'Size_Quantification', 'Stability', 'Distribution', 'Extra1', 'Extra2', 'Notes']
        
        # Validate required columns exist
        if 'Finding' not in df.columns:
            st.error("Clinical criteria file missing 'Finding' column!")
            return {}
        
        # Remove rows with empty findings
        df = df[df['Finding'].notna() & (df['Finding'].astype(str).str.strip() != '')]
        
        if df.empty:
            st.warning("No valid findings found in clinical criteria file!")
            return {}
        
        # Create a dictionary for easy lookup
        criteria_dict = {}
        for _, row in df.iterrows():
            try:
                finding = str(row['Finding']).strip()
                if not finding:  # Skip empty findings
                    continue
                    
                criteria_dict[finding] = {}
                
                # Parse each field and split by comma
                for field in ['Radiological_Descriptors', 'Laterality', 'Anatomic_Site', 
                             'Size_Quantification', 'Stability', 'Distribution']:
                    value = row.get(field, '')
                    if pd.notna(value) and str(value).strip() not in ['', 'N/A', 'nan']:
                        # Split by comma and clean up
                        options = [opt.strip() for opt in str(value).split(',') if opt.strip()]
                        
                        # Special processing for Size_Quantification to remove (cm) suffix
                        if field == 'Size_Quantification':
                            options = [opt.replace(' (cm)', '').replace('(cm)', '') for opt in options]
                        
                        criteria_dict[finding][field] = options
                    else:
                        criteria_dict[finding][field] = []
            except Exception as row_error:
                st.warning(f"Error processing row for finding '{finding}': {row_error}")
                continue
        
        if not criteria_dict:
            st.warning("No valid criteria found in clinical criteria file!")
            
        return criteria_dict
    except Exception as e:
        st.error(f"Error loading clinical criteria: {e}")
        return {}

def load_and_process_data(selected_file=None):
    """Load CSV and create report pairs"""
    try:
        # Use selected file or default
        filename = selected_file if selected_file else 'selected_with_priors.csv'
        
        # Check if file exists
        if not os.path.exists(filename):
            st.error(f"Data file '{filename}' not found!")
            return []
            
        df = pd.read_csv(filename)
        
        # Validate the dataframe
        if df.empty:
            st.error(f"Data file '{filename}' is empty!")
            return []
        
        # Check for required columns
        required_columns = ['AccessionNumber', 'cxr_prior']
        missing_columns = [col for col in required_columns if col not in df.columns]
        if missing_columns:
            st.error(f"Data file missing required columns: {missing_columns}")
            return []
        
        # Filter records that have prior reports (not NaN)
        df_with_priors = df[df['cxr_prior'].notna()]
        
        if df_with_priors.empty:
            st.warning("No records with prior reports found!")
            return []
        
        # Create pairs by merging current reports with their priors
        pairs = []
        for _, current_row in df_with_priors.iterrows():
            try:
                prior_accession = current_row['cxr_prior']
                
                # Validate prior accession exists
                if pd.isna(prior_accession):
                    continue
                    
                prior_row = df[df['AccessionNumber'] == prior_accession]
                
                if not prior_row.empty:
                    # Ensure we have valid data for both current and prior
                    current_dict = current_row.to_dict()
                    prior_dict = prior_row.iloc[0].to_dict()
                    
                    # Basic validation - ensure essential fields exist
                    if 'AccessionNumber' in current_dict and 'AccessionNumber' in prior_dict:
                        pairs.append({
                            'current': current_dict,
                            'prior': prior_dict
                        })
                # Removed warning message for missing prior reports to reduce clutter
            except Exception as pair_error:
                # Silently skip problematic pairs to avoid excessive warnings
                continue
        
        if not pairs:
            st.info("No valid report pairs could be created from the current dataset.")
        
        return pairs
    except FileNotFoundError:
        st.error(f"CSV file '{filename}' not found!")
        return []
    except Exception as e:
        st.error(f"Error loading file '{filename}': {e}")
        return []

def get_all_findings():
    """Get all possible findings from clinical criteria"""
    return [
        'Pneumonia', 'Cardiomegaly', 'Atelectasis', 'Consolidation', 
        'Edema', 'Widened mediastinum', 'Lesion', 'Opacity', 
        'Pleural effusion', 'Pneumothorax'
    ]

def initialize_csv_files(save_path_prefix=None):
    """Initialize both individual and cumulative analysis CSV files with headers if they don't exist"""
    prefix = save_path_prefix if save_path_prefix else 'analysis_results'
    all_findings = get_all_findings()
    
    # Individual analysis CSV (indexed by accession number) 
    individual_csv = f"{prefix}_individual.csv"
    if not os.path.exists(individual_csv):
        individual_headers = [
            'timestamp',
            'accession_number',
            'analysis_type',  # 'current' or 'prior'
        ]
        
        # Add boolean columns for each finding
        for finding in all_findings:
            safe_finding = finding.lower().replace(' ', '_').replace('/', '_')
            individual_headers.append(f'is_{safe_finding}')
        
        # Add detail columns for each finding
        for finding in all_findings:
            safe_finding = finding.lower().replace(' ', '_').replace('/', '_')
            individual_headers.extend([
                f'{safe_finding}_descriptors',
                f'{safe_finding}_laterality', 
                f'{safe_finding}_anatomic_site',
                f'{safe_finding}_size_quantification',
                f'{safe_finding}_stability',
                f'{safe_finding}_distribution',
                f'{safe_finding}_notes'
            ])
        
        df_individual = pd.DataFrame(columns=individual_headers)
        df_individual.to_csv(individual_csv, index=False)
    
    # Cumulative analysis CSV (indexed by pair)
    cumulative_csv = f"{prefix}_cumulative.csv"
    if not os.path.exists(cumulative_csv):
        cumulative_headers = [
            'timestamp',
            'current_accession_number',
            'prior_accession_number',
            'pair_id',
        ]
        
        # Add boolean columns for each finding
        for finding in all_findings:
            safe_finding = finding.lower().replace(' ', '_').replace('/', '_')
            cumulative_headers.append(f'is_{safe_finding}')
        
        # Add detail columns for each finding including progression
        for finding in all_findings:
            safe_finding = finding.lower().replace(' ', '_').replace('/', '_')
            cumulative_headers.extend([
                f'{safe_finding}_progression',
                f'{safe_finding}_descriptors',
                f'{safe_finding}_laterality',
                f'{safe_finding}_anatomic_site', 
                f'{safe_finding}_size_quantification',
                f'{safe_finding}_stability',
                f'{safe_finding}_distribution',
                f'{safe_finding}_notes'
            ])
        
        df_cumulative = pd.DataFrame(columns=cumulative_headers)
        df_cumulative.to_csv(cumulative_csv, index=False)
    
    return individual_csv, cumulative_csv

def save_individual_analysis(accession_number, analysis_type, findings_data, save_path_prefix=None):
    """Save individual analysis data to CSV file with boolean structure"""
    prefix = save_path_prefix if save_path_prefix else 'analysis_results'
    individual_csv = f"{prefix}_individual.csv"
    all_findings = get_all_findings()
    
    try:
        # Validate input parameters
        if not accession_number or not analysis_type or not isinstance(findings_data, dict):
            st.error("Invalid parameters for saving individual analysis")
            return False
        
        # Load existing data
        if os.path.exists(individual_csv):
            try:
                df = pd.read_csv(individual_csv, keep_default_na=False)
            except Exception as read_error:
                st.error(f"Error reading existing CSV file: {read_error}")
                # Try to initialize fresh file
                initialize_csv_files(save_path_prefix)
                df = pd.read_csv(individual_csv, keep_default_na=False)
        else:
            # Initialize with new structure if file doesn't exist
            initialize_csv_files(save_path_prefix)
            df = pd.read_csv(individual_csv, keep_default_na=False)
        
        # Remove existing entry for this accession_number and analysis_type if it exists
        df = df[~((df['accession_number'] == str(accession_number)) & 
                  (df['analysis_type'] == analysis_type))]
        
        # Prepare the data row with boolean structure
        row_data = {
            'timestamp': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
            'accession_number': str(accession_number),
            'analysis_type': analysis_type,
        }
        
        # Initialize all finding flags to False and details to empty
        for finding in all_findings:
            safe_finding = finding.lower().replace(' ', '_').replace('/', '_')
            row_data[f'is_{safe_finding}'] = False
            row_data[f'{safe_finding}_descriptors'] = ''
            row_data[f'{safe_finding}_laterality'] = ''
            row_data[f'{safe_finding}_anatomic_site'] = ''
            row_data[f'{safe_finding}_size_quantification'] = ''
            row_data[f'{safe_finding}_stability'] = ''
            row_data[f'{safe_finding}_distribution'] = ''
            row_data[f'{safe_finding}_notes'] = ''
        
        # Set data for findings that were actually selected
        for finding_name, finding_details in findings_data.items():
            if finding_name in all_findings and isinstance(finding_details, dict):
                safe_finding = finding_name.lower().replace(' ', '_').replace('/', '_')
                row_data[f'is_{safe_finding}'] = True
                row_data[f'{safe_finding}_descriptors'] = str(finding_details.get('descriptors', ''))
                row_data[f'{safe_finding}_laterality'] = str(finding_details.get('laterality', ''))
                row_data[f'{safe_finding}_anatomic_site'] = str(finding_details.get('anatomic_site', ''))
                row_data[f'{safe_finding}_size_quantification'] = str(finding_details.get('size_quantification', ''))
                row_data[f'{safe_finding}_stability'] = str(finding_details.get('stability', ''))
                row_data[f'{safe_finding}_distribution'] = str(finding_details.get('distribution', ''))
                row_data[f'{safe_finding}_notes'] = str(finding_details.get('notes', ''))
        
        # Add the row to dataframe
        df = pd.concat([df, pd.DataFrame([row_data])], ignore_index=True)
        
        # Save to CSV with error handling
        try:
            df.to_csv(individual_csv, index=False)
        except Exception as save_error:
            st.error(f"Error saving to CSV file: {save_error}")
            return False
            
        return True
        
    except Exception as e:
        st.error(f"Error saving individual analysis: {e}")
        return False

def save_cumulative_analysis(current_accession, prior_accession, findings_data, save_path_prefix=None):
    """Save cumulative analysis data to CSV file with boolean structure"""
    prefix = save_path_prefix if save_path_prefix else 'analysis_results'
    cumulative_csv = f"{prefix}_cumulative.csv"
    all_findings = get_all_findings()
    
    try:
        # Validate input parameters
        if not current_accession or not prior_accession or not isinstance(findings_data, dict):
            st.error("Invalid parameters for saving cumulative analysis")
            return False
        
        # Load existing data
        if os.path.exists(cumulative_csv):
            try:
                df = pd.read_csv(cumulative_csv, keep_default_na=False)
            except Exception as read_error:
                st.error(f"Error reading existing cumulative CSV file: {read_error}")
                # Try to initialize fresh file
                initialize_csv_files(save_path_prefix)
                df = pd.read_csv(cumulative_csv, keep_default_na=False)
        else:
            # Initialize with new structure if file doesn't exist
            initialize_csv_files(save_path_prefix)
            df = pd.read_csv(cumulative_csv, keep_default_na=False)
        
        # Remove existing entry for this pair if it exists
        pair_id = f"{current_accession}_{prior_accession}"
        df = df[df['pair_id'] != pair_id]
        
        # Prepare the data row with boolean structure
        row_data = {
            'timestamp': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
            'current_accession_number': str(current_accession),
            'prior_accession_number': str(prior_accession),
            'pair_id': pair_id,
        }
        
        # Initialize all finding flags to False and details to empty
        for finding in all_findings:
            safe_finding = finding.lower().replace(' ', '_').replace('/', '_')
            row_data[f'is_{safe_finding}'] = False
            row_data[f'{safe_finding}_progression'] = ''
            row_data[f'{safe_finding}_descriptors'] = ''
            row_data[f'{safe_finding}_laterality'] = ''
            row_data[f'{safe_finding}_anatomic_site'] = ''
            row_data[f'{safe_finding}_size_quantification'] = ''
            row_data[f'{safe_finding}_stability'] = ''
            row_data[f'{safe_finding}_distribution'] = ''
            row_data[f'{safe_finding}_notes'] = ''
        
        # Set data for findings that were actually selected
        for finding_name, finding_details in findings_data.items():
            if finding_name in all_findings and isinstance(finding_details, dict):
                safe_finding = finding_name.lower().replace(' ', '_').replace('/', '_')
                row_data[f'is_{safe_finding}'] = True
                row_data[f'{safe_finding}_progression'] = str(finding_details.get('progression', ''))
                row_data[f'{safe_finding}_descriptors'] = str(finding_details.get('descriptors', ''))
                row_data[f'{safe_finding}_laterality'] = str(finding_details.get('laterality', ''))
                row_data[f'{safe_finding}_anatomic_site'] = str(finding_details.get('anatomic_site', ''))
                row_data[f'{safe_finding}_size_quantification'] = str(finding_details.get('size_quantification', ''))
                row_data[f'{safe_finding}_stability'] = str(finding_details.get('stability', ''))
                row_data[f'{safe_finding}_distribution'] = str(finding_details.get('distribution', ''))
                row_data[f'{safe_finding}_notes'] = str(finding_details.get('notes', ''))
        
        # Add the row to dataframe  
        df = pd.concat([df, pd.DataFrame([row_data])], ignore_index=True)
        
        # Save to CSV with error handling
        try:
            df.to_csv(cumulative_csv, index=False)
        except Exception as save_error:
            st.error(f"Error saving to cumulative CSV file: {save_error}")
            return False
            
        return True
        
    except Exception as e:
        st.error(f"Error saving cumulative analysis: {e}")
        return False

def get_existing_findings(accession_number, analysis_type, save_path_prefix=None):
    """Get existing findings for a specific accession number and analysis type"""
    prefix = save_path_prefix if save_path_prefix else 'analysis_results'
    individual_csv = f"{prefix}_individual.csv"
    all_findings = get_all_findings()
    
    try:
        # Validate input parameters
        if not accession_number or not analysis_type:
            return {}
        
        if os.path.exists(individual_csv):
            try:
                df = pd.read_csv(individual_csv, keep_default_na=False)
            except Exception as read_error:
                st.warning(f"Error reading existing findings: {read_error}")
                return {}
            
            # Filter for this accession number and analysis type
            filtered_df = df[(df['accession_number'] == str(accession_number)) & 
                           (df['analysis_type'] == analysis_type)]
            
            if not filtered_df.empty:
                # Convert boolean structure back to findings format
                findings = {}
                row = filtered_df.iloc[0]  # Get the first (and should be only) row
                
                for finding in all_findings:
                    safe_finding = finding.lower().replace(' ', '_').replace('/', '_')
                    if row.get(f'is_{safe_finding}', False):
                        findings[finding] = {
                            'descriptors': row.get(f'{safe_finding}_descriptors', ''),
                            'laterality': row.get(f'{safe_finding}_laterality', ''), 
                            'anatomic_site': row.get(f'{safe_finding}_anatomic_site', ''),
                            'size_quantification': row.get(f'{safe_finding}_size_quantification', ''),
                            'stability': row.get(f'{safe_finding}_stability', ''),
                            'distribution': row.get(f'{safe_finding}_distribution', ''),
                            'notes': row.get(f'{safe_finding}_notes', ''),
                            'timestamp': row.get('timestamp', '')
                        }
                
                return findings
        return {}
    except Exception as e:
        st.warning(f"Error reading existing findings: {e}")
        return {}

def get_existing_cumulative_findings(current_accession, prior_accession, save_path_prefix=None):
    """Get existing cumulative findings for a specific pair"""
    prefix = save_path_prefix if save_path_prefix else 'analysis_results'
    cumulative_csv = f"{prefix}_cumulative.csv"
    all_findings = get_all_findings()
    
    try:
        # Validate input parameters
        if not current_accession or not prior_accession:
            return {}
        
        if os.path.exists(cumulative_csv):
            try:
                df = pd.read_csv(cumulative_csv, keep_default_na=False)
            except Exception as read_error:
                st.warning(f"Error reading existing cumulative findings: {read_error}")
                return {}
            
            # Filter for this pair
            pair_id = f"{current_accession}_{prior_accession}"
            filtered_df = df[df['pair_id'] == pair_id]
            
            if not filtered_df.empty:
                # Convert boolean structure back to findings format
                findings = {}
                row = filtered_df.iloc[0]  # Get the first (and should be only) row
                
                for finding in all_findings:
                    safe_finding = finding.lower().replace(' ', '_').replace('/', '_')
                    if row.get(f'is_{safe_finding}', False):
                        findings[finding] = {
                            'progression': row.get(f'{safe_finding}_progression', ''),
                            'descriptors': row.get(f'{safe_finding}_descriptors', ''),
                            'laterality': row.get(f'{safe_finding}_laterality', ''),
                            'anatomic_site': row.get(f'{safe_finding}_anatomic_site', ''),
                            'size_quantification': row.get(f'{safe_finding}_size_quantification', ''),
                            'stability': row.get(f'{safe_finding}_stability', ''),
                            'distribution': row.get(f'{safe_finding}_distribution', ''),
                            'notes': row.get(f'{safe_finding}_notes', ''),
                            'timestamp': row.get('timestamp', '')
                        }
                
                return findings
        return {}
    except Exception as e:
        st.warning(f"Error reading existing cumulative findings: {e}")
        return {}

def display_existing_findings(findings, title):
    """Display existing findings in a compact format"""
    if findings:
        st.markdown(f"#### 📋 {title} ({len(findings)} findings)")
        for finding_name, finding_data in findings.items():
            with st.expander(f"{finding_name} ({finding_data.get('timestamp', 'No timestamp')})"):
                col1, col2 = st.columns(2)
                with col1:
                    if finding_data.get('descriptors'):
                        st.write(f"**Descriptors:** {finding_data['descriptors']}")
                    if finding_data.get('laterality'):
                        st.write(f"**Laterality:** {finding_data['laterality']}")
                    if finding_data.get('anatomic_site'):
                        st.write(f"**Anatomic Site:** {finding_data['anatomic_site']}")
                with col2:
                    if finding_data.get('size_quantification'):
                        st.write(f"**Size:** {finding_data['size_quantification']}")
                    if finding_data.get('stability'):
                        st.write(f"**Stability:** {finding_data['stability']}")
                    if finding_data.get('distribution'):
                        st.write(f"**Distribution:** {finding_data['distribution']}")
                    if finding_data.get('progression'):  # For cumulative findings
                        st.write(f"**Progression:** {finding_data['progression']}")
                if finding_data.get('notes'):
                    st.write(f"**Notes:** {finding_data['notes']}")
        st.markdown("---")
    else:
        st.info(f"No existing {title.lower()} found")

def get_csv_files():
    """Get list of CSV files in current directory"""
    try:
        csv_files = [f for f in os.listdir('.') if f.endswith('.csv')]
        return sorted(csv_files)
    except Exception as e:
        st.error(f"Error reading directory: {e}")
        return []

def display_report(report_data, title):
    """Display a single report with all its details in a clean, organized manner"""
    # Header with accent color - ultra-compact
    st.markdown(f"### {title}")
    
    notes_value = str(report_data['Notes']) if pd.notna(report_data['Notes']) else "No notes available"
    
    # Clean and process the notes text for better display
    def clean_report_text(text):
        """Clean up radiology report text for better readability"""
        if text == "No notes available":
            return text
        
        # First normalize line endings (handle \r\n and \r)
        text = text.replace('\r\n', '\n').replace('\r', '\n')
        
        # Remove excessive consecutive newlines (more than 1)
        # This regex finds 2 or more consecutive newlines and replaces with single newline
        text = re.sub(r'\n{2,}', '\n', text)
        
        # Clean up excessive spaces within lines but preserve line structure
        lines = text.split('\n')
        cleaned_lines = []
        
        for line in lines:
            # Remove excessive spaces within each line
            cleaned_line = re.sub(r' {2,}', ' ', line.strip())
            cleaned_lines.append(cleaned_line)
        
        # Join back with single newlines
        cleaned_text = '\n'.join(cleaned_lines)
        
        # Remove any leading/trailing whitespace
        return cleaned_text.strip()
    
    # Process the notes
    notes_clean = clean_report_text(notes_value)
    
    # Clean the notes value and escape HTML characters
    notes_escaped = html.escape(notes_clean)
    
    # Display notes in an ultra-compact styled container
    st.markdown(f"""
    <div style="
        background-color: #1e1e1e; 
        border: 2px solid #4CAF50; 
        border-radius: 6px; 
        padding: 0.5rem; 
        margin: 0.2rem 0;
        box-shadow: 0 1px 2px rgba(0,0,0,0.3);
        font-family: 'Consolas', 'Monaco', monospace;
        font-size: 16px;
        line-height: 1.3;
        color: #ffffff;
        white-space: pre-wrap;
        word-wrap: break-word;
        overflow: visible;
    ">
    {notes_escaped}
    </div>
    """, unsafe_allow_html=True)
    
    # Collapsible sections for metadata - ultra-compact side by side
    exp_col1, exp_col2, exp_col3 = st.columns(3, gap="small")
    
    with exp_col1:
        with st.expander("📋 Patient & Study", expanded=False):
            patient_info = {
                'Patient ID': report_data.get('patid', 'N/A'),
                'Indication': report_data.get('indication', 'N/A'),
                'Current Date': report_data.get('current_date', 'N/A'),
                'Comparison': report_data.get('comparison', 'N/A'),
                'Comparison Date': report_data.get('comparison_date', 'N/A'),
                'Comparison Modality': report_data.get('comparison_modality', 'N/A')
            }
            
            for label, value in patient_info.items():
                if pd.notna(value) and value != 'N/A':
                    st.write(f"• **{label}:** {value}")
                else:
                    st.write(f"• **{label}:** *Not available*")
    
    # Prior Information Section (if applicable)
    with exp_col2:
        if 'cxr_prior' in report_data and pd.notna(report_data.get('cxr_prior')):
            with st.expander("🔗 Prior Study", expanded=False):
                st.write(f"• **Prior CXR:** `{report_data.get('cxr_prior', 'N/A')}`")
                st.write(f"• **Prior CXR Time Diff:** {report_data.get('prior_cxr_tdiff', 'N/A')}")
                st.write(f"• **Prior CXR Time Diff (hrs):** {report_data.get('prior_cxr_tdiff_hrs', 'N/A')}")
                st.write(f"• **Comparison Date Parsed:** {report_data.get('comparison_date_parsed', 'N/A')}")
        else:
            with st.expander("🔗 Prior Study", expanded=False):
                st.write("• **Prior Study:** *Not available*")
    
    # Technical Information Section (collapsible)
    with exp_col3:
        with st.expander("🔧 Technical Info", expanded=False):
            # Add Accession Number at the top of technical info
            st.markdown(f"**🔍 Accession Number:** `{report_data['AccessionNumber']}`")
            st.markdown("---")
            
            tech_info = {
                'Comparison Date Eval': report_data.get('comparison_date_eval', 'N/A'),
                'Comparison Modality CXR': report_data.get('comparison_modality_cxr', 'N/A'),
                'Comparison Modality Most Recent': report_data.get('comparison_modality_most_recent', 'N/A')
            }
            
            for label, value in tech_info.items():
                if pd.notna(value) and value != 'N/A':
                    st.write(f"• **{label}:** {value}")
                else:
                    st.write(f"• **{label}:** *Not available*")

def render_cumulative_form(form_key, title, criteria_dict, report_accession, pair_id, current_accession=None, prior_accession=None):
    """Render a synchronized cumulative analysis form"""
    st.markdown(f"### {title}")
    
    # Get existing cumulative findings but don't display yet
    save_path_prefix = st.session_state.get('output_file', 'analysis_results').replace('.csv', '')
    existing_findings = get_existing_cumulative_findings(current_accession, prior_accession, save_path_prefix)
    
    # Initialize session state for synchronized cumulative analysis
    # Use shared progression state across both current and prior forms
    if f'cumulative_finding_{pair_id}' not in st.session_state:
        st.session_state[f'cumulative_finding_{pair_id}'] = ""
    if f'shared_progression_{pair_id}' not in st.session_state:
        st.session_state[f'shared_progression_{pair_id}'] = ""
    if f'cumulative_descriptors_{pair_id}' not in st.session_state:
        st.session_state[f'cumulative_descriptors_{pair_id}'] = ""
    if f'cumulative_laterality_{pair_id}' not in st.session_state:
        st.session_state[f'cumulative_laterality_{pair_id}'] = ""
    if f'cumulative_anatomic_{pair_id}' not in st.session_state:
        st.session_state[f'cumulative_anatomic_{pair_id}'] = ""
    if f'cumulative_size_{pair_id}' not in st.session_state:
        st.session_state[f'cumulative_size_{pair_id}'] = ""
    if f'cumulative_stability_{pair_id}' not in st.session_state:
        st.session_state[f'cumulative_stability_{pair_id}'] = ""
    if f'cumulative_distribution_{pair_id}' not in st.session_state:
        st.session_state[f'cumulative_distribution_{pair_id}'] = ""
    if f'cumulative_notes_{pair_id}' not in st.session_state:
        st.session_state[f'cumulative_notes_{pair_id}'] = ""
    
    # Load existing cumulative findings into session state if they exist and session state is empty
    cumulative_persistence_key = f'cumulative_persistence_loaded_{pair_id}'
    if existing_findings and not st.session_state.get(cumulative_persistence_key, False):
        # If there are existing findings, populate session state with the most recent finding for editing
        if len(existing_findings) > 0:
            # Get the last added finding (could be any finding, user can select different ones)
            last_finding_name = list(existing_findings.keys())[-1]
            last_finding_data = existing_findings[last_finding_name]
            
            # Populate session state
            st.session_state[f'cumulative_finding_{pair_id}'] = last_finding_name
            st.session_state[f'shared_progression_{pair_id}'] = last_finding_data.get('progression', '')
            st.session_state[f'cumulative_descriptors_{pair_id}'] = last_finding_data.get('descriptors', '')
            st.session_state[f'cumulative_laterality_{pair_id}'] = last_finding_data.get('laterality', '')
            st.session_state[f'cumulative_anatomic_{pair_id}'] = last_finding_data.get('anatomic_site', '')
            st.session_state[f'cumulative_size_{pair_id}'] = last_finding_data.get('size_quantification', '')
            st.session_state[f'cumulative_stability_{pair_id}'] = last_finding_data.get('stability', '')
            st.session_state[f'cumulative_distribution_{pair_id}'] = last_finding_data.get('distribution', '')
            st.session_state[f'cumulative_notes_{pair_id}'] = last_finding_data.get('notes', '')
        
        # Mark that we've loaded the persistence for this pair
        st.session_state[cumulative_persistence_key] = True
    
    # Finding selection outside the form for dynamic updates
    findings = [""] + (list(criteria_dict.keys()) if criteria_dict else get_all_findings())
    
    # Callback function to update session state
    def update_finding():
        st.session_state[f'cumulative_finding_{pair_id}'] = st.session_state[f"finding_{form_key}"]
    
    selected_finding = st.selectbox(
        "Primary Finding:",
        findings,
        index=findings.index(st.session_state[f'cumulative_finding_{pair_id}']) if st.session_state[f'cumulative_finding_{pair_id}'] in findings else 0,
        key=f"finding_{form_key}",
        help="Select the primary finding/diagnosis",
        on_change=update_finding
    )
    
    # If a finding is selected, show dynamic form
    if selected_finding and selected_finding in (criteria_dict or {}):
        finding_criteria = criteria_dict[selected_finding]
        
        # Progression field outside form for immediate persistence
        progression_options = ["", "Worsening", "Remaining Same", "Improving"]
        
        def update_progression():
            st.session_state[f'shared_progression_{pair_id}'] = st.session_state[f"progression_{form_key}"]
        
        progression_selection = st.selectbox(
            "Overall Progression:",
            progression_options,
            index=progression_options.index(st.session_state[f'shared_progression_{pair_id}']) if st.session_state[f'shared_progression_{pair_id}'] in progression_options else 0,
            key=f"progression_{form_key}",
            help="Overall progression from prior to current (synchronized)",
            on_change=update_progression
        )
        
        st.markdown("**Clinical Assessment Details**")
        st.markdown("---")
        
        # Create columns for better layout
        col1, col2 = st.columns(2)
        
        with col1:
            # Radiological Descriptors
            if finding_criteria.get('Radiological_Descriptors'):
                descriptors_options = [""] + finding_criteria['Radiological_Descriptors']
                
                def update_descriptors():
                    st.session_state[f'cumulative_descriptors_{pair_id}'] = st.session_state[f"descriptors_{form_key}"]
                
                descriptors_selection = st.selectbox(
                    "Radiological Descriptors:",
                    descriptors_options,
                    index=descriptors_options.index(st.session_state[f'cumulative_descriptors_{pair_id}']) if st.session_state[f'cumulative_descriptors_{pair_id}'] in descriptors_options else 0,
                    key=f"descriptors_{form_key}",
                    help="Select the radiological descriptor",
                    on_change=update_descriptors
                )
            
            # Laterality
            if finding_criteria.get('Laterality'):
                laterality_options = [""] + finding_criteria['Laterality']
                
                def update_laterality():
                    st.session_state[f'cumulative_laterality_{pair_id}'] = st.session_state[f"laterality_{form_key}"]
                
                laterality_selection = st.selectbox(
                    "Laterality:",
                    laterality_options,
                    index=laterality_options.index(st.session_state[f'cumulative_laterality_{pair_id}']) if st.session_state[f'cumulative_laterality_{pair_id}'] in laterality_options else 0,
                    key=f"laterality_{form_key}",
                    help="Select the laterality",
                    on_change=update_laterality
                )
            
            # Anatomic Site
            if finding_criteria.get('Anatomic_Site'):
                anatomic_options = [""] + finding_criteria['Anatomic_Site']
                
                def update_anatomic():
                    st.session_state[f'cumulative_anatomic_{pair_id}'] = st.session_state[f"anatomic_{form_key}"]
                
                anatomic_selection = st.selectbox(
                    "Anatomic Site:",
                    anatomic_options,
                    index=anatomic_options.index(st.session_state[f'cumulative_anatomic_{pair_id}']) if st.session_state[f'cumulative_anatomic_{pair_id}'] in anatomic_options else 0,
                    key=f"anatomic_{form_key}",
                    help="Select the anatomic site",
                    on_change=update_anatomic
                )
        
        with col2:
            # Size/Quantification
            if finding_criteria.get('Size_Quantification'):
                size_options = [""] + finding_criteria['Size_Quantification']
                
                def update_size():
                    st.session_state[f'cumulative_size_{pair_id}'] = st.session_state[f"size_{form_key}"]
                
                size_selection = st.selectbox(
                    "Size/Quantification:",
                    size_options,
                    index=size_options.index(st.session_state[f'cumulative_size_{pair_id}']) if st.session_state[f'cumulative_size_{pair_id}'] in size_options else 0,
                    key=f"size_{form_key}",
                    help="Select the size or quantification",
                    on_change=update_size
                )
            
            # Stability
            if finding_criteria.get('Stability'):
                stability_options = [""] + finding_criteria['Stability']
                
                def update_stability():
                    st.session_state[f'cumulative_stability_{pair_id}'] = st.session_state[f"stability_{form_key}"]
                
                stability_selection = st.selectbox(
                    "Stability:",
                    stability_options,
                    index=stability_options.index(st.session_state[f'cumulative_stability_{pair_id}']) if st.session_state[f'cumulative_stability_{pair_id}'] in stability_options else 0,
                    key=f"stability_{form_key}",
                    help="Select the stability",
                    on_change=update_stability
                )
            
            # Distribution
            if finding_criteria.get('Distribution'):
                distribution_options = [""] + finding_criteria['Distribution']
                
                def update_distribution():
                    st.session_state[f'cumulative_distribution_{pair_id}'] = st.session_state[f"distribution_{form_key}"]
                
                distribution_selection = st.selectbox(
                    "Distribution:",
                    distribution_options,
                    index=distribution_options.index(st.session_state[f'cumulative_distribution_{pair_id}']) if st.session_state[f'cumulative_distribution_{pair_id}'] in distribution_options else 0,
                    key=f"distribution_{form_key}",
                    help="Select the distribution pattern",
                    on_change=update_distribution
                )
        
        # Notes field
        def update_notes():
            st.session_state[f'cumulative_notes_{pair_id}'] = st.session_state[f"notes_{form_key}"]
        
        notes_selection = st.text_area(
            "Comparative Notes:",
            value=st.session_state[f'cumulative_notes_{pair_id}'],
            placeholder="Enter observations about the progression or changes between the two reports...",
            height=40,
            key=f"notes_{form_key}",
            on_change=update_notes
        )
        
        # Add Finding button
        if st.button("➕ Add Cumulative Finding", key=f"add_{form_key}", use_container_width=True):
            # Prepare form data for CSV save (using new boolean structure)
            current_findings = get_existing_cumulative_findings(current_accession, prior_accession, save_path_prefix)
            
            # Add the new finding to existing findings
            current_findings[selected_finding] = {
                'progression': st.session_state[f'shared_progression_{pair_id}'],
                'descriptors': st.session_state[f'cumulative_descriptors_{pair_id}'] if finding_criteria.get('Radiological_Descriptors') else "",
                'laterality': st.session_state[f'cumulative_laterality_{pair_id}'] if finding_criteria.get('Laterality') else "",
                'anatomic_site': st.session_state[f'cumulative_anatomic_{pair_id}'] if finding_criteria.get('Anatomic_Site') else "",
                'size_quantification': st.session_state[f'cumulative_size_{pair_id}'] if finding_criteria.get('Size_Quantification') else "",
                'stability': st.session_state[f'cumulative_stability_{pair_id}'] if finding_criteria.get('Stability') else "",
                'distribution': st.session_state[f'cumulative_distribution_{pair_id}'] if finding_criteria.get('Distribution') else "",
                'notes': st.session_state[f'cumulative_notes_{pair_id}']
            }
            
            # Save to CSV if accession numbers are provided
            if current_accession and prior_accession:
                success = save_cumulative_analysis(current_accession, prior_accession, current_findings, save_path_prefix)
                if success:
                    st.success(f"✅ Cumulative finding '{selected_finding}' added!")
                    # Clear the form for next finding
                    st.session_state[f'cumulative_finding_{pair_id}'] = ""
                    st.session_state[f'cumulative_descriptors_{pair_id}'] = ""
                    st.session_state[f'cumulative_laterality_{pair_id}'] = ""
                    st.session_state[f'cumulative_anatomic_{pair_id}'] = ""
                    st.session_state[f'cumulative_size_{pair_id}'] = ""
                    st.session_state[f'cumulative_stability_{pair_id}'] = ""
                    st.session_state[f'cumulative_distribution_{pair_id}'] = ""
                    st.session_state[f'cumulative_notes_{pair_id}'] = ""
                    st.rerun()
                else:
                    st.error("❌ Failed to save cumulative finding")
            else:
                st.success("✅ Cumulative finding added!")
            
            return True
    
    elif selected_finding and selected_finding != "":
        # Basic form if finding not in criteria
        st.markdown("**Basic Assessment**")
        
        # Progression field - synchronized
        progression_options = ["", "Worsening", "Remaining Same", "Improving"]
        
        def update_progression():
            st.session_state[f'shared_progression_{pair_id}'] = st.session_state[f"basic_progression_{form_key}"]
        
        progression_selection = st.selectbox(
            "Overall Progression:",
            progression_options,
            index=progression_options.index(st.session_state[f'shared_progression_{pair_id}']) if st.session_state[f'shared_progression_{pair_id}'] in progression_options else 0,
            key=f"basic_progression_{form_key}",
            help="Overall progression from prior to current (synchronized)",
            on_change=update_progression
        )
        
        # Notes field
        def update_notes():
            st.session_state[f'cumulative_notes_{pair_id}'] = st.session_state[f"basic_notes_{form_key}"]
        
        notes_selection = st.text_area(
            "Comparative Notes:",
            value=st.session_state[f'cumulative_notes_{pair_id}'],
            placeholder="Enter observations about the progression or changes between the two reports...",
            height=40,
            key=f"basic_notes_{form_key}",
            on_change=update_notes
        )
        
        if st.button("➕ Add Cumulative Finding", key=f"basic_add_{form_key}", use_container_width=True):
            # Prepare form data for CSV save (using new boolean structure)
            current_findings = get_existing_cumulative_findings(current_accession, prior_accession, save_path_prefix)
            
            # Add the new finding to existing findings
            current_findings[selected_finding] = {
                'progression': st.session_state[f'shared_progression_{pair_id}'],
                'descriptors': "",
                'laterality': "",
                'anatomic_site': "",
                'size_quantification': "",
                'stability': "",
                'distribution': "",
                'notes': st.session_state[f'cumulative_notes_{pair_id}']
            }
            
            # Save to CSV if accession numbers are provided
            if current_accession and prior_accession:
                success = save_cumulative_analysis(current_accession, prior_accession, current_findings, save_path_prefix)
                if success:
                    st.success(f"✅ Cumulative finding '{selected_finding}' added!")
                    # Clear the form for next finding
                    st.session_state[f'cumulative_finding_{pair_id}'] = ""
                    st.session_state[f'cumulative_notes_{pair_id}'] = ""
                    st.rerun()
                else:
                    st.error("❌ Failed to save cumulative finding")
            else:
                st.success("✅ Cumulative finding added!")
    
    elif selected_finding == "":
        st.info("👆 Please select a finding to see specific assessment fields")
    
    # Show existing cumulative findings after the form section
    if existing_findings:
        display_existing_findings(existing_findings, "Existing Cumulative Findings")
    
    return False

def render_cumulative_finding_details_form(finding, criteria_dict, session_key, unique_key):
    """Render details form for a specific cumulative finding"""
    # Progression field (always present for cumulative analysis)
    progression_options = ["", "Worsening", "Remaining Same", "Improving"]
    current_progression = st.session_state[session_key][finding].get('progression', '')
    default_progression_index = progression_options.index(current_progression) if current_progression in progression_options else 0
    
    st.session_state[session_key][finding]['progression'] = st.selectbox(
        f"Overall Progression for {finding}:",
        progression_options,
        index=default_progression_index,
        key=f"progression_{unique_key}",
        help="Overall progression from prior to current"
    )
    
    if not criteria_dict or finding not in criteria_dict:
        # Basic form for findings not in criteria
        notes_value = st.session_state[session_key][finding].get('notes', '')
        st.session_state[session_key][finding]['notes'] = st.text_area(
            f"Comparative Notes for {finding}:",
            value=notes_value,
            placeholder="Enter observations about progression or changes...",
            height=40,
            key=f"notes_{unique_key}"
        )
        return
    
    finding_criteria = criteria_dict[finding]
    
    # Create columns for better layout
    col1, col2 = st.columns(2)
    
    with col1:
        # Radiological Descriptors
        if finding_criteria.get('Radiological_Descriptors'):
            descriptors_options = [""] + finding_criteria['Radiological_Descriptors']
            current_value = st.session_state[session_key][finding].get('descriptors', '')
            default_index = descriptors_options.index(current_value) if current_value in descriptors_options else 0
            
            st.session_state[session_key][finding]['descriptors'] = st.selectbox(
                "Radiological Descriptors:",
                descriptors_options,
                index=default_index,
                key=f"descriptors_{unique_key}",
                help="Select the radiological descriptor"
            )
        
        # Laterality
        if finding_criteria.get('Laterality'):
            laterality_options = [""] + finding_criteria['Laterality']
            current_value = st.session_state[session_key][finding].get('laterality', '')
            default_index = laterality_options.index(current_value) if current_value in laterality_options else 0
            
            st.session_state[session_key][finding]['laterality'] = st.selectbox(
                "Laterality:",
                laterality_options,
                index=default_index,
                key=f"laterality_{unique_key}",
                help="Select the laterality"
            )
        
        # Anatomic Site
        if finding_criteria.get('Anatomic_Site'):
            anatomic_options = [""] + finding_criteria['Anatomic_Site']
            current_value = st.session_state[session_key][finding].get('anatomic_site', '')
            default_index = anatomic_options.index(current_value) if current_value in anatomic_options else 0
            
            st.session_state[session_key][finding]['anatomic_site'] = st.selectbox(
                "Anatomic Site:",
                anatomic_options,
                index=default_index,
                key=f"anatomic_{unique_key}",
                help="Select the anatomic site"
            )
    
    with col2:
        # Size/Quantification
        if finding_criteria.get('Size_Quantification'):
            size_options = [""] + finding_criteria['Size_Quantification']
            current_value = st.session_state[session_key][finding].get('size_quantification', '')
            default_index = size_options.index(current_value) if current_value in size_options else 0
            
            st.session_state[session_key][finding]['size_quantification'] = st.selectbox(
                "Size/Quantification:",
                size_options,
                index=default_index,
                key=f"size_{unique_key}",
                help="Select the size or quantification"
            )
        
        # Stability
        if finding_criteria.get('Stability'):
            stability_options = [""] + finding_criteria['Stability']
            current_value = st.session_state[session_key][finding].get('stability', '')
            default_index = stability_options.index(current_value) if current_value in stability_options else 0
            
            st.session_state[session_key][finding]['stability'] = st.selectbox(
                "Stability:",
                stability_options,
                index=default_index,
                key=f"stability_{unique_key}",
                help="Select the stability"
            )
        
        # Distribution
        if finding_criteria.get('Distribution'):
            distribution_options = [""] + finding_criteria['Distribution']
            current_value = st.session_state[session_key][finding].get('distribution', '')
            default_index = distribution_options.index(current_value) if current_value in distribution_options else 0
            
            st.session_state[session_key][finding]['distribution'] = st.selectbox(
                "Distribution:",
                distribution_options,
                index=default_index,
                key=f"distribution_{unique_key}",
                help="Select the distribution pattern"
            )
    
    # Notes field (full width)
    notes_value = st.session_state[session_key][finding].get('notes', '')
    st.session_state[session_key][finding]['notes'] = st.text_area(
        f"Comparative Notes for {finding}:",
        value=notes_value,
        placeholder="Enter observations about progression or changes...",
        height=40,
        key=f"notes_{unique_key}"
    )

def render_dynamic_form(form_key, title, criteria_dict, report_accession, current_accession=None, prior_accession=None):
    """Render a dynamic form based on clinical criteria with persistent session state"""
    st.markdown(f"### {title}")
    
    # Determine if this is current or prior analysis
    analysis_type = "current" if "Current" in title else "prior"
    
    # Get existing findings for persistence loading (but don't display yet)
    save_path_prefix = st.session_state.get('output_file', 'analysis_results').replace('.csv', '')
    existing_findings = get_existing_findings(report_accession, analysis_type, save_path_prefix)
    
    # Initialize session state for this specific analysis type
    for field in ['finding', 'descriptors', 'laterality', 'anatomic_site', 'size_quantification', 'stability', 'distribution', 'notes']:
        if f'{analysis_type}_{field}_{report_accession}' not in st.session_state:
            st.session_state[f'{analysis_type}_{field}_{report_accession}'] = ""
    
    # Load existing findings into session state if they exist and session state is empty
    persistence_key = f'{analysis_type}_persistence_loaded_{report_accession}'
    if existing_findings and not st.session_state.get(persistence_key, False):
        # If there are existing findings, populate session state with the most recent finding for editing
        if len(existing_findings) > 0:
            # Get the last added finding (could be any finding, user can select different ones)
            last_finding_name = list(existing_findings.keys())[-1]
            last_finding_data = existing_findings[last_finding_name]
            
            # Populate session state
            st.session_state[f'{analysis_type}_finding_{report_accession}'] = last_finding_name
            st.session_state[f'{analysis_type}_descriptors_{report_accession}'] = last_finding_data.get('descriptors', '')
            st.session_state[f'{analysis_type}_laterality_{report_accession}'] = last_finding_data.get('laterality', '')
            st.session_state[f'{analysis_type}_anatomic_site_{report_accession}'] = last_finding_data.get('anatomic_site', '')
            st.session_state[f'{analysis_type}_size_quantification_{report_accession}'] = last_finding_data.get('size_quantification', '')
            st.session_state[f'{analysis_type}_stability_{report_accession}'] = last_finding_data.get('stability', '')
            st.session_state[f'{analysis_type}_distribution_{report_accession}'] = last_finding_data.get('distribution', '')
            st.session_state[f'{analysis_type}_notes_{report_accession}'] = last_finding_data.get('notes', '')
        
        # Mark that we've loaded the persistence for this report
        st.session_state[persistence_key] = True
    
    # Finding selection outside the form for dynamic updates
    findings = [""] + list(criteria_dict.keys()) if criteria_dict else [""] + get_all_findings()
    
    def update_finding():
        st.session_state[f'{analysis_type}_finding_{report_accession}'] = st.session_state[f"finding_{form_key}"]
    
    selected_finding = st.selectbox(
        "Primary Finding:",
        findings,
        index=findings.index(st.session_state[f'{analysis_type}_finding_{report_accession}']) if st.session_state[f'{analysis_type}_finding_{report_accession}'] in findings else 0,
        key=f"finding_{form_key}",
        help="Select the primary finding/diagnosis",
        on_change=update_finding
    )
    
    # If a finding is selected, show dynamic form
    if selected_finding and selected_finding in (criteria_dict or {}):
        finding_criteria = criteria_dict[selected_finding]
        
        st.markdown("**Clinical Assessment Details**")
        
        # Create columns for better layout
        col1, col2 = st.columns(2)
        
        with col1:
            # Radiological Descriptors
            if finding_criteria.get('Radiological_Descriptors'):
                descriptors_options = [""] + finding_criteria['Radiological_Descriptors']
                
                def update_descriptors():
                    st.session_state[f'{analysis_type}_descriptors_{report_accession}'] = st.session_state[f"descriptors_{form_key}"]
                
                descriptors_selection = st.selectbox(
                    "Radiological Descriptors:",
                    descriptors_options,
                    index=descriptors_options.index(st.session_state[f'{analysis_type}_descriptors_{report_accession}']) if st.session_state[f'{analysis_type}_descriptors_{report_accession}'] in descriptors_options else 0,
                    key=f"descriptors_{form_key}",
                    help="Select the radiological descriptor",
                    on_change=update_descriptors
                )
            
            # Laterality
            if finding_criteria.get('Laterality'):
                laterality_options = [""] + finding_criteria['Laterality']
                
                def update_laterality():
                    st.session_state[f'{analysis_type}_laterality_{report_accession}'] = st.session_state[f"laterality_{form_key}"]
                
                laterality_selection = st.selectbox(
                    "Laterality:",
                    laterality_options,
                    index=laterality_options.index(st.session_state[f'{analysis_type}_laterality_{report_accession}']) if st.session_state[f'{analysis_type}_laterality_{report_accession}'] in laterality_options else 0,
                    key=f"laterality_{form_key}",
                    help="Select the laterality",
                    on_change=update_laterality
                )
            
            # Anatomic Site
            if finding_criteria.get('Anatomic_Site'):
                anatomic_options = [""] + finding_criteria['Anatomic_Site']
                
                def update_anatomic():
                    st.session_state[f'{analysis_type}_anatomic_site_{report_accession}'] = st.session_state[f"anatomic_{form_key}"]
                
                anatomic_selection = st.selectbox(
                    "Anatomic Site:",
                    anatomic_options,
                    index=anatomic_options.index(st.session_state[f'{analysis_type}_anatomic_site_{report_accession}']) if st.session_state[f'{analysis_type}_anatomic_site_{report_accession}'] in anatomic_options else 0,
                    key=f"anatomic_{form_key}",
                    help="Select the anatomic site",
                    on_change=update_anatomic
                )
        
        with col2:
            # Size/Quantification
            if finding_criteria.get('Size_Quantification'):
                size_options = [""] + finding_criteria['Size_Quantification']
                
                def update_size():
                    st.session_state[f'{analysis_type}_size_quantification_{report_accession}'] = st.session_state[f"size_{form_key}"]
                
                size_selection = st.selectbox(
                    "Size/Quantification:",
                    size_options,
                    index=size_options.index(st.session_state[f'{analysis_type}_size_quantification_{report_accession}']) if st.session_state[f'{analysis_type}_size_quantification_{report_accession}'] in size_options else 0,
                    key=f"size_{form_key}",
                    help="Select the size or quantification",
                    on_change=update_size
                )
            
            # Stability
            if finding_criteria.get('Stability'):
                stability_options = [""] + finding_criteria['Stability']
                
                def update_stability():
                    st.session_state[f'{analysis_type}_stability_{report_accession}'] = st.session_state[f"stability_{form_key}"]
                
                stability_selection = st.selectbox(
                    "Stability:",
                    stability_options,
                    index=stability_options.index(st.session_state[f'{analysis_type}_stability_{report_accession}']) if st.session_state[f'{analysis_type}_stability_{report_accession}'] in stability_options else 0,
                    key=f"stability_{form_key}",
                    help="Select the stability",
                    on_change=update_stability
                )
            
            # Distribution
            if finding_criteria.get('Distribution'):
                distribution_options = [""] + finding_criteria['Distribution']
                
                def update_distribution():
                    st.session_state[f'{analysis_type}_distribution_{report_accession}'] = st.session_state[f"distribution_{form_key}"]
                
                distribution_selection = st.selectbox(
                    "Distribution:",
                    distribution_options,
                    index=distribution_options.index(st.session_state[f'{analysis_type}_distribution_{report_accession}']) if st.session_state[f'{analysis_type}_distribution_{report_accession}'] in distribution_options else 0,
                    key=f"distribution_{form_key}",
                    help="Select the distribution pattern",
                    on_change=update_distribution
                )
        
        # Notes field
        def update_notes():
            st.session_state[f'{analysis_type}_notes_{report_accession}'] = st.session_state[f"notes_{form_key}"]
        
        notes_selection = st.text_area(
            "Clinical Notes:",
            value=st.session_state[f'{analysis_type}_notes_{report_accession}'],
            placeholder="Enter clinical observations and notes...",
            height=40,
            key=f"notes_{form_key}",
            on_change=update_notes
        )
        
        # Add Finding button
        if st.button(f"➕ Add {analysis_type.title()} Finding", key=f"add_{form_key}", use_container_width=True):
            # Prepare form data for CSV save (using new boolean structure)
            current_findings = get_existing_findings(report_accession, analysis_type, save_path_prefix)
            
            # Add the new finding to existing findings
            current_findings[selected_finding] = {
                'descriptors': st.session_state[f'{analysis_type}_descriptors_{report_accession}'] if finding_criteria.get('Radiological_Descriptors') else "",
                'laterality': st.session_state[f'{analysis_type}_laterality_{report_accession}'] if finding_criteria.get('Laterality') else "",
                'anatomic_site': st.session_state[f'{analysis_type}_anatomic_site_{report_accession}'] if finding_criteria.get('Anatomic_Site') else "",
                'size_quantification': st.session_state[f'{analysis_type}_size_quantification_{report_accession}'] if finding_criteria.get('Size_Quantification') else "",
                'stability': st.session_state[f'{analysis_type}_stability_{report_accession}'] if finding_criteria.get('Stability') else "",
                'distribution': st.session_state[f'{analysis_type}_distribution_{report_accession}'] if finding_criteria.get('Distribution') else "",
                'notes': st.session_state[f'{analysis_type}_notes_{report_accession}']
            }
            
            # Save to CSV
            success = save_individual_analysis(report_accession, analysis_type, current_findings, save_path_prefix)
            if success:
                st.success(f"✅ {analysis_type.title()} finding '{selected_finding}' added!")
                # Clear the form for next finding
                st.session_state[f'{analysis_type}_finding_{report_accession}'] = ""
                st.session_state[f'{analysis_type}_descriptors_{report_accession}'] = ""
                st.session_state[f'{analysis_type}_laterality_{report_accession}'] = ""
                st.session_state[f'{analysis_type}_anatomic_site_{report_accession}'] = ""
                st.session_state[f'{analysis_type}_size_quantification_{report_accession}'] = ""
                st.session_state[f'{analysis_type}_stability_{report_accession}'] = ""
                st.session_state[f'{analysis_type}_distribution_{report_accession}'] = ""
                st.session_state[f'{analysis_type}_notes_{report_accession}'] = ""
                st.rerun()
            else:
                st.error(f"❌ Failed to save {analysis_type} finding")
            
            return True
    
    elif selected_finding and selected_finding != "":
        # Basic form if finding not in criteria
        st.markdown("**Basic Assessment**")
        
        # Notes field
        def update_notes():
            st.session_state[f'{analysis_type}_notes_{report_accession}'] = st.session_state[f"basic_notes_{form_key}"]
        
        notes_selection = st.text_area(
            "Clinical Notes:",
            value=st.session_state[f'{analysis_type}_notes_{report_accession}'],
            placeholder="Enter clinical observations and notes...",
            height=40,
            key=f"basic_notes_{form_key}",
            on_change=update_notes
        )
        
        if st.button(f"➕ Add {analysis_type.title()} Finding", key=f"basic_add_{form_key}", use_container_width=True):
            # Prepare form data for CSV save (using new boolean structure)
            current_findings = get_existing_findings(report_accession, analysis_type, save_path_prefix)
            
            # Add the new finding to existing findings
            current_findings[selected_finding] = {
                'descriptors': "",
                'laterality': "",
                'anatomic_site': "",
                'size_quantification': "",
                'stability': "",
                'distribution': "",
                'notes': st.session_state[f'{analysis_type}_notes_{report_accession}']
            }
            
            # Save to CSV
            success = save_individual_analysis(report_accession, analysis_type, current_findings, save_path_prefix)
            if success:
                st.success(f"✅ {analysis_type.title()} finding '{selected_finding}' added!")
                # Clear the form for next finding
                st.session_state[f'{analysis_type}_finding_{report_accession}'] = ""
                st.session_state[f'{analysis_type}_notes_{report_accession}'] = ""
                st.rerun()
            else:
                st.error(f"❌ Failed to save {analysis_type} finding")
            
            return True
    
    elif selected_finding == "":
        st.info("👆 Please select a finding to see specific assessment fields")
    
    # Show existing findings after the form section
    if existing_findings:
        display_existing_findings(existing_findings, f"Existing {analysis_type.title()} Findings")
    
    return False

def render_finding_details_form(finding, criteria_dict, session_key, unique_key):
    """Render details form for a specific finding"""
    if not criteria_dict or finding not in criteria_dict:
        # Basic form for findings not in criteria
        notes_value = st.session_state[session_key][finding].get('notes', '')
        st.session_state[session_key][finding]['notes'] = st.text_area(
            f"Notes for {finding}:",
            value=notes_value,
            placeholder="Enter clinical observations and notes...",
            height=40,
            key=f"notes_{unique_key}"
        )
        return
    
    finding_criteria = criteria_dict[finding]
    
    # Create columns for better layout
    col1, col2 = st.columns(2)
    
    with col1:
        # Radiological Descriptors
        if finding_criteria.get('Radiological_Descriptors'):
            descriptors_options = [""] + finding_criteria['Radiological_Descriptors']
            current_value = st.session_state[session_key][finding].get('descriptors', '')
            default_index = descriptors_options.index(current_value) if current_value in descriptors_options else 0
            
            st.session_state[session_key][finding]['descriptors'] = st.selectbox(
                "Radiological Descriptors:",
                descriptors_options,
                index=default_index,
                key=f"descriptors_{unique_key}",
                help="Select the radiological descriptor"
            )
        
        # Laterality
        if finding_criteria.get('Laterality'):
            laterality_options = [""] + finding_criteria['Laterality']
            current_value = st.session_state[session_key][finding].get('laterality', '')
            default_index = laterality_options.index(current_value) if current_value in laterality_options else 0
            
            st.session_state[session_key][finding]['laterality'] = st.selectbox(
                "Laterality:",
                laterality_options,
                index=default_index,
                key=f"laterality_{unique_key}",
                help="Select the laterality"
            )
        
        # Anatomic Site
        if finding_criteria.get('Anatomic_Site'):
            anatomic_options = [""] + finding_criteria['Anatomic_Site']
            current_value = st.session_state[session_key][finding].get('anatomic_site', '')
            default_index = anatomic_options.index(current_value) if current_value in anatomic_options else 0
            
            st.session_state[session_key][finding]['anatomic_site'] = st.selectbox(
                "Anatomic Site:",
                anatomic_options,
                index=default_index,
                key=f"anatomic_{unique_key}",
                help="Select the anatomic site"
            )
    
    with col2:
        # Size/Quantification
        if finding_criteria.get('Size_Quantification'):
            size_options = [""] + finding_criteria['Size_Quantification']
            current_value = st.session_state[session_key][finding].get('size_quantification', '')
            default_index = size_options.index(current_value) if current_value in size_options else 0
            
            st.session_state[session_key][finding]['size_quantification'] = st.selectbox(
                "Size/Quantification:",
                size_options,
                index=default_index,
                key=f"size_{unique_key}",
                help="Select the size or quantification"
            )
        
        # Stability
        if finding_criteria.get('Stability'):
            stability_options = [""] + finding_criteria['Stability']
            current_value = st.session_state[session_key][finding].get('stability', '')
            default_index = stability_options.index(current_value) if current_value in stability_options else 0
            
            st.session_state[session_key][finding]['stability'] = st.selectbox(
                "Stability:",
                stability_options,
                index=default_index,
                key=f"stability_{unique_key}",
                help="Select the stability"
            )
        
        # Distribution
        if finding_criteria.get('Distribution'):
            distribution_options = [""] + finding_criteria['Distribution']
            current_value = st.session_state[session_key][finding].get('distribution', '')
            default_index = distribution_options.index(current_value) if current_value in distribution_options else 0
            
            st.session_state[session_key][finding]['distribution'] = st.selectbox(
                "Distribution:",
                distribution_options,
                index=default_index,
                key=f"distribution_{unique_key}",
                help="Select the distribution pattern"
            )
    
    # Notes field (full width)
    notes_value = st.session_state[session_key][finding].get('notes', '')
    st.session_state[session_key][finding]['notes'] = st.text_area(
        f"Clinical Notes for {finding}:",
        value=notes_value,
        placeholder="Enter clinical observations and notes...",
        height=40,
        key=f"notes_{unique_key}"
    )

def show_file_configuration():
    """Show the file configuration page"""
    st.markdown("# 🫁 Chest X-Ray Report Pairs Viewer")
    st.markdown("## 📁 Configuration Setup")
    st.markdown("Configure your input and output files to get started")
    
    # Get available CSV files
    csv_files = get_csv_files()
    
    if not csv_files:
        st.error("❌ No CSV files found in current directory!")
        st.info("Please ensure you have CSV files in the same directory as this application.")
        st.stop()
    
    # Configuration form
    with st.form("file_configuration_form"):
        st.markdown("## 📋 Select Your Files")
        
        config_col1, config_col2 = st.columns(2)
        
        with config_col1:
            st.markdown("### 📥 Input File")
            default_index = 0
            if 'selected_with_priors.csv' in csv_files:
                default_index = csv_files.index('selected_with_priors.csv')
            
            selected_input_file = st.selectbox(
                "Choose CSV file to load:",
                csv_files,
                index=default_index,
                help="Select the CSV file containing report pairs data"
            )
            
            # Show file preview
            if selected_input_file:
                try:
                    preview_df = pd.read_csv(selected_input_file)
                    st.success(f"✅ Found {len(preview_df)} records")
                    
                    # Check for required columns
                    if 'AccessionNumber' in preview_df.columns and 'cxr_prior' in preview_df.columns:
                        prior_count = preview_df['cxr_prior'].notna().sum()
                        st.info(f"📊 {prior_count} records have prior reports")
                    else:
                        st.warning("⚠️ Missing required columns: AccessionNumber, cxr_prior")
                        
                except Exception as e:
                    st.error(f"❌ Error reading file: {e}")
        
        with config_col2:
            st.markdown("### 💾 Output File")
            default_output = "analysis_results.csv"
            selected_output_file = st.text_input(
                "Analysis results filename:",
                value=default_output,
                help="Enter filename for saving analysis results (will be created if doesn't exist)"
            )
            
            # Ensure .csv extension
            if not selected_output_file.endswith('.csv'):
                selected_output_file += '.csv'
            
            # Show output file status
            if os.path.exists(selected_output_file):
                existing_df = pd.read_csv(selected_output_file)
                st.info(f"📄 File exists with {len(existing_df)} records")
                st.caption("New data will be appended/updated")
            else:
                st.success("📄 New file will be created")
        
        st.markdown("---")
        
        # Summary
        st.markdown("### 📋 Configuration Summary")
        st.markdown(f"""
        - **Input File:** `{selected_input_file}`
        - **Output File:** `{selected_output_file}`
        """)
        
        # Submit button
        submitted = st.form_submit_button(
            "🚀 Start Analysis", 
            use_container_width=True,
            type="primary"
        )
        
        if submitted:
            # Store configuration in session state
            st.session_state.input_file = selected_input_file
            st.session_state.output_file = selected_output_file
            st.session_state.configuration_complete = True
            st.session_state.pair_index = 0  # Reset to first pair
            
            # Initialize both CSV files
            save_path_prefix = st.session_state.output_file.replace('.csv', '')
            individual_csv, cumulative_csv = initialize_csv_files(save_path_prefix)
            
            st.success("✅ Configuration saved! Loading application...")
            st.rerun()

def main():
    # Page configuration
    st.set_page_config(
        page_title="Chest X-Ray Report Pairs Viewer",
        page_icon="🫁",
        layout="wide"
    )
    
    # Check if configuration is complete
    if not st.session_state.get('configuration_complete', False):
        show_file_configuration()
        return
    
    # Custom CSS for ultra-minimal spacing and maximum compactness
    st.markdown("""
    <style>
    /* Ultra-compact main container */
    .main > div {
        padding-top: 0rem;
        padding-bottom: 0rem;
    }
    .main .block-container {
        padding-top: 0.1rem !important;
        padding-bottom: 0rem !important;
        gap: 0rem !important;
    }
    .appview-container .main .block-container {
        padding-top: 0.1rem !important;
        max-width: none !important;
    }
    
    /* Eliminate spacing between all elements */
    .element-container {
        margin-bottom: 0rem !important;
        margin-top: 0rem !important;
        gap: 0rem !important;
    }
    .stMarkdown {
        margin-bottom: 0rem !important;
        margin-top: 0rem !important;
    }
    
    /* Ultra-compact buttons */
    .stButton > button {
        height: 1.8rem;
        font-weight: bold;
        border-radius: 3px;
        margin-bottom: 0rem !important;
        margin-top: 0rem !important;
        padding: 0.2rem 0.5rem !important;
    }
    
    /* Ultra-compact form elements */
    .stSelectbox > div {
        margin-bottom: 0rem !important;
        margin-top: 0rem !important;
    }
    .stSelectbox > div > div {
        margin-bottom: 0rem !important;
    }
    .stTextArea > div {
        margin-bottom: 0rem !important;
        margin-top: 0rem !important;
    }
    .stTextInput > div {
        margin-bottom: 0rem !important;
        margin-top: 0rem !important;
    }
    
    /* Ultra-compact radio buttons */
    .stRadio > div {
        margin-bottom: 0rem !important;
        margin-top: 0rem !important;
        gap: 0rem !important;
    }
    div[data-testid="stRadio"] {
        margin-bottom: 0rem !important;
        margin-top: 0rem !important;
    }
    
    /* Ultra-compact columns */
    div[data-testid="column"] {
        padding: 0rem 0.1rem !important;
        gap: 0rem !important;
    }
    
    /* Compact expandable sections */
    .streamlit-expanderHeader {
        padding: 0.2rem !important;
    }
    .streamlit-expanderContent {
        padding: 0.2rem !important;
    }
    
    /* Compact forms */
    .stForm {
        border: none !important;
        padding: 0rem !important;
    }
    
    /* Remove spacing from spinners and other components */
    .stSpinner > div {
        margin: 0rem !important;
    }
    
    /* Ultra-compact metric containers */
    div[data-testid="metric-container"] {
        background-color: rgba(28, 131, 225, 0.1);
        border: 1px solid rgba(28, 131, 225, 0.1);
        padding: 0.1rem;
        border-radius: 0.2rem;
        color: rgb(30, 103, 119);
        overflow-wrap: break-word;
        margin: 0rem !important;
    }
    
    /* Remove spacing from headers */
    h1, h2, h3, h4, h5, h6 {
        margin-top: 0rem !important;
        margin-bottom: 0.2rem !important;
        padding: 0rem !important;
    }
    
    /* Ultra-compact error/warning/info boxes */
    .stAlert {
        padding: 0.2rem !important;
        margin: 0.1rem 0rem !important;
    }
    
    /* Ultra-compact subheaders and bold text */
    .stMarkdown p strong {
        margin: 0rem !important;
        padding: 0rem !important;
    }
    
    /* Compact info messages */
    .stInfo {
        padding: 0.2rem !important;
        margin: 0.1rem 0rem !important;
    }
    
    /* Ultra-compact success/error messages */
    .stSuccess, .stError, .stWarning {
        padding: 0.2rem !important;
        margin: 0.1rem 0rem !important;
    }
    
    /* Remove spacing from dividers */
    hr {
        margin: 0.2rem 0rem !important;
    }
    </style>
    """, unsafe_allow_html=True)
    
    # Load data
    with st.spinner(f"🔄 Loading report pairs from {st.session_state.input_file}..."):
        pairs = load_and_process_data(st.session_state.input_file)
    
    # Load clinical criteria
    with st.spinner("📋 Loading clinical criteria..."):
        criteria_dict = load_clinical_criteria()
    
    if not pairs:
        st.error("❌ No report pairs found or data could not be loaded.")
        st.info("Please ensure 'selected_with_priors.csv' is in the current directory.")
        return
    
    if not criteria_dict:
        st.warning("⚠️ Clinical criteria could not be loaded. Forms will use basic options.")
    
    # Navigation state management
    if 'pair_index' not in st.session_state:
        st.session_state.pair_index = 0
    
    # Track when pair changes to reset persistence flags
    if 'last_pair_index' not in st.session_state:
        st.session_state.last_pair_index = st.session_state.pair_index
    
    # If pair index changed, reset persistence flags for the new pair
    if st.session_state.last_pair_index != st.session_state.pair_index:
        st.session_state.last_pair_index = st.session_state.pair_index
        # Clear persistence flags for all reports in the new pair
        current_pair = pairs[st.session_state.pair_index]
        current_acc = current_pair['current']['AccessionNumber']
        prior_acc = current_pair['prior']['AccessionNumber']
        pair_id = f"{current_acc}_{prior_acc}"
        
        # Reset persistence flags
        for analysis_type in ['current', 'prior']:
            for acc in [current_acc, prior_acc]:
                persistence_key = f'{analysis_type}_persistence_loaded_{acc}'
                if persistence_key in st.session_state:
                    del st.session_state[persistence_key]
        
        cumulative_persistence_key = f'cumulative_persistence_loaded_{pair_id}'
        if cumulative_persistence_key in st.session_state:
            del st.session_state[cumulative_persistence_key]
    
    # Ensure pair_index is within bounds
    if st.session_state.pair_index >= len(pairs):
        st.session_state.pair_index = len(pairs) - 1
    if st.session_state.pair_index < 0:
        st.session_state.pair_index = 0
    
    # Navigation section - ultra-compact with jump dropdown on same row
    nav_col1, nav_col2, nav_col3, nav_col4, nav_col5, nav_col6 = st.columns([0.8, 0.8, 1.5, 0.8, 0.8, 2], gap="small")
    
    with nav_col1:
        if st.button("⏪ First", disabled=(st.session_state.pair_index == 0)):
            st.session_state.pair_index = 0
            st.rerun()
    
    with nav_col2:
        if st.button("◀ Previous", disabled=(st.session_state.pair_index == 0)):
            st.session_state.pair_index -= 1
            st.rerun()
    
    with nav_col3:
        st.markdown(f"""
        <div style="
            text-align: center;
            font-size: 0.9em;
            font-weight: bold;
            padding: 0.1rem;
            background: linear-gradient(135deg, #e3f2fd 0%, #bbdefb 100%);
            border-radius: 3px;
            margin: 0rem;
            border: 1px solid #2196f3;
            color: #1565c0;
        ">
            📋 Pair {st.session_state.pair_index + 1} of {len(pairs)}
        </div>
        """, unsafe_allow_html=True)
    
    with nav_col4:
        if st.button("Next ▶", disabled=(st.session_state.pair_index == len(pairs) - 1)):
            st.session_state.pair_index += 1
            st.rerun()
    
    with nav_col5:
        if st.button("Last ⏩", disabled=(st.session_state.pair_index == len(pairs) - 1)):
            st.session_state.pair_index = len(pairs) - 1
            st.rerun()
    
    with nav_col6:
        # Quick navigation dropdown on same row
        current_pair = pairs[st.session_state.pair_index]
        selected_pair = st.selectbox(
            "Jump to pair:",
            range(len(pairs)),
            index=st.session_state.pair_index,
            format_func=lambda x: f"Pair {x+1}: {pairs[x]['current']['AccessionNumber'][:12]}...←{pairs[x]['prior']['AccessionNumber'][:12]}...",
            help="Select a specific pair to jump to"
        )
        
        if selected_pair != st.session_state.pair_index:
            st.session_state.pair_index = selected_pair
            st.rerun()
            
    current_pair = pairs[st.session_state.pair_index]
    
    # Page selection tabs - for current vs prior (ultra-compact)
    page_tab = st.radio(
        "📄 View:",
        ["🔵 Current Report", "🔴 Prior Report"],
        horizontal=True,
        key="page_tab",
        help="Switch between current and prior report analysis"
    )
    
    # Conditional page rendering based on selected tab
    if page_tab == "🔵 Current Report":
        # Current Report Page - Ultra-compact layout
        report_col, form_col, cumulative_col = st.columns([1.2, 1, 1], gap="small")
        
        with report_col:
            display_report(current_pair['current'], "Current Report")
        
        with form_col:
            if criteria_dict:
                render_dynamic_form(
                    f"current_form_{current_pair['current']['AccessionNumber']}", 
                    "Current Analysis", 
                    criteria_dict, 
                    current_pair['current']['AccessionNumber'],
                    current_pair['current']['AccessionNumber'],
                    current_pair['prior']['AccessionNumber']
                )
            else:
                st.error("⚠️ Clinical criteria not loaded")
        
        with cumulative_col:
            if criteria_dict:
                render_cumulative_form(
                    f"current_cumulative_{current_pair['current']['AccessionNumber']}", 
                    "🔄 Cumulative Analysis", 
                    criteria_dict, 
                    current_pair['current']['AccessionNumber'],
                    f"{current_pair['current']['AccessionNumber']}_{current_pair['prior']['AccessionNumber']}",
                    current_pair['current']['AccessionNumber'],
                    current_pair['prior']['AccessionNumber']
                )
            else:
                st.error("⚠️ Clinical criteria not loaded")

    else:  # Prior Report Page
        # Prior Report Page - Ultra-compact layout
        report_col, form_col, cumulative_col = st.columns([1.2, 1, 1], gap="small")
        
        with report_col:
            display_report(current_pair['prior'], "Prior Report")
        
        with form_col:
            if criteria_dict:
                render_dynamic_form(
                    f"prior_form_{current_pair['prior']['AccessionNumber']}", 
                    "Prior Analysis", 
                    criteria_dict, 
                    current_pair['prior']['AccessionNumber'],
                    current_pair['current']['AccessionNumber'],
                    current_pair['prior']['AccessionNumber']
                )
            else:
                st.error("⚠️ Clinical criteria not loaded")
        
        with cumulative_col:
            if criteria_dict:
                render_cumulative_form(
                    f"prior_cumulative_{current_pair['prior']['AccessionNumber']}", 
                    "🔄 Cumulative Analysis", 
                    criteria_dict, 
                    current_pair['prior']['AccessionNumber'],
                    f"{current_pair['current']['AccessionNumber']}_{current_pair['prior']['AccessionNumber']}",
                    current_pair['current']['AccessionNumber'],
                    current_pair['prior']['AccessionNumber']
                )
            else:
                st.error("⚠️ Clinical criteria not loaded")
    
    # Footer with helpful information - ultra-compact
    st.markdown("""
    <div style="text-align: center; color: #666; padding: 0.1rem; font-size: 0.75em; margin: 0rem;">
        💡 Use navigation buttons or dropdown to browse report pairs. 📝 Metadata in collapsible sections.
    </div>
    """, unsafe_allow_html=True)

if __name__ == "__main__":
    main()