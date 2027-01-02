"""FastAPI application entry module.

Responsibilities:
- Provide an app factory to construct the FastAPI application.
- Configure and mount static and template directories (Jinja2).
- Configure CORS only when explicit allowed origins are provided.
- Define simple HTML routes: login, dashboard, and upload.
- Include API routes assembled via modules.api_router.build_router().
- Register graceful shutdown hook via ShutdownManager.
"""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from pathlib import Path
import os
import logging
from datetime import datetime, timedelta, timezone
from typing import Any, Optional, cast

import json
from urllib.parse import parse_qs

from fastapi import FastAPI, Request, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from starlette.middleware.trustedhost import TrustedHostMiddleware
from fastapi.responses import HTMLResponse, JSONResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from modules.api_router import (
    CSRF_COOKIE_NAME,
    build_router,
    generate_csrf_token,
    get_dependencies,
)
from modules.shutdown_manager import ShutdownManager
from modules.config_manager import ConfigManager, ConfigurationError
from modules.auth_utils import AuthUtils, AuthError, AuthenticationSetupRequired, LoginRateLimitError
from modules.logging_config import setup_bootstrap_logging, setup_logging
from modules.security_config import is_production, validate_production_signing_key
from modules.services.startup_service import MigrationMode, run_startup_checks
from modules.services.upload_receiver import reconcile_upload_files
from modules.services.upload_storage_lock import web_process_ownership
from modules.services.runtime_health_service import (
    RuntimeHealthReporter,
    RuntimeHealthService,
    expected_components_from_env,
)


def _cors_allowed_origins(config: ConfigManager) -> list[str]:
    """Return explicitly configured CORS origins.

    Same-origin browser use does not need CORS, so the safe default is an
    empty list. A comma-separated string is accepted for simple env-driven
    configuration.
    """
    value = config.get("web.cors_allowed_origins", [])
    if isinstance(value, str):
        return [origin.strip() for origin in value.split(",") if origin.strip()]
    if isinstance(value, list):
        return [str(origin).strip() for origin in value if str(origin).strip()]
    return []


def _is_production() -> bool:
    """Return whether the process is running in a production environment."""
    return is_production()


def _allowed_hosts(config: ConfigManager, production: bool) -> list[str]:
    """Return configured Host-header values with development-safe defaults."""

    value = config.get("web.allowed_hosts", [])
    if isinstance(value, str):
        hosts = [host.strip() for host in value.split(",") if host.strip()]
    elif isinstance(value, list):
        hosts = [str(host).strip() for host in value if str(host).strip()]
    else:
        hosts = []

    if production:
        if not hosts or "*" in hosts:
            raise RuntimeError(
                "web.allowed_hosts must contain explicit hostnames in production"
            )
        return hosts

    defaults = ["localhost", "127.0.0.1", "[::1]", "testserver"]
    configured_host = str(config.get("web.host", "")).strip()
    return list(dict.fromkeys([*hosts, configured_host, *defaults]))


