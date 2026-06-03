import json
import os
import shutil
from pathlib import Path

def main():
    print("=== Peter Platform v1.0 Migration Tool ===")
    
    # 1. Tìm brain.json cũ
    # Thường nằm ở root hoặc .brain/
    possible_paths = ['.brain/brain.json', 'brain.json']
    brain_path = None
    for p in possible_paths:
        if Path(p).exists():
            brain_path = Path(p)
            break
            
    if not brain_path:
        print("❌ Không tìm thấy file brain.json cũ (v0). Migration aborted.")
        return

    print(f"✅ Found legacy brain.json at: {brain_path}")

    with open(brain_path, 'r', encoding='utf-8') as f:
        brain_data = json.load(f)

    # 1. User Configs -> vault.config.json
    config_state = {}
    if 'config' in brain_data:
        config_state = brain_data['config']
    
    # Lấy các path/adapters nếu có trôi nổi
    if 'adapters' in brain_data:
        config_state['adapters'] = brain_data['adapters']
    
    with open('vault.config.json', 'w', encoding='utf-8') as f:
        json.dump(config_state, f, ensure_ascii=False, indent=2)
    print("✅ Created vault.config.json (User configs)")

    # 2. Runtime State -> .brain/brain.data.json
    runtime_state = {}
    if 'project' in brain_data and 'current_activity' in brain_data['project']:
        runtime_state['current_activity'] = brain_data['project']['current_activity']
    if 'project' in brain_data and 'session' in brain_data['project']:
        runtime_state['session'] = brain_data['project']['session']
    
    Path('.brain').mkdir(exist_ok=True)
    with open('.brain/brain.data.json', 'w', encoding='utf-8') as f:
        json.dump(runtime_state, f, ensure_ascii=False, indent=2)
    print("✅ Created .brain/brain.data.json (Runtime state)")

    # 3. Agent Registry -> 00_System/Agents/registry.json
    agents = brain_data.get('agents', {})
    registry_path = Path('00_System/Agents/registry.json')
    registry_path.parent.mkdir(parents=True, exist_ok=True)
    with open(registry_path, 'w', encoding='utf-8') as f:
        json.dump(agents, f, ensure_ascii=False, indent=2)
    print("✅ Created 00_System/Agents/registry.json (Agents)")

    # 4. Universal Gotchas & Knowledge -> core/brain.template.json
    core_path = Path('core')
    core_path.mkdir(parents=True, exist_ok=True)
    
    template_data = {}
    if 'knowledge_items' in brain_data:
        template_data['knowledge_items'] = brain_data['knowledge_items']
    if 'gotchas' in brain_data:
        template_data['gotchas'] = brain_data['gotchas']
    if 'recent_files' in brain_data:
        template_data['recent_files'] = brain_data['recent_files']
        
    with open('core/brain.template.json', 'w', encoding='utf-8') as f:
        json.dump(template_data, f, ensure_ascii=False, indent=2)
    print("✅ Created core/brain.template.json (Knowledge & Gotchas)")

    # 5. Backup the old brain.json
    shutil.move(str(brain_path), str(brain_path) + '.bak_v1_migration')
    print(f"✅ Backed up legacy {brain_path} to {brain_path}.bak_v1_migration")
    
    print("\n🎉 Migration completed successfully! Your Vault is now v1.0 compliant.")

if __name__ == '__main__':
    main()
