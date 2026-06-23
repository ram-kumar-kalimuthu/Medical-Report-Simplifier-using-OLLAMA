# Code Dump

This document contains the requested source files verbatim.

## app.py

```python
import streamlit as st
import os
import textstat
from langchain_ollama import ChatOllama
from pdf_utils import extract_text_from_pdf, save_as_pdf

# --- CONFIGURATION ---
st.set_page_config(layout="wide", page_title="Medical Report Simplifier Pro")

# Initialize Local LLM
llm = ChatOllama(
    model="llama3.2:3b", 
    temperature=0.1,
    base_url="http://localhost:11434"
)

# --- AI LOGIC FUNCTIONS ---

def get_refinement_feedback(original, simplified):
    """The Auditor: Checks for clinical errors."""
    auditor_prompt = f"""
    Compare the ORIGINAL clinical text with the SIMPLIFIED version.
    Identify if any critical medical facts were:
    1. Changed (e.g., 'Positive' became 'Negative')
    2. Omitted (A diagnosis was deleted)
    3. Hallucinated (New advice added)

    If safe, reply: 'VERIFIED: SAFE'. 
    If unsafe, list the errors clearly.
    
    ORIGINAL: {original}
    SIMPLIFIED: {simplified}
    """
    return llm.invoke(auditor_prompt).content

def stream_simplification(text):
    """The Simplifier: Generates the 6th-grade version."""
    system_instruction = (
        "You are a Patient Health Literacy Expert. "
        "Simplify the medical report for a 6th-grade reading level. "
        "Use bullet points, replace jargon with simple terms in parentheses, "
        "and explicitly state if results are 'Normal' or 'Good news'."
    )
    # We use stream to make the UI feel faster
    return llm.stream(f"{system_instruction}\n\nReport: {text}")

# --- STREAMLIT UI ---

st.title("🛡️ Medical Report Simplifier")
st.markdown("### Powered by Local AI (Llama 3.2)")

# Sidebar for Metrics
with st.sidebar:
    st.header("Project Metrics")
    st.info("Goal: 90% Accuracy via Self-Correction")
    st.write("Current Model: Llama 3.2 (3B)")

# File Upload Section
uploaded_file = st.file_uploader("Upload Medical PDF (Scanned or Digital)", type="pdf")

if uploaded_file:
    # Save temporary file for processing
    temp_path = "temp_upload.pdf"
    with open(temp_path, "wb") as f:
        f.write(uploaded_file.getbuffer())

    # 1. Extraction Phase
    with st.spinner("Extracting and Cleaning Clinical Data..."):
        raw_text = extract_text_from_pdf(temp_path)
        
    col1, col2 = st.columns(2)
    
    with col1:
        st.subheader("Original Clinical Text")
        st.text_area("Raw Data", raw_text, height=400)
        orig_grade = textstat.flesch_kincaid_grade(raw_text)
        st.caption(f"Complexity: Grade {orig_grade}")

    with col2:
        st.subheader("Simplified Patient Version")
        if st.button("Generate Simplification"):
            # A. First Pass (Streaming for Demo Impact)
            st.write("---")
            container = st.empty()
            full_response = ""
            
            # Use the streaming generator
            for chunk in stream_simplification(raw_text):
                full_response += chunk.content
                container.markdown(full_response)
            
            # B. Verification Phase (Internal Audit)
            with st.status("Verifying Clinical Accuracy...", expanded=False) as status:
                feedback = get_refinement_feedback(raw_text, full_response)
                if "VERIFIED: SAFE" in feedback.upper():
                    status.update(label="✅ Clinical Audit Passed!", state="complete")
                    final_report = full_response
                else:
                    status.update(label="⚠️ Refinement Needed", state="error")
                    st.warning(f"Auditor Feedback: {feedback}")
                    # Trigger Refinement
                    refine_query = f"The previous version had these errors: {feedback}. Rewrite it correctly: {raw_text}"
                    final_report = llm.invoke(refine_query).content
                    st.markdown("### 🔄 Refined Version")
                    st.markdown(final_report)

            # 2. Results & Export
            new_grade = textstat.flesch_kincaid_grade(final_report)
            st.success(f"New Grade Level: {new_grade}")
            
            # Export to PDF
            pdf_filename = "simplified_medical_report.pdf"
            save_as_pdf(final_report, pdf_filename)
            
            with open(pdf_filename, "rb") as f:
                st.download_button(
                    label="📥 Download Simplified PDF",
                    data=f,
                    file_name=pdf_filename,
                    mime="application/pdf"
                )

# Cleanup
if os.path.exists("temp_upload.pdf"):
    os.remove("temp_upload.pdf")
```

