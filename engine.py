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