from .cognodb_loader import CognoDBLoader
from .neo4j_loader import Neo4jAuraLoader  
from .memgraph_loader import MemgraphLoader
from .arangodb_loader import ArangoDBLoader
from .surrealdb_loader import SurrealDBLoader

LOADER_REGISTRY = {
    'cognodb': CognoDBLoader,
    'neo4j_aura': Neo4jAuraLoader,
    'memgraph': MemgraphLoader,
    'arangodb': ArangoDBLoader,
    'surrealdb': SurrealDBLoader,
}
