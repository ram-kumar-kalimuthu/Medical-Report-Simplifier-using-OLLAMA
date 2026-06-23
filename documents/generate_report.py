import zipfile
import xml.etree.ElementTree as ET
from pathlib import Path


NS = {"w": "http://schemas.openxmlformats.org/wordprocessingml/2006/main"}
ET.register_namespace("w", NS["w"])


def paragraph_text(paragraph):
    return "".join(node.text or "" for node in paragraph.findall('.//w:t', NS))


def set_paragraph_text(paragraph, text):
    text_nodes = paragraph.findall('.//w:t', NS)
    if not text_nodes:
        run = ET.SubElement(paragraph, f'{{{NS["w"]}}}r')
        text_node = ET.SubElement(run, f'{{{NS["w"]}}}t')
        text_node.text = text
        return

    text_nodes[0].text = text
    for extra in text_nodes[1:]:
        extra.text = ""


def find_paragraph_index(paragraphs, target):
    target = target.strip()
    for index, paragraph in enumerate(paragraphs):
        if paragraph_text(paragraph).strip() == target:
            return index
    raise ValueError(f'Heading not found: {target}')


def content_indices(paragraphs, start_heading, end_heading):
    start_index = find_paragraph_index(paragraphs, start_heading)
    end_index = find_paragraph_index(paragraphs, end_heading)
    if end_index <= start_index:
        raise ValueError(f'Invalid section range: {start_heading} -> {end_heading}')
    return list(range(start_index + 1, end_index))


def fill_section(paragraphs, start_heading, end_heading, lines):
    indices = content_indices(paragraphs, start_heading, end_heading)
    if len(lines) > len(indices):
        raise ValueError(f'Not enough paragraphs available for {start_heading}')
    for index, line in zip(indices, lines):
        set_paragraph_text(paragraphs[index], line)
    for index in indices[len(lines):]:
        set_paragraph_text(paragraphs[index], "")


def fill_tail(paragraphs, start_heading, lines):
    start_index = find_paragraph_index(paragraphs, start_heading)
    indices = list(range(start_index + 1, len(paragraphs)))
    if len(lines) > len(indices):
        raise ValueError('Not enough paragraphs available for appendix')
    for index, line in zip(indices, lines):
        set_paragraph_text(paragraphs[index], line)
    for index in indices[len(lines):]:
        set_paragraph_text(paragraphs[index], "")


