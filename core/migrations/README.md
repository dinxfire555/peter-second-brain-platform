# Migrations

This directory contains migration scripts for vault.config.json schema version upgrades.

## Naming Convention
`{from_version}-to-{to_version}.py`

Example: `1.0.0-to-2.0.0.py`

## Script Interface
Each migration script must implement:

```python
def migrate(old_config: dict) -> dict:
    """
    Takes old vault.config.json content.
    Returns new vault.config.json content.
    Raises ValueError if migration fails.
    """
    new_config = old_config.copy()
    # ... transform ...
    new_config["schema_version"] = "2.0.0"
    return new_config
```

## Running Migrations
```bash
python scripts/migrate.py --from 1.0.0 --to 2.0.0
```

## Testing
Always test migration on a copy before running on real vault.
