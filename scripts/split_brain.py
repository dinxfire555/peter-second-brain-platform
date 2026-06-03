import json
import os
import shutil
from pathlib import Path

def main():
    brain_path = Path('.brain/brain.json')
    if not brain_path.exists():
        print(f"File {brain_path} does not exist.")
        return

    with open(brain_path, 'r', encoding='utf-8') as f:
        brain_data = json.load(f)

    # 1. Runtime State -> .brain/brain.data.json
    runtime_state = {}
    if 'project' in brain_data and 'current_activity' in brain_data['project']:
        runtime_state['current_activity'] = brain_data['project']['current_activity']
    if 'project' in brain_data and 'session' in brain_data['project']:
        runtime_state['session'] = brain_data['project']['session']
    
    with open('.brain/brain.data.json', 'w', encoding='utf-8') as f:
        json.dump(runtime_state, f, ensure_ascii=False, indent=2)
    print("Created .brain/brain.data.json")

    # 2. Agent Registry -> 00_System/Agents/registry.json
    agents = brain_data.get('agents', {})
    registry_path = Path('00_System/Agents/registry.json')
    registry_path.parent.mkdir(parents=True, exist_ok=True)
    with open(registry_path, 'w', encoding='utf-8') as f:
        json.dump(agents, f, ensure_ascii=False, indent=2)
    print("Created 00_System/Agents/registry.json")

    # 3. Universal Gotchas & Knowledge -> core/brain.template.json
    core_path = Path('core')
    core_path.mkdir(parents=True, exist_ok=True)
    
    knowledge = brain_data.get('knowledge_items', {})
    template_data = {
        "knowledge_items": knowledge
    }
    with open('core/brain.template.json', 'w', encoding='utf-8') as f:
        json.dump(template_data, f, ensure_ascii=False, indent=2)
    print("Created core/brain.template.json")

    # 4. Backup the old brain.json
    shutil.move(str(brain_path), str(brain_path) + '.bak')
    print(f"Backed up {brain_path} to {brain_path}.bak")

if __name__ == '__main__':
    main()
