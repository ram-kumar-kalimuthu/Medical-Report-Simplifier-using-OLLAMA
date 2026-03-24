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