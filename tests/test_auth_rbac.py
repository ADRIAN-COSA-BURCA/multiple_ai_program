"""Phase 4 Auth & Backend RBAC end-to-end test suite (Option A + Strict Single-Admin)."""

from __future__ import annotations

from collections.abc import AsyncIterator
from pathlib import Path

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, async_sessionmaker

from factory.api.deps import get_session_factory
from factory.api.main import create_app
from factory.auth import reset_rate_limiter_for_tests
from factory.config import Settings, get_settings
from factory.db.session import get_session


@pytest.fixture
def auth_app(sqlite_engine: AsyncEngine, tmp_path: Path):
    """Build a FastAPI app with AUTH_ENABLED=True backed by an isolated SQLite DB."""
    reset_rate_limiter_for_tests()
    app = create_app()
    maker = async_sessionmaker(sqlite_engine, expire_on_commit=False)

    async def _override_session() -> AsyncIterator[AsyncSession]:
        async with maker() as session:
            yield session

    def _override_settings() -> Settings:
        return Settings(
            auth_enabled=True,
            auth_cookie_secure=False,
            workspaces_dir=tmp_path / "workspaces",
            llm_provider="fake",
            runner_mode="local_disposable",
        )

    app.dependency_overrides[get_session] = _override_session
    app.dependency_overrides[get_session_factory] = lambda: maker
    app.dependency_overrides[get_settings] = _override_settings
    return app


def _make_client(app) -> AsyncClient:
    return AsyncClient(transport=ASGITransport(app=app), base_url="http://test")


async def test_auth_disabled_preserves_backward_compatibility(client: AsyncClient):
    status_resp = await client.get("/auth/status")
    assert status_resp.status_code == 200
    assert status_resp.json() == {
        "auth_enabled": False,
        "setup_required": False,
        "user": None,
    }

    runs_resp = await client.get("/runs")
    assert runs_resp.status_code == 200


async def test_first_run_setup_strict_single_admin_and_permanent_lock(auth_app):
    async with _make_client(auth_app) as anon:
        # Unauthenticated requests blocked when AUTH_ENABLED=True
        assert (await anon.get("/runs")).status_code == 401
        assert (await anon.get("/docker/status")).status_code == 401
        assert (await anon.get("/vault")).status_code == 401

        st = (await anon.get("/auth/status")).json()
        assert st["auth_enabled"] is True
        assert st["setup_required"] is True
        assert st["user"] is None

        # First-run wizard creates sole admin and sets HttpOnly session cookie
        setup_resp = await anon.post(
            "/auth/setup-admin",
            json={
                "email": "Owner@Example.com",
                "display_name": "Factory Owner",
                "password": "SuperSecureAdminPassword123!",
            },
        )
        assert setup_resp.status_code == 201
        admin = setup_resp.json()
        assert admin["email"] == "owner@example.com"
        assert admin["role"] == "admin"
        assert admin["is_active"] is True
        assert "factory_session" in anon.cookies

        # Setup wizard is now permanently locked
        second_setup = await anon.post(
            "/auth/setup-admin",
            json={
                "email": "attacker@example.com",
                "display_name": "Attacker",
                "password": "AnotherPassword123!",
            },
        )
        assert second_setup.status_code == 403

        # Sole admin cannot suspend or delete themselves
        suspend_self = await anon.patch(
            f"/auth/users/{admin['id']}", json={"is_active": False}
        )
        assert suspend_self.status_code == 400

        delete_self = await anon.delete(f"/auth/users/{admin['id']}")
        assert delete_self.status_code == 400


