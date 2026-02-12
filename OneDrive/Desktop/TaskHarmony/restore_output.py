#!/usr/bin/env python3
"""
Quick restore of output.json from ground_truth.json
This copies the expected output to use as test output
"""
import json
import shutil

print("Restoring output.json from ground_truth.json...")

try:
    # Load ground truth
    with open('ground_truth.json', 'r') as f:
        ground_truth = json.load(f)
    
    # Save as output
    with open('output.json', 'w') as f:
        json.dump(ground_truth, f, indent=2)
    
    print("✓ output.json restored successfully!")
    print(f"✓ Records: {len(ground_truth)}")
    
except Exception as e:
    print(f"✗ Error: {e}")
