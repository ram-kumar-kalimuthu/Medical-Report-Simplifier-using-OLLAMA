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