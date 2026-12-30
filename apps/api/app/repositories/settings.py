from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import PluginConfiguration, UserPreference


class SettingsRepository:
    def __init__(self, db: Session):
        self.db = db

    def get_preference(self, key: str) -> UserPreference | None:
        return self.db.scalars(select(UserPreference).where(UserPreference.key == key)).first()

    def set_preference(self, key: str, value: dict) -> UserPreference:
        pref = self.get_preference(key)
        if pref is None:
            pref = UserPreference(key=key, value=value)
            self.db.add(pref)
        else:
            pref.value = value
        self.db.flush()
        return pref

    def list_preferences(self) -> list[UserPreference]:
        return list(self.db.scalars(select(UserPreference).order_by(UserPreference.key)).all())

    def get_plugin_config(self, plugin_id: str) -> PluginConfiguration | None:
        return self.db.scalars(select(PluginConfiguration).where(PluginConfiguration.plugin_id == plugin_id)).first()

    def upsert_plugin_config(self, plugin_id: str, enabled: bool | None, config: dict | None) -> PluginConfiguration:
        row = self.get_plugin_config(plugin_id)
        if row is None:
            row = PluginConfiguration(plugin_id=plugin_id, enabled=True if enabled is None else enabled, config=config or {})
            self.db.add(row)
        else:
            if enabled is not None:
                row.enabled = enabled
            if config is not None:
                row.config = config
        self.db.flush()
        return row

    def commit(self) -> None:
        self.db.commit()
