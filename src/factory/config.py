"""Typed application settings loaded from environment variables / .env."""

from functools import lru_cache
from pathlib import Path
from typing import Literal
from urllib.parse import quote_plus

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    app_env: str = "development"
    log_level: str = "INFO"
    api_port: int = 8000
    cors_origins: str = "http://localhost:3000,http://127.0.0.1:3000"

    mysql_host: str = "localhost"
    mysql_port: int = 3307
    mysql_user: str = "factory"
    mysql_password: str = "change_me"
    mysql_root_password: str = "change_me_root"
    mysql_database: str = "factory"
    mysql_container_name: str = "ai-factory-mysql-1"

    # Full SQLAlchemy URL; overrides the MYSQL_* fields when set.
    database_url: str | None = None

    workspaces_dir: Path = Path("workspaces")

    # LLM configuration
    llm_provider: Literal["gemini", "openai", "anthropic", "ollama", "openrouter", "fake"] = (
        "gemini"
    )
    gemini_api_key: str | None = None
    gemini_model: str = "gemini-3.8-flash"
    openai_api_key: str | None = None
    openai_model: str = "gpt-4o-mini"
    openai_base_url: str = "https://api.openai.com/v1"
    anthropic_api_key: str | None = None
    anthropic_model: str = "claude-sonnet-4-5"
    anthropic_base_url: str = "https://api.anthropic.com"
    ollama_base_url: str = "http://host.docker.internal:11434"
    ollama_model: str = "qwen2.5-coder:7b"
    openrouter_api_key: str | None = None
    openrouter_model: str = "deepseek/deepseek-v4.1-flash"
    openrouter_base_url: str = "https://openrouter.ai/api/v1"
    openrouter_site_url: str = "http://localhost:3000"
    openrouter_app_name: str = "Personal AI Software Factory"
    openrouter_data_collection: Literal["allow", "deny"] | None = None

    # GitHub integration (Upgrade 1)
    github_token: str | None = None

    # Isolated disposable test runner (Phase 7B)
    runner_url: str = "http://runner:8090"
    runner_mode: Literal["remote", "local_disposable"] = "remote"
    runner_timeout_seconds: int = 60

    # Tier 3 on-demand AI image generation
    media_generation_enabled: bool = True
    media_image_model: str = "imagen-3.0-generate-002"
    media_max_images_per_run: int = 3

    # Adversarial code + security review settings
    review_depth: Literal["quick", "standard", "deep"] = "standard"
    review_autofix_enabled: bool = True

    # Policy-as-Code Smart Approval Gates (.factory/approvals.yml)
    smart_approvals_enabled: bool = True
    smart_approvals_require_policy_file: bool = True

    # Phase 4: Optional Multi-User Auth & Backend RBAC (Admin-Provisioned, Single-Admin)
    auth_enabled: bool = False
    auth_session_cookie_name: str = "factory_session"
    auth_session_ttl_hours: int = 168
    auth_cookie_secure: bool = False
    bootstrap_admin_email: str | None = None
    bootstrap_admin_password: str | None = None

    # Adaptive Agent Intelligence Engine (AAIE v2.0) — feature-flagged & conservative defaults
    adaptive_agents_enabled: bool = False
    adaptive_agents_mode: Literal["off", "recommend_only", "controlled_auto"] = "recommend_only"
    adaptive_parallel_execution_enabled: bool = False
    adaptive_max_new_profiles_per_run: int = 2
    adaptive_max_workers_per_run: int = 2

    # Enterprise Factory v3.0 — Stage E1 Tool Loop, Stage E2 Per-Task, Stage E4 Contract Sync
    agent_tool_loop_enabled: bool = False
    agent_tool_loop_max_turns: int = 8
    per_task_execution_enabled: bool = False
    per_task_max_subtasks: int = 12
    contract_sync_enabled: bool = True

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]

    @property
    def sqlalchemy_url(self) -> str:
        if self.database_url:
            return self.database_url
        user = quote_plus(self.mysql_user)
        password = quote_plus(self.mysql_password)
        return (
            f"mysql+aiomysql://{user}:{password}@{self.mysql_host}:{self.mysql_port}"
            f"/{self.mysql_database}?charset=utf8mb4"
        )


@lru_cache
def get_settings() -> Settings:
    return Settings()
