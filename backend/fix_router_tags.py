#!/usr/bin/env python
"""Fix router tags - ensure tags are lists, not strings."""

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
    
    # Fix: tags="xxx" -> tags=["xxx"] (when it's a string, make it a list)
    # This pattern matches router = APIRouter(tags="xxx") and changes to tags=["xxx"]
    content = re.sub(
        r'router = APIRouter\(tags="([^"]*)"\)',
        r'router = APIRouter(tags=["\1"])',
        content
    )
    
    # Also fix the @router.decorator tags parameter
    # Pattern: @router.post(..., tags="xxx") -> @router.post(..., tags=["xxx"])
    content = re.sub(
        r'@router\.\w+\([^)]*tags="([^"]*)"',
        lambda m: m.group(0).replace(f'tags="{m.group(1)}"', f'tags=["{m.group(1)}"]'),
        content
    )
    
    # Fix the inline tags in decorator calls
    # e.g., @router.post("/register", response_model=..., status_code=201, tags="auth")
    content = re.sub(
        r'@router\.\w+\([^)]*tags="([^"]*)"[^)]*\)',
        lambda m: m.group(0).replace(f'tags="{m.group(1)}"', f'tags=["{m.group(1)}"]'),
        content
    )
    
    if content != original:
        with open(filepath, 'w', encoding='utf-8') as fh:
            fh.write(content)
        print(f'Fixed: {f}')
    else:
        print(f'OK: {f}')

print('Done fixing router tags.')