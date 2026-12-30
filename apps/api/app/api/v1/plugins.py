from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.exceptions import NotFoundError
from app.database import get_db
from app.models import PluginConfiguration
from app.plugins import get_registry
from app.plugins.base import PluginHealth
from app.repositories import SettingsRepository
from app.schemas.plugins import PluginConfigIn, PluginConfigOut, PluginOut

router = APIRouter(prefix="/plugins", tags=["plugins"])


def _config_map(db: Session) -> dict[str, PluginConfiguration]:
    return {row.plugin_id: row for row in db.query(PluginConfiguration).all()}


@router.get("", response_model=list[PluginOut])
def list_plugins(db: Session = Depends(get_db)):
    configs = _config_map(db)
    items = []
    for plugin in get_registry().all():
        info = plugin.info
        row = configs.get(info.id)
        items.append(PluginOut(
            id=info.id,
            name=info.name,
            version=info.version,
            plugin_type=info.plugin_type,
            capabilities=info.capabilities,
            enabled=row.enabled if row else True,
            health_status=row.health_status if row else "unknown",
            last_error=row.last_error if row else None,
            last_checked_at=row.last_checked_at if row else None,
            config_schema=info.config_schema,
        ))
    return items


@router.post("/{plugin_id}/health", response_model=PluginOut)
def check_health(plugin_id: str, db: Session = Depends(get_db)):
    plugin = get_registry().get(plugin_id)
    if plugin is None:
        raise NotFoundError("Plugin not found")
    repo = SettingsRepository(db)
    row = repo.get_plugin_config(plugin_id)
    if row is None:
        row = repo.upsert_plugin_config(plugin_id, enabled=True, config={})
    if not row.enabled:
        health = PluginHealth(status="unavailable", error="Plugin is disabled")
    else:
        health = get_registry().health(plugin_id, row.config or {})
    row.health_status = health.status
    row.last_error = health.error
    row.last_checked_at = datetime.now()
    repo.commit()
    return PluginOut(
        id=plugin.info.id,
        name=plugin.info.name,
        version=plugin.info.version,
        plugin_type=plugin.info.plugin_type,
        capabilities=plugin.info.capabilities,
        enabled=row.enabled,
        health_status=row.health_status,
        last_error=row.last_error,
        last_checked_at=row.last_checked_at,
        config_schema=plugin.info.config_schema,
    )


@router.put("/{plugin_id}/config", response_model=PluginConfigOut)
def update_config(plugin_id: str, payload: PluginConfigIn, db: Session = Depends(get_db)):
    if get_registry().get(plugin_id) is None:
        raise NotFoundError("Plugin not found")
    repo = SettingsRepository(db)
    row = repo.upsert_plugin_config(plugin_id, payload.enabled, payload.config or None)
    repo.commit()
    return PluginConfigOut.model_validate(row)
