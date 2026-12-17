from pathlib import PurePosixPath

from app.detection.models import (
    ParsedChange,
    CategoryAssessment,
    ChangeCategory,
    ChangeDetectionResult,
)


def classify_change(
    parsed_change: ParsedChange,
) -> list[CategoryAssessment]:

    assessments: dict[ChangeCategory, CategoryAssessment] = {}

    path = parsed_change.path.lower().replace("\\", "/")
    filename = PurePosixPath(path).name

    imports = [
        item.lower()
        for item in parsed_change.added_imports
        + parsed_change.removed_imports
    ]

    symbols = [
        item.lower()
        for item in parsed_change.added_symbols
        + parsed_change.removed_symbols
        + parsed_change.modified_symbols
    ]

    def add_assessment(
        category: ChangeCategory,
        confidence: float,
        reason: str,
        evidence: list[str],
    ) -> None:

        existing = assessments.get(category)

        if existing is None:
            assessments[category] = CategoryAssessment(
                category=category,
                confidence=confidence,
                reason=reason,
                evidence=evidence,
            )

        else:
            existing.evidence.extend(
                item for item in evidence
                if item not in existing.evidence
            )

            if confidence > existing.confidence:
                existing.confidence = confidence
                existing.reason = reason

    # --------------------------------------------------
    # API
    # --------------------------------------------------

    if any(
        keyword in path
        for keyword in ["/api/", "/routes/", "/endpoints/"]
    ):
        add_assessment(
            category=ChangeCategory.API,
            confidence=0.95,
            reason="File path indicates API-related functionality",
            evidence=[parsed_change.path],
        )

    elif any(
        keyword in symbols
        for keyword in ["router", "route", "endpoint", "api"]
    ):
        add_assessment(
            category=ChangeCategory.API,
            confidence=0.85,
            reason="Changed symbols indicate API functionality",
            evidence=[
                symbol
                for symbol in symbols
                if symbol in ["router", "route", "endpoint", "api"]
            ],
        )

    # --------------------------------------------------
    # DATABASE
    # --------------------------------------------------

    database_path_keywords = [
        "/database/",
        "/db/",
        "/models/",
        "/migrations/",
    ]

    database_import_keywords = [
        "sqlalchemy",
        "django.db",
        "psycopg",
        "pymysql",
        "sqlite3",
        "mysql",
        "mongodb",
        "pymongo",
    ]

    database_symbol_keywords = [
        "session.add",
        "session.commit",
        "query",
        "create_table",
        "database",
        "db_session",
    ]

    if any(keyword in path for keyword in database_path_keywords):
        add_assessment(
            category=ChangeCategory.DATABASE,
            confidence=0.95,
            reason="File path indicates database-related functionality",
            evidence=[parsed_change.path],
        )

    if any(
        keyword in imported_item
        for imported_item in imports
        for keyword in database_import_keywords
    ):
        add_assessment(
            category=ChangeCategory.DATABASE,
            confidence=0.85,
            reason="Imports indicate database-related functionality",
            evidence=[
                imported_item
                for imported_item in imports
                if any(
                    keyword in imported_item
                    for keyword in database_import_keywords
                )
            ],
        )

    if any(
        keyword in symbol
        for symbol in symbols
        for keyword in database_symbol_keywords
    ):
        add_assessment(
            category=ChangeCategory.DATABASE,
            confidence=0.85,
            reason="Changed symbols indicate database operations",
            evidence=[
                symbol
                for symbol in symbols
                if any(
                    keyword in symbol
                    for keyword in database_symbol_keywords
                )
            ],
        )

    # --------------------------------------------------
    # SECURITY
    # --------------------------------------------------

    security_keywords = [
        "auth",
        "authenticate",
        "authorization",
        "permission",
        "password",
        "token",
        "encrypt",
        "decrypt",
        "security",
        "credential",
    ]

    if any(keyword in path for keyword in security_keywords):
        add_assessment(
            category=ChangeCategory.SECURITY,
            confidence=0.95,
            reason="File path indicates security-related functionality",
            evidence=[parsed_change.path],
        )

    if any(
        keyword in imported_item
        for imported_item in imports
        for keyword in security_keywords
    ):
        add_assessment(
            category=ChangeCategory.SECURITY,
            confidence=0.85,
            reason="Imports indicate security-related functionality",
            evidence=[
                imported_item
                for imported_item in imports
                if any(
                    keyword in imported_item
                    for keyword in security_keywords
                )
            ],
        )

    if any(
        keyword in symbol
        for symbol in symbols
        for keyword in security_keywords
    ):
        add_assessment(
            category=ChangeCategory.SECURITY,
            confidence=0.85,
            reason="Changed symbols indicate security-related functionality",
            evidence=[
                symbol
                for symbol in symbols
                if any(
                    keyword in symbol
                    for keyword in security_keywords
                )
            ],
        )

    # --------------------------------------------------
    # ARCHITECTURE
    # --------------------------------------------------

    architecture_keywords = [
        "/architecture/",
        "/orchestration/",
        "/design/",
    ]

    if any(keyword in path for keyword in architecture_keywords):
        add_assessment(
            category=ChangeCategory.ARCHITECTURE,
            confidence=0.95,
            reason="File path indicates architectural functionality",
            evidence=[parsed_change.path],
        )

    # --------------------------------------------------
    # CONFIGURATION
    # --------------------------------------------------

    configuration_files = [
        ".env",
        "config.py",
        "settings.py",
        "config.json",
        "config.yaml",
        "config.yml",
        "settings.json",
    ]

    if (
        filename in configuration_files
        or "/config/" in path
        or "/configuration/" in path
    ):
        add_assessment(
            category=ChangeCategory.CONFIGURATION,
            confidence=0.95,
            reason="File path indicates configuration functionality",
            evidence=[parsed_change.path],
        )

    # --------------------------------------------------
    # DEPENDENCY
    # --------------------------------------------------

    dependency_files = [
        "requirements.txt",
        "pyproject.toml",
        "package.json",
        "package-lock.json",
        "yarn.lock",
        "pnpm-lock.yaml",
        "poetry.lock",
        "pipfile",
        "pipfile.lock",
        "cargo.toml",
        "cargo.lock",
        "pom.xml",
        "build.gradle",
    ]

    if filename in dependency_files:
        add_assessment(
            category=ChangeCategory.DEPENDENCY,
            confidence=0.95,
            reason="File identifies project dependencies",
            evidence=[parsed_change.path],
        )

    # --------------------------------------------------
    # TESTING
    # --------------------------------------------------

    if (
        "/tests/" in path
        or "/test/" in path
        or filename.startswith("test_")
        or filename.endswith("_test.py")
        or filename.endswith(".spec.ts")
        or filename.endswith(".spec.js")
    ):
        add_assessment(
            category=ChangeCategory.TESTING,
            confidence=0.95,
            reason="File path indicates testing functionality",
            evidence=[parsed_change.path],
        )

    # --------------------------------------------------
    # DOCUMENTATION
    # --------------------------------------------------

    documentation_extensions = [
        ".md",
        ".rst",
        ".txt",
    ]

    if (
        PurePosixPath(filename).suffix in documentation_extensions
        or "/docs/" in path
        or "/documentation/" in path
    ):
        add_assessment(
            category=ChangeCategory.DOCUMENTATION,
            confidence=0.95,
            reason="File path indicates documentation",
            evidence=[parsed_change.path],
        )

    # --------------------------------------------------
    # FRONTEND
    # --------------------------------------------------

    frontend_extensions = [
        ".tsx",
        ".jsx",
        ".css",
        ".scss",
        ".html",
        ".vue",
        ".svelte",
    ]

    if (
        PurePosixPath(filename).suffix in frontend_extensions
        or "/frontend/" in path
        or "/components/" in path
    ):
        add_assessment(
            category=ChangeCategory.FRONTEND,
            confidence=0.95,
            reason="File path indicates frontend functionality",
            evidence=[parsed_change.path],
        )

    # --------------------------------------------------
    # BACKEND
    # --------------------------------------------------

    backend_extensions = [
        ".py",
        ".java",
        ".go",
        ".rs",
    ]

    backend_path_keywords = [
        "/backend/",
        "/services/",
        "/server/",
    ]

    if any(keyword in path for keyword in backend_path_keywords):
        add_assessment(
            category=ChangeCategory.BACKEND,
            confidence=0.95,
            reason="File path indicates backend functionality",
            evidence=[parsed_change.path],
        )

    elif PurePosixPath(filename).suffix in backend_extensions:
        add_assessment(
            category=ChangeCategory.BACKEND,
            confidence=0.55,
            reason="File language is commonly used for backend development",
            evidence=[parsed_change.language or "Unknown language"],
        )

    return list(assessments.values())


