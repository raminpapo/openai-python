#!/usr/bin/env python3
"""
Repo Book Generator - Main Documentation Processor
Processes all files in the repository and generates comprehensive documentation.
"""

import os
import json
import re
import hashlib
from pathlib import Path
from datetime import datetime
from collections import defaultdict
import sys

class RepoDocGenerator:
    def __init__(self, base_path='/home/user/openai-python'):
        self.base_path = base_path
        self.docs_path = os.path.join(base_path, 'docs')
        self.progress_log = os.path.join(self.docs_path, '.progress.log')
        self.checkpoint_file = os.path.join(self.docs_path, '.checkpoint.json')
        self.processed_files = set()
        self.load_checkpoint()

    def load_checkpoint(self):
        """Load checkpoint to resume from last processed file"""
        if os.path.exists(self.checkpoint_file):
            with open(self.checkpoint_file, 'r') as f:
                data = json.load(f)
                self.processed_files = set(data.get('processed_files', []))

    def save_checkpoint(self):
        """Save checkpoint for resumability"""
        with open(self.checkpoint_file, 'w') as f:
            json.dump({
                'processed_files': list(self.processed_files),
                'timestamp': datetime.now().isoformat()
            }, f, indent=2)

    def log_progress(self, message):
        """Append to progress log"""
        with open(self.progress_log, 'a') as f:
            f.write(f"[{datetime.now().isoformat()}] {message}\n")
        print(message)

    def extract_keywords(self, content, filepath):
        """Extract keywords from file content"""
        keywords = set()

        # Python-specific patterns
        if filepath.endswith('.py'):
            # Class names
            keywords.update(re.findall(r'class\s+(\w+)', content))
            # Function/method names
            keywords.update(re.findall(r'def\s+(\w+)', content))
            # Import statements
            keywords.update(re.findall(r'from\s+[\w.]+\s+import\s+(\w+)', content))
            keywords.update(re.findall(r'import\s+([\w.]+)', content))
            # Decorators
            keywords.update(re.findall(r'@(\w+)', content))

        # General patterns
        # UPPER_CASE constants
        keywords.update(re.findall(r'\b([A-Z][A-Z0-9_]{2,})\b', content))
        # API-like identifiers
        keywords.update(re.findall(r'\b(API|HTTP|JSON|URL|URI|SDK|CLI)\b', content))

        # YAML/JSON keys
        if filepath.endswith(('.yml', '.yaml', '.json')):
            keywords.update(re.findall(r'["\']?(\w+)["\']?\s*:', content))

        # Remove common words and short keywords
        common_words = {'the', 'and', 'for', 'with', 'from', 'import', 'as', 'is', 'in', 'to', 'of', 'a', 'an'}
        keywords = {k for k in keywords if len(k) > 2 and k.lower() not in common_words}

        return sorted(keywords)

    def analyze_python_file(self, content):
        """Detailed analysis of Python file"""
        analysis = {
            'classes': [],
            'functions': [],
            'imports': [],
            'decorators': [],
            'constants': []
        }

        # Extract classes with their methods
        class_pattern = r'class\s+(\w+).*?(?=\nclass\s+|\Z)'
        for class_match in re.finditer(class_pattern, content, re.DOTALL):
            class_name = class_match.group(1)
            class_body = class_match.group(0)
            methods = re.findall(r'def\s+(\w+)', class_body)
            analysis['classes'].append({
                'name': class_name,
                'methods': methods
            })

        # Extract top-level functions
        functions = re.findall(r'^def\s+(\w+)', content, re.MULTILINE)
        analysis['functions'] = functions

        # Extract imports
        imports = re.findall(r'(?:from\s+[\w.]+\s+import\s+[\w,\s]+|import\s+[\w.,\s]+)', content)
        analysis['imports'] = imports[:20]  # Limit to first 20

        # Extract decorators
        decorators = list(set(re.findall(r'@(\w+)', content)))
        analysis['decorators'] = decorators

        # Extract constants
        constants = re.findall(r'^([A-Z][A-Z0-9_]+)\s*=', content, re.MULTILINE)
        analysis['constants'] = constants[:50]  # Limit

        return analysis

    def detect_file_purpose(self, filepath, content):
        """Detect the purpose/role of the file"""
        filename = os.path.basename(filepath)

        if filename in ['__init__.py']:
            return 'Module initialization and package exports'
        elif filename.startswith('test_'):
            return 'Unit tests and test cases'
        elif 'test' in filepath.lower():
            return 'Testing infrastructure and utilities'
        elif filename in ['setup.py', 'pyproject.toml', 'requirements.txt']:
            return 'Package configuration and dependencies'
        elif filename.endswith('.md'):
            return 'Documentation and README'
        elif filename in ['LICENSE', 'COPYING']:
            return 'License information'
        elif filename.startswith('.'):
            return 'Configuration file'
        elif 'example' in filepath.lower():
            return 'Code examples and demonstrations'
        elif 'config' in filepath.lower():
            return 'Configuration settings'
        elif re.search(r'class\s+\w+', content):
            return 'Class definitions and object-oriented code'
        elif re.search(r'def\s+\w+', content):
            return 'Function definitions and utilities'
        else:
            return 'Source code'

    def generate_file_docs(self, filepath):
        """Generate comprehensive documentation for a single file"""
        try:
            # Read file content
            with open(os.path.join(self.base_path, filepath), 'r', encoding='utf-8', errors='ignore') as f:
                content = f.read()

            # Detect if truncation is needed (very large files)
            original_content = content
            truncated = False
            if len(content) > 500000:  # 500KB
                content_for_display = content[:500000] + "\n\n... (truncated for display, full content analyzed)"
                truncated = True
            else:
                content_for_display = content

            filename = os.path.basename(filepath)
            file_size = len(content)
            line_count = content.count('\n') + 1

            # Detect file purpose
            purpose = self.detect_file_purpose(filepath, content)

            # Analyze Python files in detail
            py_analysis = None
            if filepath.endswith('.py'):
                py_analysis = self.analyze_python_file(content)

            # Extract keywords
            keywords = self.extract_keywords(content, filepath)

            # Create safe filename for docs
            safe_filename = filename.replace('.', '_').replace('/', '_').replace('\\', '_')

            # Build documentation content
            docs_content = f"""# Documentation: {filename}

## File Metadata

- **Path**: `{filepath}`
- **Size**: {file_size:,} bytes
- **Lines**: {line_count:,}
- **Purpose**: {purpose}
- **Last Modified**: {datetime.now().isoformat()}

---

## Original Source Code

```{self.detect_language(filepath)}
{content_for_display}
```

---

## High-Level Overview

"""

            # Add purpose-specific overview
            if filepath.endswith('.py'):
                docs_content += f"""This Python module is part of the OpenAI Python SDK. """
                if py_analysis:
                    if py_analysis['classes']:
                        docs_content += f"It defines {len(py_analysis['classes'])} class(es). "
                    if py_analysis['functions']:
                        docs_content += f"It contains {len(py_analysis['functions'])} top-level function(s). "
            elif filepath.endswith('.md'):
                docs_content += "This is a Markdown documentation file. "
            elif filepath.endswith(('.yml', '.yaml')):
                docs_content += "This is a YAML configuration file. "
            elif filepath.endswith('.json'):
                docs_content += "This is a JSON data file. "

            docs_content += f"\n\n{purpose}\n\n"

            # Detailed walkthrough for Python files
            if py_analysis:
                docs_content += "---\n\n## Detailed Walkthrough\n\n"

                if py_analysis['imports']:
                    docs_content += "### Imports\n\n"
                    for imp in py_analysis['imports'][:20]:
                        docs_content += f"- `{imp}`\n"
                    docs_content += "\n"

                if py_analysis['constants']:
                    docs_content += "### Constants\n\n"
                    for const in py_analysis['constants'][:30]:
                        docs_content += f"- **{const}**\n"
                    docs_content += "\n"

                if py_analysis['classes']:
                    docs_content += "### Classes\n\n"
                    for cls in py_analysis['classes']:
                        docs_content += f"#### {cls['name']}\n\n"
                        if cls['methods']:
                            docs_content += "**Methods:**\n"
                            for method in cls['methods']:
                                docs_content += f"- `{method}()`\n"
                        docs_content += "\n"

                if py_analysis['functions']:
                    docs_content += "### Functions\n\n"
                    for func in py_analysis['functions']:
                        docs_content += f"- `{func}()`\n"
                    docs_content += "\n"

                if py_analysis['decorators']:
                    docs_content += "### Decorators Used\n\n"
                    for dec in py_analysis['decorators']:
                        docs_content += f"- `@{dec}`\n"
                    docs_content += "\n"

            # Usage examples
            docs_content += """---

## Usage Examples

"""
            if filepath.endswith('.py') and 'example' in filepath.lower():
                docs_content += "This file contains runnable examples. Execute it directly to see demonstrations.\n\n"
            elif filepath.endswith('.py'):
                docs_content += f"Import this module in your Python code:\n\n```python\nfrom {filepath.replace('/', '.').replace('.py', '')} import ...\n```\n\n"
            else:
                docs_content += f"This file is typically used as part of the project's build/configuration process.\n\n"

            # Performance and security notes
            docs_content += """---

## Performance & Security Notes

"""
            if 'password' in content.lower() or 'secret' in content.lower() or 'key' in content.lower():
                docs_content += "⚠️ **Security Notice**: This file may contain references to sensitive data. Ensure proper handling.\n\n"

            if filepath.endswith('.py'):
                docs_content += "- Follow Python best practices for performance\n"
                docs_content += "- Ensure proper error handling\n"

            docs_content += "\n"

            # Related files
            docs_content += """---

## Related Files

"""
            dir_name = os.path.dirname(filepath)
            if dir_name:
                docs_content += f"- See other files in `{dir_name}/`\n"
            if filepath.endswith('.py') and '__init__' not in filename:
                init_path = os.path.join(dir_name, '__init__.py')
                docs_content += f"- Module initialization: `{init_path}`\n"

            docs_content += "\n---\n\n"
            docs_content += f"*Generated by Repo Book Generator v1.0.0 on {datetime.now().isoformat()}*\n"

            return docs_content, keywords

        except Exception as e:
            self.log_progress(f"ERROR processing {filepath}: {str(e)}")
            return None, []

    def generate_keywords_doc(self, filepath, keywords):
        """Generate keyword index for a file"""
        filename = os.path.basename(filepath)

        kw_content = f"""# Keyword Index: {filename}

## File: `{filepath}`

## Keywords ({len(keywords)} total)

"""

        # Group keywords alphabetically
        grouped = defaultdict(list)
        for kw in keywords:
            first_letter = kw[0].upper() if kw else 'Z'
            grouped[first_letter].append(kw)

        for letter in sorted(grouped.keys()):
            kw_content += f"### {letter}\n\n"
            for kw in sorted(grouped[letter]):
                # Create anchor-safe version
                anchor = kw.lower().replace('_', '-')
                kw_content += f"- **{kw}** <a name=\"{anchor}\"></a>\n"
                kw_content += f"  - Defined in: `{filepath}`\n"
                kw_content += f"  - Reference: [View in docs](./{self.get_docs_filename(filepath)})\n"
            kw_content += "\n"

        kw_content += f"\n---\n*Generated on {datetime.now().isoformat()}*\n"

        return kw_content

    def detect_language(self, filepath):
        """Detect programming language for syntax highlighting"""
        ext_map = {
            '.py': 'python',
            '.js': 'javascript',
            '.ts': 'typescript',
            '.yml': 'yaml',
            '.yaml': 'yaml',
            '.json': 'json',
            '.md': 'markdown',
            '.sh': 'bash',
            '.txt': 'text',
            '.toml': 'toml',
            '.cfg': 'ini',
            '.ini': 'ini'
        }
        ext = Path(filepath).suffix.lower()
        return ext_map.get(ext, '')

    def get_docs_filename(self, filepath):
        """Get documentation filename for a source file"""
        filename = os.path.basename(filepath)
        return filename.replace('.', '_') + '_docs.md'

    def get_kw_filename(self, filepath):
        """Get keyword filename for a source file"""
        filename = os.path.basename(filepath)
        return filename.replace('.', '_') + '_kw.md'

    def process_file(self, filepath):
        """Process a single file and generate both docs and keywords"""
        if filepath in self.processed_files:
            return True

        try:
            # Determine output directory
            file_dir = os.path.dirname(filepath)
            if file_dir.startswith('./'):
                file_dir = file_dir[2:]

            output_dir = os.path.join(self.docs_path, file_dir) if file_dir else self.docs_path
            os.makedirs(output_dir, exist_ok=True)

            # Generate documentation
            docs_content, keywords = self.generate_file_docs(filepath)

            if docs_content is None:
                return False

            # Write documentation file
            docs_filename = self.get_docs_filename(filepath)
            docs_path = os.path.join(output_dir, docs_filename)
            with open(docs_path, 'w', encoding='utf-8') as f:
                f.write(docs_content)

            # Generate and write keywords file
            kw_content = self.generate_keywords_doc(filepath, keywords)
            kw_filename = self.get_kw_filename(filepath)
            kw_path = os.path.join(output_dir, kw_filename)
            with open(kw_path, 'w', encoding='utf-8') as f:
                f.write(kw_content)

            # Mark as processed
            self.processed_files.add(filepath)

            # Log progress every 10 files
            if len(self.processed_files) % 10 == 0:
                self.log_progress(f"Processed {len(self.processed_files)} files...")
                self.save_checkpoint()

            return True

        except Exception as e:
            self.log_progress(f"ERROR processing {filepath}: {str(e)}")
            return False

    def process_all_files(self):
        """Process all text files in the repository"""
        # Load file classification
        with open(os.path.join(self.docs_path, 'file_classification.json'), 'r') as f:
            classification = json.load(f)

        text_files = classification['file_map']['text']
        total = len(text_files)

        self.log_progress(f"Starting to process {total} text files...")

        success_count = 0
        error_count = 0

        for i, file_info in enumerate(text_files, 1):
            filepath = file_info['path']

            if self.process_file(filepath):
                success_count += 1
            else:
                error_count += 1

            # Progress update
            if i % 50 == 0 or i == total:
                progress = (i / total) * 100
                self.log_progress(f"Progress: {i}/{total} ({progress:.1f}%) - Success: {success_count}, Errors: {error_count}")

        # Final checkpoint
        self.save_checkpoint()

        return success_count, error_count

def main():
    generator = RepoDocGenerator()
    success, errors = generator.process_all_files()

    print(f"\n{'='*60}")
    print(f"File Processing Complete!")
    print(f"  Successful: {success}")
    print(f"  Errors: {errors}")
    print(f"  Total: {success + errors}")
    print(f"{'='*60}\n")

if __name__ == '__main__':
    main()
