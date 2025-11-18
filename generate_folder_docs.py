#!/usr/bin/env python3
"""
Generate folder-level documentation (index.md, doc.md, sub.md) for all directories
"""

import os
import json
from pathlib import Path
from datetime import datetime
from collections import defaultdict
import re

def get_all_directories():
    """Get all unique directories in the repo (excluding .git and docs)"""
    dirs = set()
    for root, subdirs, files in os.walk('.'):
        subdirs[:] = [d for d in subdirs if d not in {'.git', 'docs'}]
        rel_root = os.path.relpath(root, '.')
        if rel_root == '.':
            dirs.add('')  # Root directory
        else:
            dirs.add(rel_root)
    return sorted(dirs)

def get_folder_purpose(folder_path):
    """Determine the purpose of a folder based on its name and location"""
    folder_name = os.path.basename(folder_path) if folder_path else 'root'

    purposes = {
        'src': 'Source code directory',
        'tests': 'Test files and test suites',
        'examples': 'Example code and demonstrations',
        'docs': 'Documentation files',
        '.github': 'GitHub configuration and workflows',
        'bin': 'Executable scripts and binaries',
        'lib': 'Library files',
        'resources': 'Resource files',
        'types': 'Type definitions',
        'utils': 'Utility functions and helpers',
        '_internal': 'Internal implementation details',
        'pagination': 'Pagination utilities',
        'resources': 'API resource definitions'
    }

    # Check exact match
    if folder_name in purposes:
        return purposes[folder_name]

    # Check partial matches
    if 'test' in folder_name.lower():
        return 'Testing infrastructure'
    elif 'example' in folder_name.lower():
        return 'Example code'
    elif 'util' in folder_name.lower():
        return 'Utility functions'
    elif 'config' in folder_name.lower():
        return 'Configuration files'
    elif 'type' in folder_name.lower():
        return 'Type definitions and schemas'

    # Check path components
    if 'openai' in folder_path:
        return 'OpenAI SDK component'

    return 'Project component'

def get_files_in_folder(folder_path):
    """Get all files directly in a folder (not subdirectories)"""
    if folder_path == '':
        search_path = '.'
    else:
        search_path = folder_path

    try:
        entries = os.listdir(search_path)
        files = []
        subdirs = []

        for entry in sorted(entries):
            full_path = os.path.join(search_path, entry)
            if os.path.isfile(full_path):
                files.append(entry)
            elif os.path.isdir(full_path) and entry not in {'.git', 'docs'}:
                subdirs.append(entry)

        return files, subdirs
    except Exception as e:
        return [], []

def create_folder_index(folder_path):
    """Create index.md for a folder"""
    folder_name = os.path.basename(folder_path) if folder_path else 'Repository Root'
    files, subdirs = get_files_in_folder(folder_path)

    content = f"""# Index: {folder_name}

**Path**: `{folder_path if folder_path else '.'}`

---

## Overview

This directory contains {len(files)} file(s) and {len(subdirs)} subdirectory(ies).

"""

    if subdirs:
        content += """---

## Subdirectories

"""
        for subdir in subdirs:
            content += f"- [{subdir}](./{subdir}/index.md)\n"
        content += "\n"

    if files:
        content += """---

## Files

| File | Documentation |
|------|---------------|
"""
        for filename in files:
            safe_name = filename.replace('.', '_').replace('/', '_')
            docs_link = f"./{safe_name}_docs.md"
            content += f"| `{filename}` | [View Docs]({docs_link}) |\n"
        content += "\n"

    content += f"""---

## Navigation

- [Folder Documentation](./doc.md) - Detailed information about this folder
- [Keyword Index](./sub.md) - All keywords from files in this folder

---

*Generated on {datetime.now().isoformat()}*
"""

    return content

def create_folder_doc(folder_path):
    """Create doc.md with narrative context for a folder"""
    folder_name = os.path.basename(folder_path) if folder_path else 'Repository Root'
    purpose = get_folder_purpose(folder_path)
    files, subdirs = get_files_in_folder(folder_path)

    content = f"""# Folder Documentation: {folder_name}

## Location

**Path**: `{folder_path if folder_path else '.'}`

---

## Purpose

{purpose}

"""

    # Add context based on folder type
    if folder_path == '':
        content += """---

## Repository Root

This is the root directory of the OpenAI Python SDK repository. It contains the main project configuration files, documentation, and entry points to the codebase.

### Key Components

"""
        if 'README.md' in files:
            content += "- **README.md**: Main project documentation\n"
        if 'setup.py' in files or 'pyproject.toml' in files:
            content += "- **Package Configuration**: Setup and build configuration\n"
        if 'LICENSE' in files:
            content += "- **LICENSE**: Project license information\n"
        content += "\n"

    elif 'src' in folder_path:
        content += """---

## Source Code

This directory contains source code for the OpenAI Python SDK.

"""
    elif 'test' in folder_path.lower():
        content += """---

## Testing

This directory contains test files and testing infrastructure.

"""
    elif 'example' in folder_path.lower():
        content += """---

## Examples

This directory contains example code demonstrating how to use the SDK.

"""

    content += """---

## Contents Summary

"""

    if subdirs:
        content += f"### Subdirectories ({len(subdirs)})\n\n"
        for subdir in subdirs[:20]:  # Limit to first 20
            content += f"- `{subdir}/`\n"
        if len(subdirs) > 20:
            content += f"\n*...and {len(subdirs) - 20} more*\n"
        content += "\n"

    if files:
        content += f"### Files ({len(files)})\n\n"

        # Group files by extension
        by_ext = defaultdict(list)
        for f in files:
            ext = Path(f).suffix or 'no-extension'
            by_ext[ext].append(f)

        for ext in sorted(by_ext.keys()):
            file_list = by_ext[ext]
            content += f"**{ext} files** ({len(file_list)}):\n"
            for f in file_list[:15]:  # Limit per extension
                content += f"- {f}\n"
            if len(file_list) > 15:
                content += f"*...and {len(file_list) - 15} more*\n"
            content += "\n"

    content += f"""---

## Relationships

"""

    # Determine parent folder
    if folder_path:
        parent = os.path.dirname(folder_path)
        if parent:
            content += f"- **Parent Directory**: [{parent}](../{os.path.basename(parent)}/doc.md)\n"
        else:
            content += f"- **Parent Directory**: [Repository Root](../doc.md)\n"
    else:
        content += "- This is the repository root\n"

    # Related folders
    if 'types' in folder_path and 'src/openai' in folder_path:
        content += "- **Related**: Part of the OpenAI SDK type system\n"
    elif 'resources' in folder_path and 'src/openai' in folder_path:
        content += "- **Related**: Part of the OpenAI SDK resource layer\n"

    content += f"""

---

*Generated by Repo Book Generator v1.0.0 on {datetime.now().isoformat()}*
"""

    return content