## engine.py

```python
import os
from langchain_ollama import ChatOllama
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser

# 1. Configuration
INPUT_DIR = "data/raw_reports"
OUTPUT_DIR = "data/simplified_reports"
os.makedirs(OUTPUT_DIR, exist_ok=True)

# Initialize Local LLM (Llama 3.2 or similar)
llm = ChatOllama(model="llama3.2:3b", temperature=0.1,base_url="http://localhost:11434")

# 2. Prompt 1: The Simplifier
simplifier_system = """
You are a Medical Health Literacy Expert. 
Task: Simplify the provided medical report for a patient with a 6th-grade reading level.
Rules:
- Replace jargon with simple explanations in parentheses.
- Use bullet points for 'Key Findings'.
- If a result is 'Normal' or 'Unremarkable', tell the patient 'This is a normal/good result'.
- DO NOT remove any actual diagnoses or clinical findings.
"""
simplifier_prompt = ChatPromptTemplate.from_messages([
    ("system", simplifier_system),
    ("user", "Simplify this report:\n\n{report_text}")
])

# 3. Prompt 2: The Auditor (The 'Judge')

auditor_system = """
CRITICAL MEDICAL AUDIT TASK.
Compare the ORIGINAL clinical text with the SIMPLIFIED version.
You must fail the report (Mark as UNSAFE) if:
1. 'No evidence of X' was simplified to 'X was found'.
2. A specific measurement (e.g., '2cm') was deleted.
3. You detect any 'Hallucinated' advice not in the original (e.g., suggesting a diet).

If perfect, reply only: 'VERIFIED: SAFE'.
If any error exists, describe it precisely so the simplifier can fix it.
"""

auditor_prompt = ChatPromptTemplate.from_messages([
    ("system", auditor_system),
    ("user", "ORIGINAL:\n{original}\n\nSIMPLIFIED:\n{simplified}")
])

# 4. Build the Chains
simplify_chain = simplifier_prompt | llm | StrOutputParser()
audit_chain = auditor_prompt | llm | StrOutputParser()

def process_all_reports():
    files = [f for f in os.listdir(INPUT_DIR) if f.endswith('.txt')]
    
    for file_name in files:
        print(f"🔄 Processing {file_name}...")
        
        # Read Original
        with open(os.path.join(INPUT_DIR, file_name), 'r', encoding='utf-8') as f:
            original_content = f.read()
        
        # Step A: Simplify
        simplified_content = simplify_chain.invoke({"report_text": original_content})
        
        # Step B: Audit (Verification)
        audit_results = audit_chain.invoke({
            "original": original_content, 
            "simplified": simplified_content
        })
        
        # Step C: Save Combined Result
        output_path = os.path.join(OUTPUT_DIR, f"simplified_{file_name}")
        with open(output_path, 'w', encoding='utf-8') as f:
            f.write("=== SIMPLIFIED REPORT ===\n")
            f.write(simplified_content)
            f.write("\n\n=== AUDIT LOG ===\n")
            f.write(audit_results)
        
        print(f"✅ Saved to {output_path}")
        
def refined_simplify(raw_report):
    # Pass 1: Initial Simplification
    simple_v1 = simplify_chain.invoke({"report_text": raw_report})
    
    # Pass 2: Audit
    audit_feedback = audit_chain.invoke({
        "original": raw_report, 
        "simplified": simple_v1
    })
    
    # If Auditor finds an issue, do a Pass 3 (Refinement)
    if "SAFE" not in audit_feedback.upper():
        refine_prompt = f"""
        The previous simplification had errors: {audit_feedback}
        Please rewrite the simplified report, fixing these errors while keeping it simple.
        Original: {raw_report}
        """
        final_output = llm.invoke(refine_prompt).content
        return final_output, "Refined"
    
    return simple_v1, "Verified Safe"

def stream_simplify(raw_report):
    # For a demo, streaming the first pass is most effective
    # We use .stream() instead of .invoke()
    return llm.stream(f"Simplify this for a 6th grader: {raw_report}")

if __name__ == "__main__":
    process_all_reports()
```

