"""
Dependency injection container for AI service components.
"""
from typing import Dict, Type, TypeVar, Optional, Any
from abc import ABC

T = TypeVar('T')


class DependencyContainer:
    """Simple dependency injection container."""
    
    def __init__(self):
        self._services: Dict[Type, Any] = {}
        self._singletons: Dict[Type, Any] = {}
        self._factories: Dict[Type, callable] = {}
    
    def register_singleton(self, interface: Type[T], implementation: T) -> None:
        """Register a singleton instance."""
        self._singletons[interface] = implementation
    
    def register_factory(self, interface: Type[T], factory: callable) -> None:
        """Register a factory function for creating instances."""
        self._factories[interface] = factory
    
    def register_transient(self, interface: Type[T], implementation_class: Type[T]) -> None:
        """Register a transient service (new instance each time)."""
        self._services[interface] = implementation_class
    
    def get(self, interface: Type[T]) -> T:
        """Get an instance of the requested interface."""
        # Check singletons first
        if interface in self._singletons:
            return self._singletons[interface]
        
        # Check factories
        if interface in self._factories:
            instance = self._factories[interface]()
            return instance
        
        # Check transient services
        if interface in self._services:
            implementation_class = self._services[interface]
            return implementation_class()
        
        raise ValueError(f"No registration found for {interface}")
    
    def create_scope(self) -> 'DependencyContainer':
        """Create a new scope inheriting from this container."""
        new_container = DependencyContainer()
        new_container._services = self._services.copy()
        new_container._singletons = self._singletons.copy()
        new_container._factories = self._factories.copy()
        return new_container


# Global container instance
_container = DependencyContainer()


def get_container() -> DependencyContainer:
    """Get the global dependency container."""
    return _container


def configure_container(container: DependencyContainer) -> None:
    """Configure the dependency container with all services."""
    # This will be called during application startup
    # Services will be registered here
    pass