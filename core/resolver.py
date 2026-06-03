import re

class CircularReferenceError(Exception):
    pass

def _resolve_value(key: str, value: str, fm: dict, visited: set) -> str:
    if key in visited:
        path = " -> ".join(list(visited) + [key])
        raise CircularReferenceError(f"Circular dependency detected in folder_map: {path}")
    
    if "{{" not in value:
        return value
        
    visited.add(key)
    
    def replace_ref(match):
        ref_key = match.group(1)
        if ref_key not in fm:
            return f"{{{{{ref_key}}}}}"
        # Recursively resolve the referenced key
        return _resolve_value(ref_key, fm[ref_key], fm, visited.copy())
        
    resolved_val = re.sub(r"\{\{(\w+)\}\}", replace_ref, value)
    return resolved_val

def resolve_folder_map(folder_map: dict) -> dict:
    """Resolve {{key}} references in folder_map values."""
    resolved = {}
    
    for key, value in folder_map.items():
        if isinstance(value, str):
            resolved[key] = _resolve_value(key, value, folder_map, set())
        else:
            resolved[key] = value

    return resolved
