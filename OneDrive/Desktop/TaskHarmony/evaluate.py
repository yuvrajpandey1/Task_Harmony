import json
import os
from typing import Any, Dict


class AccuracyEvaluator:
    
    EVALUATED_FIELDS = [
        "product_line",
        "origin_port_code",
        "origin_port_name",
        "destination_port_code",
        "destination_port_name",
        "incoterm",
        "cargo_weight_kg",
        "cargo_cbm",
        "is_dangerous"
    ]
    
    def __init__(self, ground_truth_file: str, output_file: str):
        self.ground_truth_file = ground_truth_file
        self.output_file = output_file
        
        with open(ground_truth_file, "r") as f:
            self.ground_truth = {item["id"]: item for item in json.load(f)}
        
        with open(output_file, "r") as f:
            self.outputs = {item["id"]: item for item in json.load(f)}
    
    @staticmethod
    def compare_values(expected: Any, actual: Any, field: str) -> bool:
        
        # Handle null comparisons
        if expected is None and actual is None:
            return True
        if expected is None or actual is None:
            return False
        
        # String comparisons: case-insensitive, whitespace trimmed
        if field in ["product_line", "origin_port_code", "origin_port_name",
                     "destination_port_code", "destination_port_name", "incoterm"]:
            if isinstance(expected, str) and isinstance(actual, str):
                return expected.strip().lower() == actual.strip().lower()
            return False
        
        # Boolean comparisons
        if field == "is_dangerous":
            return bool(expected) == bool(actual)
        
        # Float comparisons: exact match after rounding to 2 decimals
        if field in ["cargo_weight_kg", "cargo_cbm"]:
            try:
                exp_val = round(float(expected), 2) if expected is not None else None
                act_val = round(float(actual), 2) if actual is not None else None
                return exp_val == act_val
            except (ValueError, TypeError):
                return False
        
        return expected == actual
    
    def evaluate_email(self, email_id: str) -> Dict[str, Any]:
        if email_id not in self.ground_truth:
            return {"error": f"Email {email_id} not in ground truth"}
        
        if email_id not in self.outputs:
            return {"error": f"Email {email_id} not in outputs"}
        
        expected = self.ground_truth[email_id]
        actual = self.outputs[email_id]
        
        result = {
            "email_id": email_id,
            "field_results": {},
            "correct_fields": 0,
            "total_fields": len(self.EVALUATED_FIELDS)
        }
        
        for field in self.EVALUATED_FIELDS:
            exp_val = expected.get(field)
            act_val = actual.get(field)
            
            is_correct = self.compare_values(exp_val, act_val, field)
            result["field_results"][field] = {
                "expected": exp_val,
                "actual": act_val,
                "correct": is_correct
            }
            
            if is_correct:
                result["correct_fields"] += 1
        
        return result
    
    def evaluate_all(self) -> Dict[str, Any]:
        
        results = []
        for email_id in sorted(self.ground_truth.keys()):
            result = self.evaluate_email(email_id)
            if "error" not in result:
                results.append(result)
        
        # Calculate overall metrics
        total_correct_fields = sum(r["correct_fields"] for r in results)
        total_fields = sum(r["total_fields"] for r in results)
        overall_accuracy = (total_correct_fields / total_fields * 100) if total_fields > 0 else 0
        
        # Calculate per-field accuracy
        field_accuracy = {}
        for field in self.EVALUATED_FIELDS:
            correct = sum(
                1 for r in results
                if r["field_results"].get(field, {}).get("correct", False)
            )
            total = len(results)
            field_accuracy[field] = (correct / total * 100) if total > 0 else 0
        
        return {
            "email_results": results,
            "total_emails": len(results),
            "total_correct_fields": total_correct_fields,
            "total_fields": total_fields,
            "overall_accuracy_percent": overall_accuracy,
            "per_field_accuracy": field_accuracy
        }


def print_evaluation_report(evaluation: Dict[str, Any]):
    
    print("\n" + "="*80)
    print("EXTRACTION ACCURACY EVALUATION REPORT")
    print("="*80)
    
    print(f"\nTotal Emails Evaluated: {evaluation['total_emails']}")
    print(f"Total Fields Correct: {evaluation['total_correct_fields']} / {evaluation['total_fields']}")
    print(f"Overall Accuracy: {evaluation['overall_accuracy_percent']:.2f}%")
    
    print("\n" + "-"*80)
    print("PER-FIELD ACCURACY:")
    print("-"*80)
    
    for field in AccuracyEvaluator.EVALUATED_FIELDS:
        accuracy = evaluation["per_field_accuracy"].get(field, 0)
        print(f"  {field:<30} {accuracy:>6.2f}%")
    
    print("\n" + "-"*80)
    print("DETAILED EMAIL RESULTS:")
    print("-"*80)
    
    for result in evaluation["email_results"]:
        email_id = result["email_id"]
        correct = result["correct_fields"]
        total = result["total_fields"]
        accuracy = (correct / total * 100) if total > 0 else 0
        
        status = "[OK]" if accuracy == 100 else "[FAIL]"
        print(f"\n{status} {email_id}: {correct}/{total} fields ({accuracy:.0f}%)")
        
        # Show incorrect fields
        incorrect = [
            field for field, data in result["field_results"].items()
            if not data["correct"]
        ]
        
        if incorrect:
            for field in incorrect:
                data = result["field_results"][field]
                print(f"    {field}:")
                print(f"      Expected: {data['expected']}")
                print(f"      Actual:   {data['actual']}")
    
    print("\n" + "="*80)
    
    # Rating
    accuracy = evaluation["overall_accuracy_percent"]
    if accuracy >= 90:
        rating = "EXCEPTIONAL"
    elif accuracy >= 80:
        rating = "STRONG"
    elif accuracy >= 70:
        rating = "ACCEPTABLE"
    else:
        rating = "NEEDS IMPROVEMENT"
    
    print(f"Rating: {rating} ({accuracy:.2f}%)")
    print("="*80 + "\n")


def main():
    ground_truth_file = "ground_truth.json"
    output_file = "output.json"
    
    # Check files exist
    if not os.path.exists(ground_truth_file):
        print(f"Error: {ground_truth_file} not found")
        return
    
    if not os.path.exists(output_file):
        print(f"Error: {output_file} not found")
        return
    
    # Evaluate
    print("Evaluating extraction accuracy...")
    evaluator = AccuracyEvaluator(ground_truth_file, output_file)
    evaluation = evaluator.evaluate_all()
    
    # Print report
    print_evaluation_report(evaluation)
    
    # Save detailed report
    report_file = "evaluation_report.json"
    with open(report_file, "w") as f:
        json.dump(evaluation, f, indent=2)
    print(f"Detailed report saved to {report_file}")


if __name__ == "__main__":
    main()