def load_keywords_from_folder(folder_path, docs_path):
    """Load and merge all keywords from _kw.md files in a folder"""
    keywords_by_letter = defaultdict(list)

    if folder_path == '':
        search_in_docs = docs_path
    else:
        search_in_docs = os.path.join(docs_path, folder_path)

    if not os.path.exists(search_in_docs):
        return keywords_by_letter

    # Find all _kw.md files
    for filename in os.listdir(search_in_docs):
        if filename.endswith('_kw.md'):
            kw_file = os.path.join(search_in_docs, filename)
            try:
                with open(kw_file, 'r', encoding='utf-8') as f:
                    content = f.read()

                # Extract keywords using regex
                # Looking for patterns like: - **keyword**
                keywords = re.findall(r'-\s+\*\*(\w+)\*\*', content)

                for kw in keywords:
                    first_letter = kw[0].upper() if kw else 'Z'
                    keywords_by_letter[first_letter].append({
                        'keyword': kw,
                        'source_file': filename.replace('_kw.md', '')
                    })
            except Exception as e:
                pass

    return keywords_by_letter

def create_folder_sub(folder_path, docs_path='docs'):
    """Create sub.md with merged keywords from all files in folder"""
    folder_name = os.path.basename(folder_path) if folder_path else 'Repository Root'
    keywords_by_letter = load_keywords_from_folder(folder_path, docs_path)

    content = f"""# Keyword Index: {folder_name}

**Path**: `{folder_path if folder_path else '.'}`

---

## All Keywords from This Folder

This index aggregates keywords from all files in this directory.

"""

    if not keywords_by_letter:
        content += "\n*No keywords found in this folder.*\n"
    else:
        total_keywords = sum(len(v) for v in keywords_by_letter.values())
        content += f"\n**Total Keywords**: {total_keywords}\n\n---\n\n"

        for letter in sorted(keywords_by_letter.keys()):
            content += f"## {letter}\n\n"

            # Deduplicate keywords with same name
            kw_dict = {}
            for item in keywords_by_letter[letter]:
                kw = item['keyword']
                if kw not in kw_dict:
                    kw_dict[kw] = []
                kw_dict[kw].append(item['source_file'])

            for kw in sorted(kw_dict.keys()):
                sources = kw_dict[kw]
                content += f"### {kw}\n\n"
                content += f"Found in {len(sources)} file(s):\n"
                for src in sources[:10]:  # Limit sources
                    content += f"- `{src}`\n"
                if len(sources) > 10:
                    content += f"- *...and {len(sources) - 10} more*\n"
                content += "\n"

    content += f"""---

*Generated by Repo Book Generator v1.0.0 on {datetime.now().isoformat()}*
"""

    return content

def main():
    base_path = '/home/user/openai-python'
    docs_path = os.path.join(base_path, 'docs')
    os.chdir(base_path)

    # Get all directories
    directories = get_all_directories()

    print(f"Processing {len(directories)} directories...")

    for i, folder_path in enumerate(directories, 1):
        try:
            # Determine output directory in docs
            if folder_path == '':
                output_dir = docs_path
            else:
                output_dir = os.path.join(docs_path, folder_path)

            os.makedirs(output_dir, exist_ok=True)

            # Create index.md
            index_content = create_folder_index(folder_path)
            with open(os.path.join(output_dir, 'index.md'), 'w', encoding='utf-8') as f:
                f.write(index_content)

            # Create doc.md
            doc_content = create_folder_doc(folder_path)
            with open(os.path.join(output_dir, 'doc.md'), 'w', encoding='utf-8') as f:
                f.write(doc_content)

            # Create sub.md
            sub_content = create_folder_sub(folder_path, docs_path)
            with open(os.path.join(output_dir, 'sub.md'), 'w', encoding='utf-8') as f:
                f.write(sub_content)

            if i % 10 == 0 or i == len(directories):
                print(f"  Progress: {i}/{len(directories)} folders")

        except Exception as e:
            print(f"  ERROR processing {folder_path}: {e}")

    print(f"\nCompleted processing {len(directories)} directories.")
    print(f"Created {len(directories) * 3} folder documentation files.")

if __name__ == '__main__':
    main()
