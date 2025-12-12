# database.py
from pymongo import MongoClient, ASCENDING
from config import config
import logging

logger = logging.getLogger(__name__)

class Database:
    _instance = None
    _client = None
    _db = None
    
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super(Database, cls).__new__(cls)
        return cls._instance
    
    def connect(self):
        """Establish MongoDB connection"""
        if self._client is None:
            try:
                self._client = MongoClient(config.MONGODB_URI)
                self._db = self._client[config.DATABASE_NAME]
                self._create_indexes()
                logger.info("MongoDB connected successfully")
            except Exception as e:
                logger.error(f"MongoDB connection failed: {e}")
                raise
    
    def _create_indexes(self):
        """Create necessary indexes"""
        # Organizations
        self._db.organizations.create_index([("email", ASCENDING)], unique=True)
        
        # Key Pairs
        self._db.key_pairs.create_index([("org_id", ASCENDING)], unique=True)
        
        # Certificates
        self._db.certificates.create_index([("org_id", ASCENDING)])
        self._db.certificates.create_index([("serial_number", ASCENDING)], unique=True)
        
        # Signed Documents
        self._db.signed_documents.create_index([("org_id", ASCENDING)])
        self._db.signed_documents.create_index([("signed_at", ASCENDING)])
    
    @property
    def db(self):
        if self._db is None:
            self.connect()
        return self._db
    
    def close(self):
        if self._client:
            self._client.close()
            logger.info("MongoDB connection closed")

# Global database instance
db = Database()