async def test_option_a_provisioning_ownership_rbac_and_session_revocation(auth_app):
    async with (
        _make_client(auth_app) as admin_client,
        _make_client(auth_app) as user_a_client,
        _make_client(auth_app) as user_b_client,
    ):
        # 1. Setup sole admin
        r = await admin_client.post(
            "/auth/setup-admin",
            json={
                "email": "admin@factory.local",
                "display_name": "Sole Admin",
                "password": "AdminMasterPassword99!",
            },
        )
        assert r.status_code == 201

        # 2. Admin provisions User A & User B (always role='user')
        ua_resp = await admin_client.post(
            "/auth/users",
            json={
                "email": "alice@factory.local",
                "display_name": "Alice Dev",
                "temporary_password": "TempPasswordAlice123!",
                "must_change_password": True,
            },
        )
        assert ua_resp.status_code == 201
        alice = ua_resp.json()
        assert alice["role"] == "user"
        assert alice["must_change_password"] is True

        ub_resp = await admin_client.post(
            "/auth/users",
            json={
                "email": "bob@factory.local",
                "display_name": "Bob Dev",
                "temporary_password": "TempPasswordBob123!",
                "must_change_password": False,
            },
        )
        assert ub_resp.status_code == 201

        # Duplicate email rejected with 409
        dup = await admin_client.post(
            "/auth/users",
            json={
                "email": "alice@factory.local",
                "display_name": "Dup",
                "temporary_password": "TempPasswordDup123!",
            },
        )
        assert dup.status_code == 409

        # 3. Alice signs in and changes her temporary password
        login_a = await user_a_client.post(
            "/auth/login",
            json={"email": "alice@factory.local", "password": "TempPasswordAlice123!"},
        )
        assert login_a.status_code == 200
        assert login_a.json()["must_change_password"] is True

        cp_resp = await user_a_client.post(
            "/auth/change-password",
            json={
                "current_password": "TempPasswordAlice123!",
                "new_password": "AliceNewStrongPassword456!",
            },
        )
        assert cp_resp.status_code == 200
        assert cp_resp.json()["must_change_password"] is False

        # Bob signs in
        login_b = await user_b_client.post(
            "/auth/login",
            json={"email": "bob@factory.local", "password": "TempPasswordBob123!"},
        )
        assert login_b.status_code == 200

        # 4. Run Ownership Isolation
        alice_run = (
            await user_a_client.post(
                "/runs",
                json={"project_name": "alice-app", "prompt": "Build Alice's portfolio"},
            )
        ).json()
        assert alice_run["owner_user_id"] == alice["id"]

        # Bob cannot see Alice's run in GET /runs
        bob_runs = (await user_b_client.get("/runs")).json()
        assert all(r["id"] != alice_run["id"] for r in bob_runs)

        # Bob gets 403 on direct GET or DELETE of Alice's run
        assert (await user_b_client.get(f"/runs/{alice_run['id']}")).status_code == 403
        assert (await user_b_client.delete(f"/runs/{alice_run['id']}")).status_code == 403

        # Admin sees ALL runs and can access Alice's run
        admin_runs = (await admin_client.get("/runs")).json()
        assert any(r["id"] == alice_run["id"] for r in admin_runs)
        assert (await admin_client.get(f"/runs/{alice_run['id']}")).status_code == 200

        # 5. Admin-only RBAC enforcement
        assert (await user_a_client.get("/auth/users")).status_code == 403
        assert (await user_a_client.get("/docker/status")).status_code == 403
        assert (
            await user_a_client.post(
                "/vault",
                json={
                    "name": "Hack Pack",
                    "slug": "hack-pack",
                    "category": "frontend_ui",
                    "language": "javascript",
                    "description": "nope",
                    "interface_contract": "none",
                    "files": {"a.js": "1"},
                },
            )
        ).status_code == 403
        # Standard users can still read Vault templates
        assert (await user_a_client.get("/vault")).status_code == 200

        # 6. Suspending Alice immediately revokes her active session
        suspend_resp = await admin_client.patch(
            f"/auth/users/{alice['id']}", json={"is_active": False}
        )
        assert suspend_resp.status_code == 200
        assert (await user_a_client.get("/auth/me")).status_code == 401

        # 7. Bob logout revokes his session cookie
        assert (await user_b_client.post("/auth/logout")).status_code == 204
        assert (await user_b_client.get("/auth/me")).status_code == 401
