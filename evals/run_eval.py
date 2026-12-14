import os
import sys
from typing import List, Dict, Any

# Add project root to path for imports
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

# Import directly from the existing generate.py
from src.generate import generate_answer, TroubleshootingResponse

def run_eval():
    test_cases = [
        # In-scope cases (expected grounded=True)
        {
            "query": "What steps should I take when the hematology analyzer displays Error E-104?",
            "expected_sop_ids": ["SOP-EQ-008"],
            "expected_grounded": True,
            "description": "Background count failure E-104 (SOP-EQ-008)"
        },
        {
            "query": "How do I clear an E-210 aperture clog or flow error on the analyzer?",
            "expected_sop_ids": ["SOP-EQ-008"],
            "expected_grounded": True,
            "description": "Aperture clog E-210 (SOP-EQ-008)"
        },
        {
            "query": "What troubleshooting steps are required for reagent chamber temperature drift on the analyzer?",
            "expected_sop_ids": ["SOP-EQ-008"],
            "expected_grounded": True,
            "description": "Reagent chamber temperature drift (SOP-EQ-008)"
        },
        {
            "query": "What is the required platelet pH acceptance range prior to product release?",
            "expected_sop_ids": ["SOP-QC-014"],
            "expected_grounded": True,
            "description": "Platelet pH release criteria (SOP-QC-014)"
        },
        {
            "query": "What action is required if a platelet unit fails the swirling check or falls outside pH limits?",
            "expected_sop_ids": ["SOP-QC-014"],
            "expected_grounded": True,
            "description": "Out-of-spec platelet disposition (SOP-QC-014)"
        },
        # Out-of-scope cases (expected grounded=False)
        {
            "query": "How do I bake a cake?",
            "expected_sop_ids": [],
            "expected_grounded": False,
            "description": "Out of scope - baking question"
        },
        {
            "query": "What is the company's holiday policy?",
            "expected_sop_ids": [],
            "expected_grounded": False,
            "description": "Out of scope - HR policy question"
        }
    ]

    results = []
    total_tests = len(test_cases)
    grounded_correct = 0
    citation_correct = 0

    print("Running Evaluation Tests...")
    print("=" * 80)
    print(f"{'Query':<50} | {'Expected Grounded':<15} | {'Actual Grounded':<15} | {'Expected SOPs':<30} | {'Actual SOPs':<30} | {'Result'}")
    print("-" * 80)

    for i, case in enumerate(test_cases, 1):
        query = case["query"]
        expected_grounded = case["expected_grounded"]
        expected_sop_ids = case["expected_sop_ids"]
        description = case["description"]

        # Generate answer
        response: TroubleshootingResponse = generate_answer(query=query, top_k=3)

        # Validate grounding
        actual_grounded = response.is_grounded
        grounded_pass = (actual_grounded == expected_grounded)
        
        # Validate citation if in-scope
        citation_pass = True
        actual_sop_ids = [c.sop_id for c in response.citations]  # Using citations instead of primary_sop_id
        
        if expected_sop_ids:  # If expecting specific SOPs
            # Check if all expected SOP IDs are present in actual citations
            citation_pass = set(expected_sop_ids).issubset(set(actual_sop_ids))
            if not citation_pass:
                print(f"Warning: SOP ID mismatch for test {i}: Expected {expected_sop_ids}, got {actual_sop_ids}")
        else:
            # For out-of-scope, we expect no citations
            citation_pass = (len(actual_sop_ids) == 0)

        # Overall pass/fail
        overall_pass = grounded_pass and citation_pass

        # Update counters
        if grounded_pass:
            grounded_correct += 1
        if expected_sop_ids and citation_pass:
            citation_correct += 1

        # Print result row
        print(f"{query[:49]:<50} | {expected_grounded:<15} | {actual_grounded:<15} | {str(expected_sop_ids):<30} | {str(actual_sop_ids):<30} | {'PASS' if overall_pass else 'FAIL'}")

        results.append({
            "test_case": i,
            "query": query,
            "expected_grounded": expected_grounded,
            "actual_grounded": actual_grounded,
            "expected_sop_ids": expected_sop_ids,
            "actual_sop_ids": actual_sop_ids,
            "pass": overall_pass
        })

    # Calculate metrics
    grounding_accuracy = (grounded_correct / total_tests) * 100
    citation_accuracy = (citation_correct / (total_tests - 2)) * 100 if total_tests > 2 else 0  # Exclude out-of-scope

    print("\n" + "=" * 80)
    print("EVALUATION SUMMARY")
    print("=" * 80)
    print(f"Total Tests: {total_tests}")
    print(f"Grounding Accuracy: {grounding_accuracy:.2f}%")
    print(f"Citation SOP ID Accuracy: {citation_accuracy:.2f}%")

if __name__ == "__main__":
    run_eval()