## pdf_utils.py

```python
import fitz  # PyMuPDF
import pytesseract
from PIL import Image
import io
from fpdf import FPDF

def extract_text_from_pdf(pdf_path):
    doc = fitz.open(pdf_path)
    full_text = ""

    for page in doc:
        # 1. Try direct text extraction (Digital PDF)
        text = page.get_text().strip()
        
        # 2. If no text (Scanned PDF), use OCR
        if len(text) < 50: 
            pix = page.get_pixmap()
            img = Image.open(io.BytesIO(pix.tobytes()))
            text = pytesseract.image_to_string(img)
        
        full_text += text + "\n"
    
    # 3. Basic Noise Cleaning (Regex or Simple Logic)
    # Remove common hospital header keywords or page numbers
    cleaned_lines = [line for line in full_text.split('\n') 
                     if not any(word in line.upper() for word in ["PAGE", "HOSPITAL", "DATE:", "LOGO"])]
    
    return "\n".join(cleaned_lines)

def save_as_pdf(simplified_text, output_filename):
    # Use FPDF2 which handles UTF-8 much better
    pdf = FPDF()
    pdf.add_page()
    
    # Use a standard font that usually handles basic Unicode symbols
    # or just use 'helvetica' which is standard in fpdf2
    pdf.set_font("helvetica", size=12)
    
    # Clean the text: Replace the fancy bullet \u2022 with a standard hyphen
    # if the font still struggles, but fpdf2 + helvetica is usually safe.
    safe_text = simplified_text.replace('\u2022', '-') 
    
    # multi_cell with wrap
    pdf.multi_cell(0, 10, txt=safe_text)
    
    pdf.output(output_filename)
```

## evaluate.py

```python
import textstat
import os

def calculate_improvement(original_path, simplified_path):
    with open(original_path, 'r') as f:
        orig = f.read()
    with open(simplified_path, 'r') as f:
        # We only want the simplified part, not the audit log
        simp = f.read().split("=== AUDIT LOG ===")[0]

    orig_grade = textstat.flesch_kincaid_grade(orig)
    simp_grade = textstat.flesch_kincaid_grade(simp)
    
    return orig_grade, simp_grade

# Example test
# print(f"Original Grade: {orig_grade} -> Simplified: {simp_grade}")
```

## evaluate_original.py

```python
import textstat

# Sample from a real radiology report
original_report = "Findings: Subsegmental atelectasis in the lung bases. No evidence of pneumothorax."

# Calculate 'Complexity'
grade = textstat.flesch_kincaid_grade(original_report)
ease = textstat.flesch_reading_ease(original_report)

print(f"Original Grade Level: {grade}") # Goal: Drop this from 14+ to 8.0
print(f"Reading Ease: {ease}") # Higher is easier
```

## prepare_data.py

```python
import pandas as pd
import os

# 1. Setup paths
csv_path = 'data/mtsamples.csv'
output_dir = 'data/raw_reports'

# Create output folder if it doesn't exist
os.makedirs(output_dir, exist_ok=True)

def prepare_kaggle_data():
    # 2. Load the dataset
    print(f"Loading {csv_path}...")
    df = pd.read_csv(csv_path)

    # 3. Filter for Radiology (Best for this project)
    # We clean the column names just in case there are spaces
    df.columns = df.columns.str.strip()
    
    # Selecting the 'transcription' column for Radiology specialty
    radiology_df = df[df['medical_specialty'].str.contains('Radiology', case=False, na=False)]
    
    print(f"Found {len(radiology_df)} radiology reports.")

    # 4. Save the first 10 reports as individual text files
    # We drop any rows where the transcription is missing
    radiology_df = radiology_df.dropna(subset=['transcription'])
    
    count = 0
    for index, row in radiology_df.head(10).iterrows():
        file_name = f"report_{count}.txt"
        file_path = os.path.join(output_dir, file_name)
        
        with open(file_path, 'w', encoding='utf-8') as f:
            f.write(row['transcription'])
        
        count += 1
        print(f"Saved: {file_name}")

    print("\n Phase 1 Data Prep Complete!")

if __name__ == "__main__":
    prepare_kaggle_data()
```