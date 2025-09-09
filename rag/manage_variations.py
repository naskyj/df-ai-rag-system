#!/usr/bin/env python3
"""
Utility script to manage and test forensics terminology variations for the enhanced RAG system.
This script helps you add new forensics terms and test how they work.
"""

import sys
import os
sys.path.append(os.path.join(os.path.dirname(__file__), '..', 'src'))

def print_forensics_terms():
    """Print all current forensics terminology"""
    print("=== DIGITAL FORENSICS TERMINOLOGY ===\n")
    
    print("Evidence Types:")
    evidence_types = [
        "digital evidence", "computer evidence", "mobile evidence", "network evidence",
        "volatile evidence", "non-volatile evidence", "live evidence", "dead evidence",
        "artifacts", "logs", "files", "metadata", "timestamps", "file system"
    ]
    for term in evidence_types:
        print(f"  - {term}")
    
    print("\nForensics Tools:")
    tools = [
        "EnCase", "FTK", "Autopsy", "Volatility", "Wireshark", "tcpdump",
        "Sleuth Kit", "X-Ways", "Cellebrite", "Oxygen", "Magnet AXIOM",
        "Belkasoft", "OSForensics", "Registry Explorer", "Plaso"
    ]
    for tool in tools:
        print(f"  - {tool}")
    
    print("\nAnalysis Types:")
    analysis_types = [
        "file system analysis", "memory analysis", "network analysis", "malware analysis",
        "timeline analysis", "artifact analysis", "registry analysis", "browser analysis",
        "email analysis", "social media analysis", "cloud forensics", "mobile forensics"
    ]
    for analysis in analysis_types:
        print(f"  - {analysis}")
    
    print("\nLegal Terms:")
    legal_terms = [
        "chain of custody", "admissibility", "authenticity", "integrity",
        "forensic imaging", "write blocker", "hash verification", "evidence preservation",
        "search warrant", "subpoena", "expert witness", "forensic report"
    ]
    for term in legal_terms:
        print(f"  - {term}")

def test_forensics_queries():
    """Test how forensics queries work"""
    print("=== TESTING FORENSICS QUERIES ===\n")
    
    test_queries = [
        "How do I analyze a Windows registry for evidence?",
        "What tools should I use for memory forensics?",
        "How do I preserve digital evidence?",
        "What is the chain of custody process?",
        "How do I analyze network traffic for intrusions?",
        "What artifacts can I find in browser history?",
        "How do I recover deleted files?",
        "What is timeline analysis in forensics?"
    ]
    
    for query in test_queries:
        print(f"Query: {query}")
        print(f"  Category: {'Technical' if any(word in query.lower() for word in ['analyze', 'tools', 'recover', 'artifacts']) else 'Legal/Procedural'}")
        print()

def add_new_forensics_term():
    """Interactive function to add a new forensics term"""
    print("=== ADDING NEW FORENSICS TERM ===\n")
    
    term_category = input("Enter term category (evidence/tool/analysis/legal): ").strip().lower()
    if term_category not in ['evidence', 'tool', 'analysis', 'legal']:
        print("Invalid category. Please use: evidence, tool, analysis, or legal")
        return
    
    term_name = input("Enter the forensics term: ").strip()
    if not term_name:
        print("Term name cannot be empty")
        return
    
    print(f"\nEnter variations for '{term_name}' (one per line, press Enter twice when done):")
    variations = []
    while True:
        variation = input("  Variation: ").strip()
        if not variation:
            break
        variations.append(variation)
    
    if variations:
        print(f"\nTo add this term, add the following to the forensics terminology system:")
        print(f"Category: {term_category}")
        print(f"Term: {term_name}")
        print(f"Variations: {', '.join(variations)}")
    else:
        print("No variations provided")

def main():
    """Main function"""
    if len(sys.argv) < 2:
        print("Usage: python manage_variations.py [command]")
        print("Commands:")
        print("  list     - Show all current forensics terminology")
        print("  test     - Test how forensics queries work")
        print("  add      - Add a new forensics term interactively")
        return
    
    command = sys.argv[1].lower()
    
    if command == "list":
        print_forensics_terms()
    elif command == "test":
        test_forensics_queries()
    elif command == "add":
        add_new_forensics_term()
    else:
        print(f"Unknown command: {command}")

if __name__ == "__main__":
    main()