"""Setup script for CareerPilot AI AIEngine modules."""

import os
import sys

backend = r'C:\Users\sirip\OneDrive\Desktop\New folder\FAI\CAREERPILOT AI\backend'
os.chdir(backend)

# Create __init__.py files for all packages that need them
packages = [
    'app',
    'app/api/v1',
    'app/ai_engine',
    'app/ai_engine/search',
    'app/ai_engine/reasoning',
    'app/ai_engine/knowledge',
    'app/ai_engine/planning',
    'app/ai_engine/uncertainty',
    'app/ai_engine/learning',
    'app/ai_engine/games',
]

for pkg in packages:
    init_path = os.path.join(pkg, '__init__.py')
    if not os.path.exists(init_path):
        os.makedirs(os.path.dirname(init_path), exist_ok=True)
        with open(init_path, 'w') as f:
            f.write('# ' + pkg + ' package\n')
        print(f'Created: {init_path}')

print('All __init__.py files created')