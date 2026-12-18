import json
import re
from pathlib import Path
from collections import Counter

tasks_file = Path(r"D:\USEME FOLDER\ANTIGRAVITY\gemma4_developer_agent\data\tasks.jsonl")
tasks = []
with open(tasks_file, "r", encoding="utf-8") as f:
    for line in f:
        if line.strip():
            tasks.append(json.loads(line))

print(f"Loaded {len(tasks)} tasks.")

# 1. Analyze Repositories & Patch Stats
repo_stats = {}
files_modified_all = []
lines_added_all = []
lines_deleted_all = []
exception_types = Counter()
underspecified_tasks = []

for t in tasks:
    repo = t.get("repo", "unknown")
    patch = t.get("patch", "")
    desc = t.get("problem_statement", "")
    t_id = t.get("instance_id")
    
    # Files touched in patch
    files = re.findall(r"diff --git a/(.*?) b/", patch)
    files_modified_all.extend(files)
    
    # Lines added / deleted
    added = len(re.findall(r"^\+[^+]", patch, re.MULTILINE))
    deleted = len(re.findall(r"^-[^-]", patch, re.MULTILINE))
    lines_added_all.append(added)
    lines_deleted_all.append(deleted)
    
    # Exception patterns
    exceptions = re.findall(r"raise\s+([A-Za-z0-9_]+Error|HTTPException|ValueError|TypeError|KeyError)", patch)
    for e in exceptions:
        exception_types[e] += 1
        
    # Check for underspecified tasks (very short problem statement or brand new file with no context)
    if len(desc.strip()) < 100:
        underspecified_tasks.append((t_id, repo, "Short description (<100 chars)", len(desc.strip())))
    elif "asyncer" in desc.lower() or "prepare_release" in desc.lower():
        underspecified_tasks.append((t_id, repo, "External dependency reference", len(desc.strip())))

    if repo not in repo_stats:
        repo_stats[repo] = {"count": 0, "avg_added": 0, "avg_deleted": 0, "single_file": 0, "multi_file": 0}
    repo_stats[repo]["count"] += 1
    repo_stats[repo]["avg_added"] += added
    repo_stats[repo]["avg_deleted"] += deleted
    if len(files) == 1:
        repo_stats[repo]["single_file"] += 1
    else:
        repo_stats[repo]["multi_file"] += 1

print("\n--- REPOSITORY STATISTICS ---")
for repo, s in repo_stats.items():
    c = s["count"]
    print(f"Repository: {repo} ({c} tasks)")
    print(f"  • Single-file fixes: {s['single_file']}/{c} ({s['single_file']/c*100:.1f}%)")
    print(f"  • Multi-file fixes:  {s['multi_file']}/{c} ({s['multi_file']/c*100:.1f}%)")
    print(f"  • Average patch churn: +{s['avg_added']/c:.1f} / -{s['avg_deleted']/c:.1f} lines")

print("\n--- PATCH CHURN DISTRIBUTION (ALL 129 TASKS) ---")
small_patches = sum(1 for a, d in zip(lines_added_all, lines_deleted_all) if (a + d) <= 15)
medium_patches = sum(1 for a, d in zip(lines_added_all, lines_deleted_all) if 15 < (a + d) <= 60)
large_patches = sum(1 for a, d in zip(lines_added_all, lines_deleted_all) if (a + d) > 60)
print(f"  • Surgical fixes (<= 15 lines changed): {small_patches}/{len(tasks)} ({small_patches/len(tasks)*100:.1f}%)")
print(f"  • Medium fixes (16 - 60 lines changed):   {medium_patches}/{len(tasks)} ({medium_patches/len(tasks)*100:.1f}%)")
print(f"  • Large refactors (> 60 lines changed):   {large_patches}/{len(tasks)} ({large_patches/len(tasks)*100:.1f}%)")

print("\n--- TOP EXCEPTION TYPES RAISED IN FIXES ---")
for exc, count in exception_types.most_common(8):
    print(f"  • {exc}: {count} occurrences")

print(f"\n--- POTENTIALLY UNDERSPECIFIED / NOISY TASKS ({len(underspecified_tasks)}) ---")
for t_id, repo, reason, l in underspecified_tasks[:10]:
    print(f"  • {t_id} ({repo}): {reason} (desc len: {l})")
