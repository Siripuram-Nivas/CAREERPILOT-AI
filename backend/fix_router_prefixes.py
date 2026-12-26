#!/usr/bin/env python
"""Fix double router prefixes by removing prefix from router definitions."""

import os
import re

backend = r'C:\Users\sirip\OneDrive\Desktop\New folder\FAI\CAREERPILOT AI\backend'
api_dir = os.path.join(backend, 'app/api/v1')

for f in sorted(os.listdir(api_dir)):
    if not f.endswith('.py'):
        continue
    
    filepath = os.path.join(api_dir, f)
    with open(filepath, 'r', encoding='utf-8') as fh:
        content = fh.read()
    
    original = content
    
    # Remove prefix from router = APIRouter line if it has /api/v1/ prefix
    # Pattern: router = APIRouter(prefix="/api/v1/xxx", tags=["tagname"])
    content = re.sub(
        r'router = APIRouter\(prefix="/api/v1/[^"]*",\s*tags=\[([^\]]+)\]\)',
        lambda m: f'router = APIRouter(tags={m.group(1)})',
        content
    )
    
    # Also handle single quotes
    content = re.sub(
        r"router = APIRouter\(prefix='\/api/v1/[^']*',\s*tags=\[([^\]]+)\]\)",
        lambda m: f"router = APIRouter(tags={m.group(1)})",
        content
    )
    
    if content != original:
        with open(filepath, 'w', encoding='utf-8') as fh:
            fh.write(content)
        print(f'Fixed: {f}')
    else:
        print(f'OK: {f} (no change needed)')

print('Done fixing router prefixes.')