def main():
    root = Path(r"d:\NLP Project\Medical_Report_Simplifier")
    template_path = root / "NLP-Report-Template.docx"
    output_path = root / "Medical_Report_Simplifier_Project_Report.docx"

    with zipfile.ZipFile(template_path, "r") as source_zip:
        document_xml = source_zip.read("word/document.xml")
        root_xml = ET.fromstring(document_xml)
        paragraphs = root_xml.findall('.//w:body/w:p', NS)

        certificate_index = find_paragraph_index(
            paragraphs,
            'Certified that this Report titled “Topic modelling of news articles using NLP” is the bonafide work of',
        )
        set_paragraph_text(
            paragraphs[certificate_index],
            'Certified that this Report titled "Medical Report Simplifier using NLP and Local LLMs" is the bonafide work of',
        )

        fill_section(
            paragraphs,
            'ABSTRACT',
            'LIST OF FIGURES',
            [
                'Medical Report Simplifier is a patient-facing NLP application that rewrites dense medical reports into plain language while preserving the original clinical meaning, measurements, and diagnostic intent.',
                'The system accepts scanned PDFs and digital PDFs, extracts the text with PyMuPDF and OCR fallback, then uses a local Llama 3.2 model to generate a simpler explanation designed for a general audience.',
                'A verification stage compares the simplified result with the source report to catch missing findings, altered negations, or added advice that was not present in the original document.',
                'The workflow also measures reading difficulty with textstat and exports the final result as a PDF, giving patients a clearer, more usable version of their report without relying on cloud services.',
            ],
        )

        fill_section(
            paragraphs,
            'LIST OF FIGURES',
            'LIST OF ABBREVIATIONS',
            [
                'FIGURE NO. TITLE PAGE NO',
                'System Architecture 9',
                'PDF Extraction and OCR Pipeline 11',
                'Streamlit Upload Interface 20',
                'Simplification and Audit Flow 21',
                'Evaluation and Export Screen 22',
            ],
        )

        fill_section(
            paragraphs,
            'LIST OF ABBREVIATIONS',
            'CHAPTER 1 INTRODUCTION',
            [
                'NLP: Natural Language Processing used to simplify clinical wording, preserve meaning, and convert complex medical text into patient-friendly language.',
                'OCR: Optical Character Recognition used when reports are scanned images, allowing the system to read text that is not directly embedded in the PDF.',
                'LLM: Large Language Model used locally through Ollama to rewrite the report in simpler language while keeping the medical facts intact.',
                'PDF / UI: Portable Document Format for input and output, and User Interface for uploading the report, reviewing the simplification, and downloading the result.',
            ],
        )

        fill_section(
            paragraphs,
            'CHAPTER 1 INTRODUCTION',
            'CHAPTER 2 ',
            [
                'Medical reports are written for clinical precision, not for everyday readability, so many patients struggle to understand diagnoses, test results, medication notes, and radiology findings.',
                'This creates a communication gap between clinicians and patients, especially when the report contains abbreviations, numerical ranges, or phrases such as “no evidence of” or “mild to moderate,” which require careful interpretation.',
                'The project addresses this problem by using a local AI pipeline that simplifies the report into patient-friendly language while keeping the factual meaning stable and traceable to the original text.',
                'It supports both OCR-based extraction from scanned reports and direct extraction from digital PDFs, making it practical for common hospital document workflows.',
                'The overall goal is to improve health literacy, reduce confusion, and help users understand what the report means without removing the clinical detail they may later need to discuss with a doctor.',
            ],
        )

        fill_section(
            paragraphs,
            'LITERATURE REVIEW',
            'CHAPTER 3',
            [
                'Research on text simplification shows that people understand technical content better when jargon is replaced by short explanations and the structure is broken into smaller, clearer statements.',
                'In the medical domain, however, simplification is more difficult because changing a single word can reverse the meaning of a finding, such as turning “no fracture” into “fracture,” which would be clinically unsafe.',
                'Traditional readability scoring tools can estimate difficulty, but they do not generate a better explanation on their own and cannot verify whether a rewritten report still matches the source meaning.',
                'Recent LLM-based summarizers can produce fluent patient-friendly text, but they require guardrails, verification, and domain-specific prompts to avoid hallucinated advice or omitted clinical details.',
                'This project combines simplification and auditing to follow the pattern of safe medical text transformation found in current applied NLP research.',
            ],
        )

        fill_section(
            paragraphs,
            'PROBLEM DEFENITION',
            'CHAPTER 4',
            [
                'EXISTING SYSTEM',
                'Most existing approaches either expose the original medical report as-is or generate a generic summary that is not carefully tuned for patient comprehension, which leaves the user with either too much complexity or too much loss of meaning.',
                'DISADVANTAGES OF EXISTING SYSTEM',
                'They often require manual reading, do not explain medical terminology in simple terms, may ignore scanned documents, and usually do not check whether the simplified version accidentally changes the meaning of the original report.',
                'PROPOSED SYSTEM',
                'The proposed system loads the medical report, extracts the text, simplifies the language for a patient audience, verifies the simplified content against the original, and then exports the refined result as a shareable document.',
                'ADVANTAGES OF PROPOSED SYSTEM',
                'The workflow is faster than manual rewriting, works on both scanned and digital files, keeps the process local for better privacy, and adds an audit layer that reduces the risk of unsafe simplification.',
                'It also produces a readability score, which gives the user a measurable indication of how accessible the final report is compared with the source document.',
            ],
        )

        fill_section(
            paragraphs,
            'CHAPTER 4',
            'CHAPTER 5',
            [
                'FEASIBILITY STUDY',
                'Economic Feasibility: The system is built using open-source Python libraries and a local model workflow, which avoids recurring cloud inference charges and keeps the prototype inexpensive to run and demonstrate.',
                'Technical Feasibility: The project is technically practical because the stack already supports PDF reading, OCR, local inference, readability analysis, and PDF export, so each major function can be implemented with proven tools.',
                'Operational Feasibility: The application is simple enough for non-technical users to upload a report, view a simplified version, and download the result without needing to understand the backend workflow.',
                'Legal and Privacy Feasibility: Because the model can run locally, the project avoids sending sensitive medical text to an external service, which is an important benefit when handling personal health information.',
                'The project is therefore feasible as a student prototype and also relevant as a foundation for future patient education or clinical support tools.',
            ],
        )

        fill_section(
            paragraphs,
            'CHAPTER 5',
            'CHAPTER 6',
            [
                '5.1 HARDWARE REQUIREMENTS',
                'Processor: Intel Core i3 or equivalent for standard report processing tasks.',
                'RAM: 4 GB or more to support OCR, PDF handling, and local model invocation.',
                'Storage: At least 2 GB free disk space for the application, generated files, OCR buffers, and temporary PDFs.',
                'Display: Standard monitor with 720p or above resolution for comfortable review of extracted and simplified text.',
                '5.2 SOFTWARE REQUIREMENTS',
                'OS: Windows / macOS / Linux.',
                'Language: Python 3.9+.',
                'Libraries: Streamlit, PyMuPDF, pytesseract, FPDF, textstat, LangChain, and langchain_ollama.',
                'Model: Ollama running Llama 3.2 or a similar local chat model.',
                '5.3 SOFTWARE DESCRIPTION',
                'The software combines document extraction, OCR fallback, simplification, audit, readability scoring, and PDF export into one local workflow that can operate in an offline or semi-offline environment.',
                'This design makes the project suitable for demonstrations, controlled lab use, or future integration into a secure clinical information system.',
            ],
        )

        fill_section(
            paragraphs,
            'CHAPTER 6',
            'CHAPTER 7',
            [
                '6.1 SYSTEM ARCHITECTURE',
                'The architecture follows a pipeline pattern: the user uploads a report, the system extracts or OCRs the text, the simplifier rewrites the content in plain language, the auditor checks for safety, and the export module produces the final PDF.',
                '6.2 DATA FLOW DIAGRAM',
                '6.2.1 Context-Level (Level 0) DFD',
                'The external entity is the user, who provides a medical PDF and receives a simplified patient-friendly summary plus a downloadable output file.',
                '6.2.2 Level 1 DFD (Expanded View)',
                'The internal flow includes input acquisition, text cleaning, OCR fallback when needed, simplification by the local LLM, clinical audit, readability scoring, and PDF generation.',
                'Fig 6.1 System architecture diagram',
                'Fig 6.2 Data flow diagram',
                'The design keeps each stage isolated so that extraction, simplification, and validation can be improved independently without changing the rest of the application.',
            ],
        )

        fill_section(
            paragraphs,
            'CHAPTER 7',
            'CHAPTER 8',
            [
                'MODULES',
                'User Interface Module',
                'Input Acquisition Module',
                'Pre-processing and OCR Module',
                'Simplification Module',
                'Audit and Refinement Module',
                'Readability and Export Module',
                'MODULE DESCRIPTION',
                '7.2.1 User Interface Module: The Streamlit front end allows the user to upload a PDF, inspect the extracted report, trigger the simplification process, and download the final output.',
                '7.2.2 Input Acquisition Module: This module accepts digital PDFs and scanned PDFs, stores the uploaded file temporarily, and sends it to the extraction layer for processing.',
                '7.2.3 Pre-processing and OCR Module: The module extracts native text with PyMuPDF and uses pytesseract when the PDF has little embedded text or appears to be a scanned image.',
                '7.2.4 Simplification Module: The simplifier uses a local Llama 3.2 model through LangChain to rewrite the report in simpler language while keeping the medical findings intact.',
                '7.2.5 Audit and Refinement Module: The auditor compares the original and simplified versions to detect missing findings, altered negations, or hallucinated advice that was not in the source.',
                '7.2.6 Readability and Export Module: The system measures the reading grade with textstat and exports the final report to PDF for easy sharing and archival.',
                'This module structure mirrors the actual codebase, where extraction, simplification, verification, and export are separated into focused helper functions and application logic.',
            ],
        )

        fill_section(
            paragraphs,
            'CHAPTER 8',
            'CHAPTER 9',
            [
                '8.1 UNIT TESTING: The extraction, simplification, and export functions are tested independently to ensure that each module performs its own task correctly.',
                '8.2 INTEGRATION TESTING: The handoff between extraction, simplification, audit, and export is checked to confirm that information moves through the pipeline without corruption or loss.',
                '8.3 FUNCTIONAL TESTING: The application is verified with scanned and digital reports to confirm that the user can upload a file, generate a simplified version, and download the result.',
                '8.4 SYSTEM TESTING: The complete workflow is exercised end to end to ensure the final output is readable, stable, and consistent with the original report.',
                '8.5 WHITE BOX TESTING: Internal logic such as OCR fallback thresholds, audit rules, and readability scoring is reviewed for correctness and edge cases.',
                '8.6 BLACK BOX TESTING: The system is checked from the user point of view by observing inputs and outputs without depending on implementation details.',
            ],
        )

        fill_section(
            paragraphs,
            'CHAPTER 9',
            'APPENDIX',
            [
                'FUTURE ENHANCEMENT',
                'Future versions can add multilingual simplification, more precise control of medical terminology, structured output for lab values, and integration with hospital portals or secure patient systems.',
                'The system can also be extended to produce side-by-side comparisons between the original report and the simplified version so the patient can review the transformation more transparently.',
                'CONCLUSION',
                'The Medical Report Simplifier demonstrates how NLP, OCR, and a local language model can make clinical documents easier for patients to understand while keeping the original medical meaning intact.',
                'By combining simplification, verification, and export in one workflow, the project offers a practical prototype for patient education and a foundation for more advanced clinical document tools.',
            ],
        )

        fill_tail(
            paragraphs,
            'APPENDIX',
            [
                'A.1 SOURCE CODE',
                'app.py - Streamlit interface, PDF upload flow, verification loop, and downloadable output.',
                'engine.py - Batch simplification pipeline with auditing and refinement logic.',
                'pdf_utils.py - PDF text extraction, OCR fallback, and PDF export helpers.',
                'evaluate.py - Readability comparison between original and simplified reports.',
                'evaluate_original.py - Baseline readability check for sample clinical text.',
                'prepare_data.py - Dataset preparation and report file organization utilities.',
                'The appendix items correspond to the main implementation files used by the project and provide a quick map of the codebase for reviewers.',
            ],
        )

        updated_document = ET.tostring(root_xml, encoding='utf-8', xml_declaration=True)

    with zipfile.ZipFile(template_path, 'r') as source_zip, zipfile.ZipFile(output_path, 'w', compression=zipfile.ZIP_DEFLATED) as target_zip:
        for item in source_zip.infolist():
            if item.filename == 'word/document.xml':
                target_zip.writestr(item, updated_document)
            else:
                target_zip.writestr(item, source_zip.read(item.filename))


if __name__ == '__main__':
    main()