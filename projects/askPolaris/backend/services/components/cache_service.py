"""
Caching service with Redis integration and fallback to in-memory cache.
"""
import asyncio
import json
import logging
from typing import Any, Optional, Dict
from datetime import datetime, timedelta
import hashlib

try:
    import redis.asyncio as redis
    REDIS_AVAILABLE = True
    RedisType = redis.Redis
except ImportError:
    REDIS_AVAILABLE = False
    redis = None
    RedisType = Any  # Fallback type when redis is not available

from ..interfaces.base import ICacheService


logger = logging.getLogger(__name__)


class InMemoryCache:
    """Simple in-memory cache with TTL support."""
    
    def __init__(self):
        self._cache: Dict[str, tuple] = {}  # key -> (value, expiry_time)
        self._lock = asyncio.Lock()
    
    async def get(self, key: str) -> Optional[Any]:
        async with self._lock:
            if key in self._cache:
                value, expiry_time = self._cache[key]
                if expiry_time is None or datetime.now() < expiry_time:
                    return value
                else:
                    # Expired, remove it
                    del self._cache[key]
            return None
    
    async def set(self, key: str, value: Any, ttl_seconds: Optional[int] = None) -> None:
        async with self._lock:
            expiry_time = None
            if ttl_seconds:
                expiry_time = datetime.now() + timedelta(seconds=ttl_seconds)
            self._cache[key] = (value, expiry_time)
    
    async def delete(self, key: str) -> None:
        async with self._lock:
            self._cache.pop(key, None)
    
    async def clear_expired(self) -> None:
        """Clear expired entries."""
        async with self._lock:
            now = datetime.now()
            expired_keys = [
                key for key, (_, expiry_time) in self._cache.items()
                if expiry_time is not None and now >= expiry_time
            ]
            for key in expired_keys:
                del self._cache[key]


class RedisCacheService(ICacheService):
    """Redis-based cache service."""
    
    def __init__(self, redis_url: str = "redis://localhost:6379", 
                 key_prefix: str = "askorb:"):
        self.redis_url = redis_url
        self.key_prefix = key_prefix
        self._redis_client = None
        self._fallback_cache = InMemoryCache()
        self._use_fallback = False
    
    async def _get_redis_client(self) -> Optional[RedisType]:
        """Get Redis client, creating if needed."""
        if not REDIS_AVAILABLE:
            return None
        
        if self._redis_client is None:
            try:
                self._redis_client = redis.from_url(self.redis_url)
                # Test connection
                await self._redis_client.ping()
                logger.info("Redis connection established")
            except Exception as e:
                logger.warning(f"Redis connection failed: {e}. Using fallback cache.")
                self._use_fallback = True
                return None
        
        return self._redis_client
    
    def _make_key(self, key: str) -> str:
        """Add prefix to key."""
        return f"{self.key_prefix}{key}"
    
    async def get(self, key: str) -> Optional[Any]:
        """Get value from cache."""
        try:
            if self._use_fallback:
                return await self._fallback_cache.get(key)
            
            redis_client = await self._get_redis_client()
            if redis_client is None:
                return await self._fallback_cache.get(key)
            
            value = await redis_client.get(self._make_key(key))
            if value is not None:
                return json.loads(value)
            return None
            
        except Exception as e:
            logger.error(f"Error getting from cache: {e}")
            # Try fallback
            return await self._fallback_cache.get(key)
    
    async def set(self, key: str, value: Any, ttl_seconds: Optional[int] = None) -> None:
        """Set value in cache with optional TTL."""
        try:
            if self._use_fallback:
                await self._fallback_cache.set(key, value, ttl_seconds)
                return
            
            redis_client = await self._get_redis_client()
            if redis_client is None:
                await self._fallback_cache.set(key, value, ttl_seconds)
                return
            
            serialized_value = json.dumps(value, default=str)
            await redis_client.set(
                self._make_key(key), 
                serialized_value, 
                ex=ttl_seconds
            )
            
        except Exception as e:
            logger.error(f"Error setting in cache: {e}")
            # Try fallback
            await self._fallback_cache.set(key, value, ttl_seconds)
    
    async def delete(self, key: str) -> None:
        """Delete key from cache."""
        try:
            if self._use_fallback:
                await self._fallback_cache.delete(key)
                return
            
            redis_client = await self._get_redis_client()
            if redis_client is None:
                await self._fallback_cache.delete(key)
                return
            
            await redis_client.delete(self._make_key(key))
            
        except Exception as e:
            logger.error(f"Error deleting from cache: {e}")
            # Try fallback
            await self._fallback_cache.delete(key)
    
    async def close(self) -> None:
        """Close Redis connection."""
        if self._redis_client:
            await self._redis_client.close()


