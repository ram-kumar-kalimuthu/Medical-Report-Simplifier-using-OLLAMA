import textstat

# Sample from a real radiology report
original_report = "Findings: Subsegmental atelectasis in the lung bases. No evidence of pneumothorax."

# Calculate 'Complexity'
grade = textstat.flesch_kincaid_grade(original_report)
ease = textstat.flesch_reading_ease(original_report)

print(f"Original Grade Level: {grade}") # Goal: Drop this from 14+ to 8.0
print(f"Reading Ease: {ease}") # Higher is easier