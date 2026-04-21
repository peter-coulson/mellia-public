"""Compile QA issues from agent outputs into a report."""

import os
import json
import re
from collections import defaultdict
from pathlib import Path

# Path to task outputs (override with QA_TASKS_DIR env var).
# Defaults to /tmp/mellia-qa-tasks — set to wherever your agent orchestrator
# writes its per-batch JSONL output files.
TASKS_DIR = Path(os.environ.get("QA_TASKS_DIR", "/tmp/mellia-qa-tasks"))

def extract_issues_from_output(content: str) -> list[dict]:
    """Extract JSON issue objects from agent output JSONL file."""
    issues = []

    # Parse each line as JSON
    for line in content.split('\n'):
        if not line.strip():
            continue
        try:
            obj = json.loads(line)
            # Look for assistant messages with content
            if obj.get('message', {}).get('role') == 'assistant':
                msg_content = obj.get('message', {}).get('content', [])
                if isinstance(msg_content, list):
                    for item in msg_content:
                        if item.get('type') == 'text':
                            text = item.get('text', '')
                            # Extract JSON issues from text
                            issues.extend(extract_json_issues_from_text(text))
        except json.JSONDecodeError:
            continue

    return issues


def extract_json_issues_from_text(text: str) -> list[dict]:
    """Extract JSON issue objects from text content."""
    issues = []
    # Match JSON objects that look like issues
    pattern = r'\{[^{}]*"id"\s*:\s*\d+[^{}]*"issue"\s*:\s*"[^"]+[^{}]*\}'
    matches = re.findall(pattern, text, re.DOTALL)

    for match in matches:
        try:
            # Clean up the match
            cleaned = match.replace('\n', ' ').replace('\\n', ' ')
            issue = json.loads(cleaned)
            if 'id' in issue and 'issue' in issue:
                issues.append(issue)
        except json.JSONDecodeError:
            # Try fixing common issues
            try:
                # Remove trailing commas
                fixed = re.sub(r',(\s*[}\]])', r'\1', cleaned)
                issue = json.loads(fixed)
                if 'id' in issue and 'issue' in issue:
                    issues.append(issue)
            except:
                continue

    return issues


def extract_batch_complete(content: str) -> tuple[str, int] | None:
    """Extract BATCH_COMPLETE line."""
    pattern = r'BATCH_COMPLETE:\s*(\w+_batch_\d+),\s*issues_found=(\d+)'
    match = re.search(pattern, content)
    if match:
        return match.group(1), int(match.group(2))
    return None


def main():
    all_issues = []
    batch_stats = defaultdict(lambda: {'batches': 0, 'issues': 0})

    # Read all task output files
    if not TASKS_DIR.exists():
        print(f"Tasks directory not found: {TASKS_DIR}")
        return

    output_files = list(TASKS_DIR.glob("*.output"))
    print(f"Found {len(output_files)} task output files")

    for output_file in output_files:
        try:
            content = output_file.read_text()

            # Extract issues
            issues = extract_issues_from_output(content)
            all_issues.extend(issues)

            # Extract batch stats
            batch_info = extract_batch_complete(content)
            if batch_info:
                batch_name, issue_count = batch_info
                lang = batch_name.split('_')[0]
                batch_stats[lang]['batches'] += 1
                batch_stats[lang]['issues'] += issue_count

        except Exception as e:
            print(f"Error processing {output_file}: {e}")

    # Categorize issues by type
    issues_by_type = defaultdict(list)
    issues_by_lang = defaultdict(list)

    for issue in all_issues:
        issue_type = issue.get('issue', 'unknown')
        issues_by_type[issue_type].append(issue)

        # Infer language from word patterns
        word = issue.get('word', '')
        if issue.get('language'):
            lang = issue['language']
        else:
            lang = 'unknown'
        issues_by_lang[lang].append(issue)

    # Generate report
    print("\n" + "="*60)
    print("QA ISSUES REPORT")
    print("="*60)

    print(f"\nTotal issues found: {len(all_issues)}")

    print("\n--- Issues by Type ---")
    for issue_type, issues in sorted(issues_by_type.items(), key=lambda x: -len(x[1])):
        print(f"  {issue_type}: {len(issues)}")

    print("\n--- Batch Stats by Language ---")
    for lang, stats in sorted(batch_stats.items()):
        print(f"  {lang.upper()}: {stats['batches']} batches, {stats['issues']} issues")

    # Save detailed issues to JSONL
    output_path = Path(__file__).parent.parent / "data" / "qa_issues_all.jsonl"
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with open(output_path, 'w') as f:
        for issue in all_issues:
            f.write(json.dumps(issue, ensure_ascii=False) + '\n')
    print(f"\nDetailed issues saved to: {output_path}")

    # Generate blocklist candidates
    blocklist_candidates = []
    for issue in all_issues:
        if issue.get('issue') in ['wrong_translation', 'Wrong translation', 'nonsense_content', 'Nonsense content']:
            word = issue.get('word', '')
            translation = issue.get('translation', '')
            if word and translation:
                blocklist_candidates.append({
                    'id': issue.get('id'),
                    'word': word,
                    'translation': translation.lower(),
                    'reason': issue.get('reason', '')
                })

    # Save blocklist candidates
    blocklist_path = Path(__file__).parent.parent / "data" / "blocklist_candidates.jsonl"
    blocklist_path.parent.mkdir(parents=True, exist_ok=True)
    with open(blocklist_path, 'w') as f:
        for candidate in blocklist_candidates:
            f.write(json.dumps(candidate, ensure_ascii=False) + '\n')
    print(f"Blocklist candidates saved to: {blocklist_path}")
    print(f"  Total blocklist candidates: {len(blocklist_candidates)}")


if __name__ == '__main__':
    main()