class CachedService:
    """Base class for services that use caching."""
    
    def __init__(self, cache_service: ICacheService):
        self.cache = cache_service
    
    def make_cache_key(self, prefix: str, *args) -> str:
        """Create a cache key from arguments."""
        # Create a hash of the arguments for consistent keys
        key_parts = [str(arg) for arg in args]
        key_string = "|".join(key_parts)
        key_hash = hashlib.md5(key_string.encode()).hexdigest()[:8]
        return f"{prefix}:{key_hash}"
    
    async def get_or_set(self, key: str, factory, ttl_seconds: Optional[int] = None) -> Any:
        """Get from cache or set using factory function."""
        # Try to get from cache
        cached_value = await self.cache.get(key)
        if cached_value is not None:
            return cached_value
        
        # Generate new value
        if asyncio.iscoroutinefunction(factory):
            value = await factory()
        else:
            value = factory()
            # Check if the result is a coroutine and await it
            if asyncio.iscoroutine(value):
                value = await value
        
        # Cache the value
        await self.cache.set(key, value, ttl_seconds)
        return value


class CacheKeyBuilder:
    """Helper class for building consistent cache keys."""
    
    @staticmethod
    def user_profile_key(user_id: str) -> str:
        return f"user_profile:{user_id}"
    
    @staticmethod
    def cohort_data_key(user_id: str, issue_category: Optional[str] = None) -> str:
        category_part = issue_category or "all"
        return f"cohort_data:{user_id}:{category_part}"
    
    @staticmethod
    def search_results_key(query: str, session_id: Optional[str] = None) -> str:
        session_part = session_id or "general"
        query_hash = hashlib.md5(query.encode()).hexdigest()[:8]
        return f"search_results:{session_part}:{query_hash}"
    
    @staticmethod
    def dspy_prediction_key(signature_name: str, inputs: Dict[str, Any]) -> str:
        inputs_str = json.dumps(inputs, sort_keys=True, default=str)
        inputs_hash = hashlib.md5(inputs_str.encode()).hexdigest()[:8]
        return f"dspy_prediction:{signature_name}:{inputs_hash}"
    
    @staticmethod
    def conversation_analysis_key(conversation_history: list) -> str:
        # Create hash of conversation history
        history_str = json.dumps(conversation_history, sort_keys=True, default=str)
        history_hash = hashlib.md5(history_str.encode()).hexdigest()[:8]
        return f"conversation_analysis:{history_hash}"


# Default cache configurations
DEFAULT_CACHE_TTLS = {
    "user_profile": 300,        # 5 minutes
    "cohort_data": 600,         # 10 minutes
    "search_results": 180,      # 3 minutes
    "dspy_prediction": 3600,    # 1 hour
    "conversation_analysis": 120 # 2 minutes
}


def create_cache_service(redis_url: Optional[str] = None) -> ICacheService:
    """Factory function for creating cache service."""
    if redis_url and REDIS_AVAILABLE:
        return RedisCacheService(redis_url)
    else:
        if not REDIS_AVAILABLE:
            logger.warning("Redis not available, using in-memory cache")
        return InMemoryCacheService()


class InMemoryCacheService(ICacheService):
    """In-memory cache service implementation."""
    
    def __init__(self):
        self._cache = InMemoryCache()
    
    async def get(self, key: str) -> Optional[Any]:
        return await self._cache.get(key)
    
    async def set(self, key: str, value: Any, ttl_seconds: Optional[int] = None) -> None:
        await self._cache.set(key, value, ttl_seconds)
    
    async def delete(self, key: str) -> None:
        await self._cache.delete(key)