def create_app() -> FastAPI:
    """Create and configure the FastAPI application.

    Sets up static and template directories, middleware, simple HTML routes,
    API router inclusion, and graceful shutdown integration.

    Args:
        None

    Returns:
        FastAPI: The configured FastAPI application instance.

    Notes:
        - The 'web/static' and 'web/templates' directories are created if missing.
        - CORS is disabled by default because the app serves its own browser UI.
          Configure web.cors_allowed_origins only for a separate trusted frontend.
        - API routes are composed via modules.api_router.build_router().
        - ShutdownManager is registered to handle application shutdown events.
    """
    process_role = os.getenv("DOCFLOW_PROCESS_ROLE", "web")
    setup_bootstrap_logging(process_role=process_role)
    try:
        dependencies = get_dependencies()
        config, _, _, _, _ = dependencies
    except ConfigurationError as exc:
        logging.getLogger(__name__).critical("Web configuration failed: %s", exc)
        raise RuntimeError("Web startup blocked by invalid configuration.") from None
    setup_logging(
        config,
        process_role=process_role,
        wrap_stdout_utf8=True,
        file_logging=os.getenv("DOCFLOW_STDIO_CAPTURED") != "1",
    )
    logger = logging.getLogger("web.server")
    startup_mode = os.getenv("DOCFLOW_STARTUP_MODE", "verify")
    if startup_mode not in {"migrate", "verify"}:
        raise RuntimeError(f"Unsupported startup mode: {startup_mode}")
    run_startup_checks(config, migration_mode=cast(MigrationMode, startup_mode))
    production = _is_production()
    validate_production_signing_key(config.get("web.secret_key"))
    docs_enabled = not production or bool(config.get("web.production_docs_enabled", False))
    shutdown_manager = ShutdownManager()
    run_id = os.getenv("DOCFLOW_RUN_ID", "").strip()
    health_reporter = (
        RuntimeHealthReporter(config, run_id, "web") if run_id else None
    )

    @asynccontextmanager
    async def lifespan(_: FastAPI) -> AsyncIterator[None]:
        """Run registered cleanup tasks when the ASGI application stops."""
        with web_process_ownership(config):
            try:
                reconciliation = reconcile_upload_files(config)
                if reconciliation.staging_removed or reconciliation.orphaned_final_removed:
                    logger.info(
                        "Upload reconciliation removed staging=%s orphaned_final=%s failures=%s",
                        reconciliation.staging_removed,
                        reconciliation.orphaned_final_removed,
                        reconciliation.cleanup_failures,
                    )
                if health_reporter is not None:
                    health_reporter.start(status="ready")
                yield
            finally:
                if health_reporter is not None:
                    health_reporter.stop()
                shutdown_manager.shutdown()

    app = FastAPI(
        title="PDF Processing Web Interface",
        version="1.0.0",
        docs_url="/docs" if docs_enabled else None,
        redoc_url="/redoc" if docs_enabled else None,
        openapi_url="/openapi.json" if docs_enabled else None,
        lifespan=lifespan,
    )
    app.add_middleware(
        TrustedHostMiddleware,
        allowed_hosts=_allowed_hosts(config, production),
    )
    from modules.request_dependencies import ApplicationDependenciesMiddleware

    app.state.dependencies = dependencies
    app.add_middleware(ApplicationDependenciesMiddleware, dependencies=dependencies)

    @app.get("/health/live", include_in_schema=False)
    def health_live() -> dict[str, str]:
        """Report only that the web process can serve requests."""
        return {"status": "alive"}

    @app.get("/health/ready", include_in_schema=False)
    def health_ready() -> Any:
        """Report whether the supervised runtime can accept work."""
        if not run_id:
            return JSONResponse(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                content={"status": "not_ready"},
            )
        snapshot = RuntimeHealthService(config, run_id).snapshot(
            expected_components_from_env()
        )
        status_code = (
            status.HTTP_200_OK
            if snapshot["ready"]
            else status.HTTP_503_SERVICE_UNAVAILABLE
        )
        return JSONResponse(
            status_code=status_code,
            content={"status": snapshot["status"]},
        )

    @app.middleware("http")
    async def add_security_headers(request: Request, call_next: Any) -> Any:
        """Add baseline browser hardening headers to every response."""

        response = await call_next(request)
        is_pdf = response.headers.get("content-type", "").lower().startswith(
            "application/pdf"
        )
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "SAMEORIGIN" if is_pdf else "DENY"
        response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
        response.headers["Permissions-Policy"] = (
            "camera=(), microphone=(), geolocation=(), payment=(), usb=()"
        )
        frame_ancestors = "'self'" if is_pdf else "'none'"
        response.headers["Content-Security-Policy"] = (
            "default-src 'self'; base-uri 'self'; form-action 'self'; "
            f"frame-ancestors {frame_ancestors}; frame-src 'self'; "
            "img-src 'self' data:; object-src 'none'; script-src 'self'; "
            "style-src 'self'"
        )
        return response

    # Static and Templates
    static_dir = Path("web/static")
    templates_dir = Path("web/templates")
    static_dir.mkdir(parents=True, exist_ok=True)
    templates_dir.mkdir(parents=True, exist_ok=True)

    app.mount("/static", StaticFiles(directory=str(static_dir)), name="static")
    templates = Jinja2Templates(directory=str(templates_dir))

    def _set_csrf_cookie(response: Any, token: str) -> None:
        """Set the browser-readable CSRF cookie used by same-origin API calls."""

        response.set_cookie(
            key=CSRF_COOKIE_NAME,
            value=token,
            httponly=False,
            samesite="lax",
            secure=production,
            path="/",
        )

    allowed_origins = _cors_allowed_origins(config)
    if allowed_origins:
        app.add_middleware(
            CORSMiddleware,
            allow_origins=allowed_origins,
            allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"],
            allow_headers=["Authorization", "Content-Type"],
            allow_credentials=True,
        )

    # Helper: read/validate JWT from cookie; return username or None
    async def get_current_user(request: Request) -> Optional[str]:
        """Get the current authenticated user from the request cookie.
        
        Args:
            request: The FastAPI request object
            
        Returns:
            The username if authenticated, None otherwise
        """
        token = request.cookies.get("access_token")
        if not token:
            logger.debug("No access_token cookie found")
            return None

        try:
            # Get auth instance from dependencies
            _, auth, _, _, _ = get_dependencies()
            username = auth.get_current_user(token)
            logger.debug(f"Valid token for user: {username}")
            return username
        except AuthError as e:
            logger.info(f"Invalid token: {e}")
            return None

    async def get_current_active_user(request: Request) -> str:
        """Get the current user or redirect to login if not authenticated.

        Args:
            request: The FastAPI request object

        Returns:
            The username if authenticated

        Raises:
            HTTPException: Redirects to login if not authenticated

        HTTP Error Codes:
            - 200: User is authenticated, returns username
            - 307: Authentication required, redirects to login page
        """
        username = await get_current_user(request)
        if not username:
            logger.info("Authentication required, redirecting to login")
            raise HTTPException(
                status_code=status.HTTP_307_TEMPORARY_REDIRECT,
                detail="Not authenticated",
                headers={"Location": "/login"},
            )
        return username

    def _as_string_list(value: Any) -> list[str]:
        """Normalize a config value into a list of non-empty strings."""

        if value is None:
            return []
        if isinstance(value, str):
            return [value] if value else []
        if isinstance(value, (list, tuple, set)):
            return [str(item) for item in value if str(item)]
        return []

    def _is_admin_user(username: str, config: Any, auth: Any) -> bool:
        """Return whether a username has admin access for app UI routes."""

        return bool(config.get("ui.admin_enabled", True)) and auth.is_admin(username)

    async def render_app_page(
        request: Request,
        template_name: str,
        *,
        page_title: str,
        page_subtitle: str = "",
        active_nav: str = "",
        admin_required: bool = False,
        **extra_context: Any,
    ) -> HTMLResponse:
        """Render an authenticated app page with role-aware shared context."""

        username = await get_current_active_user(request)
        config, auth, _, _, _ = get_dependencies()
        is_admin = _is_admin_user(username, config, auth)
        if admin_required and not is_admin:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Admin role required",
            )

        if template_name == "review_queue.html":
            from modules.db.connection import managed_connect
            from modules.services.admin_settings_service import AdminSettingsService

            with managed_connect(config) as conn:
                extra_context["review_page_size"] = AdminSettingsService(config, conn).review_page_size()
        elif template_name == "admin_dashboard.html":
            from modules.services.review_timeout import MAX_LOCK_MINUTES, valid_lock_minutes

            timeout = config.get("review.lock_timeout_minutes", 60)
            extra_context.update(
                timeout_fallback=not valid_lock_minutes(timeout),
                timeout_limit=MAX_LOCK_MINUTES,
            )

        response = templates.TemplateResponse(
            request,
            template_name,
            {
                "request": request,
                "is_authenticated": True,
                "username": username,
                "is_admin": is_admin,
                "user_role": "admin" if is_admin else "operator",
                "app_name": config.get("ui.app_name", "DocFlow AI"),
                "page_title": page_title,
                "page_subtitle": page_subtitle,
                "active_nav": active_nav,
                **extra_context,
            },
        )
        if request.cookies.get("access_token") and not request.cookies.get(CSRF_COOKIE_NAME):
            _set_csrf_cookie(response, generate_csrf_token())
        return response

    async def redirect_admin_config_to_pipeline(request: Request) -> RedirectResponse:
        """Redirect demoted task configuration pages to the pipeline editor."""

        username = await get_current_active_user(request)
        config, auth, _, _, _ = get_dependencies()
        if not _is_admin_user(username, config, auth):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Admin role required",
            )
        return RedirectResponse(
            url="/app/admin/pipeline",
            status_code=status.HTTP_307_TEMPORARY_REDIRECT,
        )

    # --- Routes ---

    @app.get("/", response_class=HTMLResponse)
    async def root(request: Request):
        """Redirect to the refactored app when logged in, otherwise to login."""
        username = await get_current_user(request)
        if username:
            return RedirectResponse(url="/app/upload", status_code=status.HTTP_307_TEMPORARY_REDIRECT)
        else:
            return RedirectResponse(url="/login", status_code=status.HTTP_307_TEMPORARY_REDIRECT)

    @app.get("/login", response_class=HTMLResponse)
    async def login_page(request: Request):
        """Serves the login page."""
        username = await get_current_user(request)
        if username:
            logger.info(f"/login GET: user already authenticated -> {username}, redirecting to /app/upload")
            return RedirectResponse(url="/app/upload", status_code=status.HTTP_307_TEMPORARY_REDIRECT)
        
        logger.info("/login GET: unauthenticated, rendering login page")
        response = templates.TemplateResponse(
            request,
            "login.html",
            {"request": request, "error": None, "is_authenticated": False}
        )
        # Prevent browser caching of login page
        response.headers["Cache-Control"] = "no-store, no-cache, must-revalidate, max-age=0"
        response.headers["Pragma"] = "no-cache"
        response.headers["Expires"] = "0"
        return response

    async def _extract_credentials(request: Request) -> tuple[str, str]:
        """Extract username and password from form or JSON payload."""

        content_type = request.headers.get("content-type", "").lower()
        body = await request.body()
        if not body:
            return "", ""

        if "application/x-www-form-urlencoded" in content_type:
            decoded = body.decode("utf-8", errors="replace")
            parsed = parse_qs(decoded, keep_blank_values=True)
            username = parsed.get("username", [""])[0]
            password = parsed.get("password", [""])[0]
            return username, password

        if "application/json" in content_type:
            try:
                payload = json.loads(body.decode("utf-8", errors="replace"))
            except json.JSONDecodeError:
                return "", ""
            username = str(payload.get("username", ""))
            password = str(payload.get("password", ""))
            return username, password

        return "", ""

    def _client_identifier(request: Request) -> str:
        """Return a stable client identifier for login throttling."""

        if request.client and request.client.host:
            return request.client.host
        return "unknown"

    @app.post("/login")
    async def login_post(request: Request):
        """Handles login form submission, verifies credentials, sets cookie, redirects.
        
        On successful authentication: sets HttpOnly cookie and redirects to the refactored app.
        On authentication failure: returns login page with error message and cache-control headers
        to prevent browser caching of error responses.
        """
        username, password = await _extract_credentials(request)
        if not username or not password:
            logger.warning("Login attempt with missing credentials")
            response = templates.TemplateResponse(
                request,
                "login.html",
                {"request": request, "error": "Invalid username or password", "is_authenticated": False}
            )
            response.headers["Cache-Control"] = "no-store, no-cache, must-revalidate, max-age=0"
            response.headers["Pragma"] = "no-cache"
            response.headers["Expires"] = "0"
            return response

        logger.info(f"Login attempt for username: {username}")
        
        try:
            # Get auth instance from dependencies to ensure monkeypatching works
            _, auth, _, _, _ = get_dependencies()
            token = auth.login(username, password, client_id=_client_identifier(request))
            logger.info(f"Login successful for user: {username}")
            
            # Create response with redirect
            response = RedirectResponse(
                url="/app/upload",
                status_code=status.HTTP_303_SEE_OTHER
            )
            
            # Set cookie
            expires_delta = timedelta(minutes=auth.token_exp_minutes)
            expires_at = datetime.now(timezone.utc) + expires_delta
            
            response.set_cookie(
                key="access_token",
                value=token,
                httponly=True,
                samesite="lax",
                secure=production,
                path="/",
                max_age=int(expires_delta.total_seconds()),
                expires=expires_at.strftime("%a, %d %b %Y %H:%M:%S GMT")
            )
            _set_csrf_cookie(response, generate_csrf_token())
            
            logger.debug(f"Set cookie with token, expires in {auth.token_exp_minutes} minutes")
            return response

        except AuthenticationSetupRequired:
            response = templates.TemplateResponse(
                request,
                "login.html",
                {"request": request, "error": "User accounts require administrator setup.", "is_authenticated": False},
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            )
            response.headers["Cache-Control"] = "no-store"
            return response
        except LoginRateLimitError:
            logger.warning(f"Login rate limited for user: {username}")
            response = templates.TemplateResponse(
                request,
                "login.html",
                {
                    "request": request,
                    "error": "Too many failed login attempts. Try again later.",
                    "is_authenticated": False
                },
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            )
            response.headers["Cache-Control"] = "no-store, no-cache, must-revalidate, max-age=0"
            response.headers["Pragma"] = "no-cache"
            response.headers["Expires"] = "0"
            return response
            
        except AuthError:
            logger.warning(f"Login failed for user: {username}")
            response = templates.TemplateResponse(
                request,
                "login.html",
                {
                    "request": request,
                    "error": "Invalid username or password",
                    "is_authenticated": False
                }
            )
            # Prevent browser caching of error responses to ensure fresh error messages
            response.headers["Cache-Control"] = "no-store, no-cache, must-revalidate, max-age=0"
            response.headers["Pragma"] = "no-cache"
            response.headers["Expires"] = "0"
            return response

    @app.post("/auth/login")
    async def auth_login_submit(request: Request):
        """Alternative login endpoint that forwards to the main login handler."""
        logger.info(f"/auth/login POST: forwarding to main login handler")
        return await login_post(request)

    @app.get("/logout")
    async def logout(request: Request):
        """Clears the authentication cookie and redirects to login."""
        response = RedirectResponse(
            url="/login", 
            status_code=status.HTTP_307_TEMPORARY_REDIRECT
        )
        response.delete_cookie("access_token")
        response.delete_cookie(CSRF_COOKIE_NAME)
        logger.info("User logged out, cookie cleared")
        return response

    @app.get("/app", response_class=HTMLResponse)
    async def app_root(request: Request):
        """Redirect authenticated app users to the upload workspace."""

        await get_current_active_user(request)
        return RedirectResponse(url="/app/upload", status_code=status.HTTP_307_TEMPORARY_REDIRECT)

    @app.get("/app/upload", response_class=HTMLResponse)
    async def app_upload_page(request: Request):
        """Serve the prototype-modeled upload and process page."""

        config, _, _, _, _ = get_dependencies()
        return await render_app_page(
            request,
            "upload_process.html",
            page_title="Upload & Process",
            page_subtitle="Upload PDF files to split, extract data, and review results.",
            active_nav="upload",
            max_upload_mb=config.get("web.max_upload_mb", config.get("ui.max_upload_mb", 50)),
            max_upload_files=config.get("web.max_upload_files", 20),
            max_upload_request_mb=config.get("web.max_upload_request_mb", 200),
        )

    @app.get("/app/processing", response_class=HTMLResponse)
    async def app_processing_page(request: Request):
        """Serve the processing overview page."""

        return await render_app_page(
            request,
            "processing_overview.html",
            page_title="Processing Overview",
            page_subtitle="Track splitting, extraction, review, and completion state.",
            active_nav="reports",
        )

    @app.get("/app/batches/{batch_id}/split-results", response_class=HTMLResponse)
    async def app_split_results_page(request: Request, batch_id: str):
        """Serve split results for a batch."""

        return await render_app_page(
            request,
            "split_results.html",
            page_title="Split Results",
            page_subtitle="Inspect source PDFs and generated child documents.",
            active_nav="reports",
            batch_id=batch_id,
        )

    @app.get("/app/batches/{batch_id}", response_class=HTMLResponse)
    async def app_batch_processing_page(request: Request, batch_id: str):
        """Serve processing overview scoped to one batch."""

        return await render_app_page(
            request,
            "processing_overview.html",
            page_title="Processing Overview",
            page_subtitle="Track splitting, extraction, review, and completion state.",
            active_nav="reports",
            batch_id=batch_id,
        )

    @app.get("/app/documents/{document_id}/extraction", response_class=HTMLResponse)
    async def app_extraction_results_page(request: Request, document_id: str):
        """Serve persisted extraction results for one document."""

        return await render_app_page(
            request,
            "extraction_results.html",
            page_title="Extraction Results",
            page_subtitle="Inspect extracted fields and confidence values.",
            active_nav="reports",
            document_id=document_id,
        )

    @app.get("/app/review", response_class=HTMLResponse)
    async def app_review_queue_page(request: Request):
        """Serve the review queue page."""

        return await render_app_page(
            request,
            "review_queue.html",
            page_title="Review Queue",
            page_subtitle="Work documents that require human review.",
            active_nav="review",
        )

    @app.get("/app/failures", response_class=HTMLResponse)
    async def app_failures_page(request: Request):
        """Serve the fatal failure queue page."""

        return await render_app_page(
            request,
            "failures.html",
            page_title="Failures",
            page_subtitle="Inspect failed documents and source PDFs before re-ingestion.",
            active_nav="failures",
        )

    @app.get("/app/review/{review_item_id}", response_class=HTMLResponse)
    async def app_human_review_page(request: Request, review_item_id: str):
        """Serve the human review workspace."""
        if not await get_current_user(request):
            return RedirectResponse(url="/login", status_code=303)
        from modules.db.connection import managed_connect
        from modules.db.repositories import ReviewRepository
        with managed_connect(config) as conn:
            item = ReviewRepository(conn).get(review_item_id)
        manual = bool(item and item.get("review_kind") == "manual_split")
        return await render_app_page(
            request,
            "manual_split_review.html" if manual else "human_review.html",
            page_title="Manual Split" if manual else "Human Review",
            page_subtitle="Choose the page boundaries for this document." if manual else "Review source PDF content and corrected field values.",
            active_nav="review",
            review_item_id=review_item_id,
        )

    @app.get("/app/reports", response_class=HTMLResponse)
    async def app_reports_page(request: Request):
        """Serve the operator reports page."""

        return await render_app_page(
            request,
            "reports.html",
            page_title="Batches & Reports",
            page_subtitle="Review processing and review activity.",
            active_nav="reports",
        )

    @app.get("/app/settings/validation", response_class=HTMLResponse)
    async def app_config_validation_page(request: Request):
        """Serve the admin validation center page."""

        return await render_app_page(
            request,
            "config_validation.html",
            page_title="Configuration Checks",
            page_subtitle="Review configuration, schema, and pipeline findings.",
            active_nav="validation",
            admin_required=True,
        )

    @app.get("/app/schemas", response_class=HTMLResponse)
    async def app_schema_editor_page(request: Request):
        """Serve the admin schema editor page."""

        return await render_app_page(
            request,
            "schema_editor.html",
            page_title="Review Forms",
            page_subtitle="Manage forms used by operators to review extracted document data.",
            active_nav="schemas",
            admin_required=True,
        )

    @app.get("/app/schemas/{schema_name}", response_class=HTMLResponse)
    async def app_named_schema_editor_page(request: Request, schema_name: str):
        """Serve the admin schema editor page for one schema."""

        return await render_app_page(
            request,
            "schema_editor.html",
            page_title="Review Form Editor",
            page_subtitle="Manage forms used by operators to review extracted document data.",
            active_nav="schemas",
            admin_required=True,
            schema_name=schema_name,
        )

    @app.get("/app/admin", response_class=HTMLResponse)
    async def app_admin_dashboard_page(request: Request):
        """Serve the admin dashboard."""

        return await render_app_page(
            request,
            "admin_dashboard.html",
            page_title="Overview & Settings",
            page_subtitle="Configuration health and governance overview.",
            active_nav="admin_home",
            admin_required=True,
        )

    @app.get("/app/admin/users", response_class=HTMLResponse)
    async def app_admin_users_page(request: Request):
        """Serve fixed-user password management."""
        return await render_app_page(
            request,
            "admin_users.html",
            page_title="Account Passwords",
            page_subtitle="Change passwords for the admin and operator accounts.",
            active_nav="users",
            admin_required=True,
        )

    @app.get("/app/admin/watch-folders", response_class=HTMLResponse)
    async def app_watch_folders_page(request: Request):
        """Serve independent watch-folder administration."""
        return await render_app_page(
            request, "watch_folders.html", page_title="Watch Folders",
            page_subtitle="Route incoming PDFs to published pipeline versions.",
            active_nav="watch_folders", admin_required=True,
        )

    @app.get("/app/admin/pipeline", response_class=HTMLResponse)
    async def app_pipeline_config_page(request: Request):
        """Serve the admin pipeline configuration page."""

        return await render_app_page(
            request,
            "pipeline_config.html",
            page_title="Pipelines",
            page_subtitle="Configure task order, enablement, and parameters.",
            active_nav="pipeline",
            admin_required=True,
        )

    @app.get("/app/admin/tasks", response_class=HTMLResponse)
    async def app_task_catalog_page(request: Request):
        """Serve the admin task catalog page."""

        return await render_app_page(
            request,
            "task_catalog.html",
            page_title="Task Catalog",
            page_subtitle="Inspect available workflow task classes.",
            active_nav="tasks",
            admin_required=True,
        )

    @app.get("/app/admin/review-gate")
    async def app_review_gate_rules_page(request: Request):
        """Redirect the demoted review gate settings page to Pipeline."""

        return await redirect_admin_config_to_pipeline(request)

    @app.get("/app/admin/split")
    async def app_split_settings_page(request: Request):
        """Redirect the demoted split settings page to Pipeline."""

        return await redirect_admin_config_to_pipeline(request)

    @app.get("/app/admin/audit", response_class=HTMLResponse)
    async def app_admin_audit_page(request: Request):
        """Serve the admin audit history page."""

        return await render_app_page(
            request,
            "admin_audit.html",
            page_title="Admin Audit Log",
            page_subtitle="Inspect configuration and governance events.",
            active_nav="audit",
            admin_required=True,
        )

    # Exception handler for authentication redirects
    from fastapi.responses import JSONResponse

    @app.exception_handler(HTTPException)
    async def http_exception_handler(request: Request, exc: HTTPException):
        """Custom handler to redirect to login on specific auth errors.

        For auth-related redirects we still return a redirect response and clear
        cookies where appropriate. For other HTTPExceptions (e.g. API errors)
        return a proper JSON response so API clients and tests receive a normal
        HTTP response instead of causing the exception to bubble up.

        HTTP Error Codes:
            - 307: Authentication required, redirects to login page
            - 400: Bad request (e.g., invalid input parameters)
            - 401: Authentication failed or token invalid
            - 404: Resource not found
            - 500: Internal server error
        """
        # Preserve the existing redirect handling for auth redirects
        if exc.status_code == status.HTTP_307_TEMPORARY_REDIRECT and exc.headers and exc.headers.get("Location") == "/login":
            response = RedirectResponse(url="/login", status_code=status.HTTP_307_TEMPORARY_REDIRECT)
            # Clear cookie when redirecting due to token/credentials issues
            if isinstance(exc.detail, str) and ("token" in exc.detail.lower() or "credentials" in exc.detail.lower() or "authenticated" in exc.detail.lower()):
                response.delete_cookie("access_token")
                response.delete_cookie(CSRF_COOKIE_NAME)
            return response

        # For API usage and tests, return a JSON response with the same status and detail
        detail = exc.detail if exc.detail is not None else ""
        content = {"detail": detail}
        return JSONResponse(status_code=exc.status_code or 500, content=content)

    # API Router
    app.include_router(build_router())

    return app


# Uvicorn entry helper for main.py / exposed ASGI application
app = create_app()
