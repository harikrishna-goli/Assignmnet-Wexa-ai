"""Query executors for various graph database platforms."""

import os
import logging
from typing import Any

from dotenv import load_dotenv

from .bolt_executor import BoltQueryExecutor
from .arangodb_executor import ArangoDBQueryExecutor
from .surrealdb_executor import SurrealDBQueryExecutor

logger = logging.getLogger(__name__)

__all__ = [
    "BoltQueryExecutor",
    "ArangoDBQueryExecutor",
    "SurrealDBQueryExecutor",
    "create_executor",
]


def create_executor(platform_name: str, platform_config: dict) -> Any:
    """Factory: create the appropriate QueryExecutor for a platform.

    Args:
        platform_name: Name of the platform (cognodb, neo4j_aura, memgraph, arangodb, surrealdb).
        platform_config: Platform configuration dict from config.yaml.

    Returns:
        A QueryExecutor instance connected to the platform.
    """
    load_dotenv()
    ptype = platform_config.get("type", "")

    if ptype == "bolt":
        import neo4j

        # Get connection details from env vars or config
        uri = platform_config.get("uri") or os.environ.get(
            platform_config.get("env_uri", ""), ""
        )
        user = platform_config.get("user") or os.environ.get(
            platform_config.get("env_user", ""), platform_config.get("default_user", "neo4j")
        )
        password = platform_config.get("password") or os.environ.get(
            platform_config.get("env_password", ""), ""
        )

        if not uri:
            raise ValueError(
                f"[{platform_name}] No URI configured. "
                f"Set env var {platform_config.get('env_uri', 'N/A')} or add 'uri' to config."
            )

        logger.info(f"[{platform_name}] Connecting via Bolt to {uri}")
        auth = (user, password) if password else None
        driver = neo4j.GraphDatabase.driver(uri, auth=auth)
        driver.verify_connectivity()
        logger.info(f"[{platform_name}] Connected successfully.")
        return BoltQueryExecutor(driver=driver, platform_name=platform_name)

    elif ptype == "arangodb":
        from arango import ArangoClient

        url = platform_config.get("url", "http://localhost:8529")
        db_name = platform_config.get("db_name", "benchmark")
        user = platform_config.get("user", platform_config.get("default_user", "root"))
        password = os.environ.get(
            platform_config.get("env_password", "ARANGO_ROOT_PASSWORD"),
            platform_config.get("password", "benchmark")
        )

        logger.info(f"[{platform_name}] Connecting to ArangoDB at {url}")
        client = ArangoClient(hosts=url)

        # Ensure database exists
        try:
            sys_db = client.db('_system', username=user, password=password)
            if not sys_db.has_database(db_name):
                sys_db.create_database(db_name)
                logger.info(f"[{platform_name}] Created database '{db_name}'.")
        except Exception as e:
            logger.warning(f"[{platform_name}] Notice checking system database: {e}")

        db = client.db(db_name, username=user, password=password)
        logger.info(f"[{platform_name}] Connected to database '{db_name}'.")
        return ArangoDBQueryExecutor(db=db, platform_name=platform_name)

    elif ptype == "surrealdb":
        uri = os.environ.get(platform_config.get("env_uri", ""), "")
        namespace = os.environ.get(platform_config.get("env_namespace", ""), "benchmark")
        database = os.environ.get(platform_config.get("env_database", ""), "benchmark")
        user = os.environ.get(platform_config.get("env_user", ""), "root")
        password = os.environ.get(platform_config.get("env_password", ""), "")

        if not uri:
            raise ValueError(
                f"[{platform_name}] No URI configured. "
                f"Set env var {platform_config.get('env_uri', 'N/A')}."
            )

        logger.info(f"[{platform_name}] Initializing SurrealDB executor for {uri} (ns={namespace}, db={database})")
        return SurrealDBQueryExecutor(
            uri=uri,
            namespace=namespace,
            database=database,
            user=user,
            password=password,
            platform_name=platform_name,
        )

    else:
        raise ValueError(f"Unknown platform type: '{ptype}' for platform '{platform_name}'")
