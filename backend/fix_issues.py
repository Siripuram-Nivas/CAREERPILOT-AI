#!/usr/bin/env python
"""Fix all known issues in API route files."""

import os
import re

backend = r'C:\Users\sirip\OneDrive\Desktop\New folder\FAI\CAREERPILOT AI\backend'
api_dir = os.path.join(backend, 'app/api/v1')

# First, ensure all files have __init__.py coverage
# Fix 1: Replace 'from pymongo import ObjectId' with 'from bson import ObjectId'
# Fix 2: Add 'import logging' where missing
# Fix 3: Replace 'status.HTTP_201' with '201'
# Fix 4: Fix 'detail "text"' to 'detail="text"'

fixed_files = []

for filename in sorted(os.listdir(api_dir)):
    if not filename.endswith('.py'):
        continue
    
    filepath = os.path.join(api_dir, filename)
    with open(filepath, 'r', encoding='utf-8') as f:
        content = f.read()
    
    original = content
    file_fixed = False
    
    # Fix 1: Replace 'from pymongo import ObjectId' with 'from bson import ObjectId'
    if 'from pymongo import ObjectId' in content:
        content = content.replace('from pymongo import ObjectId', 'from bson import ObjectId')
        file_fixed = True
        print(f'  Fixed pymongo import in {filename}')
    
    # Fix 2: Add 'import logging' if logger is used but not imported
    if 'logger = logging.getLogger' in content and 'import logging' not in content.split('from fastapi')[0] if 'from fastapi' in content else True:
        # More robust check: look at the first few lines before fastapi imports
        lines_before_fastapi = content.split('from fastapi')[0] if 'from fastapi' in content else content
        if 'import logging' not in lines_before_fastapi:
            # Find where to insert - after any existing imports
            first_import_end = None
            for i, line in enumerate(content.split('\n')):
                if line.strip().startswith('import ') or line.strip().startswith('from '):
                    first_import_end = i + 1
                else:
                    if first_import_end is None and line.strip():
                        first_import_end = i
                        break
            if first_import_end is not None:
                content = content[:content.index('\n', content.index('\n')) + 1] if '\n' in content else content
                # Simple approach: prepend import logging
                lines = content.split('\n')
                # Find the first non-empty line
                insert_idx = 0
                for i, line in enumerate(lines):
                    if line.strip():
                        insert_idx = i
                        break
                # Actually, let's just prepend at the very start
                content = 'import logging\n' + content
                file_fixed = True
                print(f'  Fixed logging import in {filename}')
    
    # Fix 3: Replace status.HTTP_201 with 201
    if 'status.HTTP_201' in content:
        content = content.replace('status.HTTP_201', '201')
        file_fixed = True
        print(f'  Fixed HTTP_201 in {filename}')
    
    # Fix 4: Fix detail "text" to detail="text" (status_code + detail without =)
    # Pattern: status_code=status.HTTP_XXX_YYY,"text"  -> status_code=status.HTTP_XXX_YYY,"text"
    # Actually the pattern is: status_code=status.HTTP_400_BAD_REQUEST, detail "text"
    # Need to change to: status_code=status.HTTP_400_BAD_REQUEST, detail="text"
    content = re.sub(r'(status_code=status\.HTTP_\w+_\w+),\s+detail "', r'\1, detail="', content)
    # Also fix detail without status_code pattern
    content = re.sub(r'^\s+detail "', lambda m: m.group(0).replace('detail "', 'detail="'), content, flags=re.MULTILINE)
    # Fix detail " standalone lines
    content = re.sub(r'^\s+detail "([^"]*)"$', r'detail=\1', content, flags=re.MULTILINE)
    
    # Check if any changes were made
    if content != original:
        file_fixed = True
        with open(filepath, 'w', encoding='utf-8') as f:
            f.write(content)
        fixed_files.append(filename)
        print(f'  Fixed {filename}')

print()
print(f'Fixed {len(fixed_files)} files:')
for f in fixed_files:
    print(f'  {f}')

print()
print('Done fixing issues.')