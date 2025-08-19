"""
Performance Optimizer for Maestro Pipeline
Adaptive performance optimization with intelligent caching and resource management
"""

import psutil
import time
import threading
import pickle
import os
import hashlib
from typing import Dict, Any, Optional, Callable, Tuple
from cachetools import LRUCache
from functools import wraps
import config
import logging

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class PerformanceOptimizer:
    """Adaptive performance optimization for pipeline operations"""
    
    def __init__(self, cache_size_mb: int = 500, profiling_interval: int = 30):
        """
        Initialize Performance Optimizer
        
        Args:
            cache_size_mb: Maximum cache size in megabytes
            profiling_interval: Seconds between system profiles
        """
        self.cache_size_mb = cache_size_mb
        self.profiling_interval = profiling_interval
        
        # Convert MB to approximate number of items (assuming 1MB avg per item)
        cache_maxsize = max(cache_size_mb, 10)  # At least 10 items
        self.cache = LRUCache(maxsize=cache_maxsize)
        
        # Performance metrics
        self.metrics = {
            'cache_hits': 0,
            'cache_misses': 0,
            'total_operations': 0,
            'avg_operation_time': 0.0,
            'peak_memory_usage': 0.0,
            'cpu_usage_history': []
        }
        
        # System resource tracking
        self.system_profile = {}
        self.batch_sizes = {
            'pdf_processing': 3,      # Conservative default
            'feature_extraction': 5,  # Moderate default
            'musicxml_validation': 10 # Higher throughput
        }
        
        # Performance monitoring
        self.monitoring_enabled = True
        self.monitor_thread = None
        self._start_monitoring()
        
        logger.info(f"PerformanceOptimizer initialized: cache_size={cache_size_mb}MB, "
                   f"profiling_interval={profiling_interval}s")
    
    def profile_system_resources(self) -> Dict[str, Any]:
        """
        Profile current system resources
        
        Returns:
            Dict with CPU, memory, disk, and performance metrics
        """
        try:
            # CPU information
            cpu_percent = psutil.cpu_percent(interval=1.0)
            cpu_count = psutil.cpu_count()
            cpu_freq = psutil.cpu_freq()
            
            # Memory information
            memory = psutil.virtual_memory()
            
            # Disk information for project directory
            disk_usage = psutil.disk_usage(config.PROJECT_ROOT)
            
            # Network (if available)
            network_io = psutil.net_io_counters()
            
            profile = {
                'timestamp': time.time(),
                'cpu': {
                    'percent': cpu_percent,
                    'count': cpu_count,
                    'frequency_mhz': cpu_freq.current if cpu_freq else None
                },
                'memory': {
                    'total_gb': round(memory.total / (1024**3), 2),
                    'available_gb': round(memory.available / (1024**3), 2),
                    'percent_used': memory.percent,
                    'free_gb': round(memory.free / (1024**3), 2)
                },
                'disk': {
                    'total_gb': round(disk_usage.total / (1024**3), 2),
                    'free_gb': round(disk_usage.free / (1024**3), 2),
                    'percent_used': round((disk_usage.used / disk_usage.total) * 100, 1)
                },
                'network': {
                    'bytes_sent': network_io.bytes_sent,
                    'bytes_recv': network_io.bytes_recv
                } if network_io else None
            }
            
            self.system_profile = profile
            
            # Track CPU usage history for trend analysis
            self.metrics['cpu_usage_history'].append(cpu_percent)
            if len(self.metrics['cpu_usage_history']) > 100:  # Keep last 100 readings
                self.metrics['cpu_usage_history'].pop(0)
            
            # Update peak memory usage
            current_memory_gb = profile['memory']['total_gb'] - profile['memory']['available_gb']
            if current_memory_gb > self.metrics['peak_memory_usage']:
                self.metrics['peak_memory_usage'] = current_memory_gb
            
            return profile
            
        except Exception as e:
            logger.error(f"Error profiling system resources: {e}")
            return {}
    
    def optimize_batch_size(self, operation_type: str, current_load: Optional[float] = None) -> int:
        """
        Calculate optimal batch size based on system resources
        
        Args:
            operation_type: Type of operation ('pdf_processing', 'feature_extraction', etc.)
            current_load: Optional current CPU load override
            
        Returns:
            Optimal batch size for the operation
        """
        try:
            # Get current system load
            if current_load is None:
                profile = self.profile_system_resources()
                current_load = profile.get('cpu', {}).get('percent', 50.0)
            
            # Get available memory
            memory_available_gb = self.system_profile.get('memory', {}).get('available_gb', 4.0)
            
            # Base batch sizes
            base_size = self.batch_sizes.get(operation_type, 5)
            
            # Adjust based on CPU load
            if current_load > 80:
                cpu_factor = 0.5  # Reduce batch size significantly
            elif current_load > 60:
                cpu_factor = 0.7  # Reduce batch size moderately  
            elif current_load < 30:
                cpu_factor = 1.5  # Increase batch size
            else:
                cpu_factor = 1.0  # Keep current size
            
            # Adjust based on available memory
            if memory_available_gb > 8:
                memory_factor = 1.5
            elif memory_available_gb > 4:
                memory_factor = 1.0
            elif memory_available_gb > 2:
                memory_factor = 0.7
            else:
                memory_factor = 0.5
            
            # Calculate optimized batch size
            optimized_size = int(base_size * cpu_factor * memory_factor)
            
            # Apply reasonable bounds
            min_size = 1
            max_size = {
                'pdf_processing': 8,      # PDF processing is resource intensive
                'feature_extraction': 15, # Feature extraction moderate
                'musicxml_validation': 25 # Validation is lighter
            }.get(operation_type, 10)
            
            optimized_size = max(min_size, min(optimized_size, max_size))
            
            # Update tracked batch size
            self.batch_sizes[operation_type] = optimized_size
            
            logger.debug(f"Optimized batch size for {operation_type}: {optimized_size} "
                        f"(CPU: {current_load}%, Memory: {memory_available_gb}GB)")
            
            return optimized_size
            
        except Exception as e:
            logger.error(f"Error optimizing batch size for {operation_type}: {e}")
            return self.batch_sizes.get(operation_type, 5)
    
    def _generate_cache_key(self, func_name: str, args: tuple, kwargs: dict) -> str:
        """Generate unique cache key for function call"""
        try:
            # Create a hashable representation
            key_data = {
                'function': func_name,
                'args': args,
                'kwargs': sorted(kwargs.items()) if kwargs else None
            }
            
            # Generate hash
            key_str = str(key_data)
            return hashlib.md5(key_str.encode()).hexdigest()
            
        except Exception as e:
            logger.error(f"Error generating cache key: {e}")
            return f"{func_name}_{hash(args)}_{hash(tuple(kwargs.items()) if kwargs else ())}"
    
    def cached_operation(self, cache_timeout: Optional[int] = None):
        """
        Decorator for caching operation results
        
        Args:
            cache_timeout: Optional timeout in seconds (not implemented in LRU)
        """
        def decorator(func: Callable) -> Callable:
            @wraps(func)
            def wrapper(*args, **kwargs):
                # Generate cache key
                cache_key = self._generate_cache_key(func.__name__, args, kwargs)
                
                # Check cache first
                if cache_key in self.cache:
                    self.metrics['cache_hits'] += 1
                    self.metrics['total_operations'] += 1
                    logger.debug(f"Cache HIT for {func.__name__}")
                    return self.cache[cache_key]
                
                # Cache miss - execute function
                start_time = time.time()
                try:
                    result = func(*args, **kwargs)
                    
                    # Store in cache
                    self.cache[cache_key] = result
                    self.metrics['cache_misses'] += 1
                    
                    # Update performance metrics
                    execution_time = time.time() - start_time
                    self._update_performance_metrics(execution_time)
                    
                    logger.debug(f"Cache MISS for {func.__name__} (executed in {execution_time:.3f}s)")
                    return result
                    
                except Exception as e:
                    logger.error(f"Error executing cached operation {func.__name__}: {e}")
                    raise
            
            return wrapper
        return decorator
    
    def _update_performance_metrics(self, execution_time: float):
        """Update performance metrics with new execution time"""
        self.metrics['total_operations'] += 1
        
        # Update rolling average
        total_ops = self.metrics['total_operations']
        current_avg = self.metrics['avg_operation_time']
        self.metrics['avg_operation_time'] = ((current_avg * (total_ops - 1)) + execution_time) / total_ops
    
    def clear_cache(self, pattern: Optional[str] = None):
        """
        Clear cache entirely or by pattern
        
        Args:
            pattern: Optional pattern to match keys (not implemented)
        """
        if pattern:
            # Pattern-based clearing not implemented with LRUCache
            logger.warning("Pattern-based cache clearing not implemented")
        else:
            self.cache.clear()
            logger.info("Cache cleared completely")
    
    def get_cache_stats(self) -> Dict[str, Any]:
        """Get cache performance statistics"""
        total_requests = self.metrics['cache_hits'] + self.metrics['cache_misses']
        hit_ratio = (self.metrics['cache_hits'] / total_requests) if total_requests > 0 else 0.0
        
        return {
            'cache_size': len(self.cache),
            'cache_hits': self.metrics['cache_hits'],
            'cache_misses': self.metrics['cache_misses'],
            'hit_ratio': round(hit_ratio, 3),
            'total_operations': self.metrics['total_operations'],
            'avg_operation_time': round(self.metrics['avg_operation_time'], 3)
        }
    
    def monitor_performance_metrics(self) -> Dict[str, Any]:
        """
        Get comprehensive performance monitoring data
        
        Returns:
            Dict with current system metrics and optimization recommendations
        """
        try:
            # Get current system profile
            current_profile = self.profile_system_resources()
            
            # Calculate CPU usage trend
            cpu_history = self.metrics['cpu_usage_history']
            cpu_trend = 'stable'
            if len(cpu_history) >= 10:
                recent_avg = sum(cpu_history[-5:]) / 5
                older_avg = sum(cpu_history[-10:-5]) / 5
                if recent_avg > older_avg + 10:
                    cpu_trend = 'increasing'
                elif recent_avg < older_avg - 10:
                    cpu_trend = 'decreasing'
            
            # Get cache statistics
            cache_stats = self.get_cache_stats()
            
            # Generate recommendations
            recommendations = []
            
            if current_profile.get('cpu', {}).get('percent', 0) > 85:
                recommendations.append("High CPU usage - consider reducing batch sizes")
            
            if current_profile.get('memory', {}).get('percent_used', 0) > 90:
                recommendations.append("High memory usage - consider clearing cache or reducing operations")
            
            if cache_stats['hit_ratio'] < 0.5 and cache_stats['total_operations'] > 10:
                recommendations.append("Low cache hit ratio - operations may not be repeatable")
            
            if len(cpu_history) > 20 and sum(cpu_history[-10:]) / 10 > 70:
                recommendations.append("Sustained high CPU - consider scaling or optimization")
            
            return {
                'timestamp': current_profile.get('timestamp', time.time()),
                'system_profile': current_profile,
                'performance_metrics': {
                    'cpu_trend': cpu_trend,
                    'peak_memory_gb': self.metrics['peak_memory_usage'],
                    'avg_operation_time': self.metrics['avg_operation_time'],
                    'total_operations': self.metrics['total_operations']
                },
                'cache_stats': cache_stats,
                'batch_sizes': self.batch_sizes.copy(),
                'recommendations': recommendations
            }
            
        except Exception as e:
            logger.error(f"Error monitoring performance metrics: {e}")
            return {'error': str(e), 'timestamp': time.time()}
    
    def _start_monitoring(self):
        """Start background performance monitoring"""
        def monitor_loop():
            while self.monitoring_enabled:
                try:
                    self.profile_system_resources()
                    time.sleep(self.profiling_interval)
                except Exception as e:
                    logger.error(f"Error in monitoring loop: {e}")
                    time.sleep(self.profiling_interval)
        
        if self.monitor_thread is None or not self.monitor_thread.is_alive():
            self.monitor_thread = threading.Thread(target=monitor_loop, daemon=True)
            self.monitor_thread.start()
            logger.info("Performance monitoring started")
    
    def stop_monitoring(self):
        """Stop background performance monitoring"""
        self.monitoring_enabled = False
        if self.monitor_thread:
            self.monitor_thread.join(timeout=5.0)
        logger.info("Performance monitoring stopped")
    
    def get_optimization_report(self) -> Dict[str, Any]:
        """
        Generate comprehensive optimization report
        
        Returns:
            Dict with performance analysis and optimization suggestions
        """
        try:
            metrics = self.monitor_performance_metrics()
            
            # Analyze performance trends
            analysis = {
                'overall_health': 'good',
                'bottlenecks': [],
                'optimizations': [],
                'resource_efficiency': 'normal'
            }
            
            # Check system health
            system = metrics.get('system_profile', {})
            cpu_usage = system.get('cpu', {}).get('percent', 0)
            memory_usage = system.get('memory', {}).get('percent_used', 0)
            
            if cpu_usage > 90:
                analysis['overall_health'] = 'critical'
                analysis['bottlenecks'].append('CPU overload')
            elif cpu_usage > 75:
                analysis['overall_health'] = 'warning'
                analysis['bottlenecks'].append('High CPU usage')
            
            if memory_usage > 95:
                analysis['overall_health'] = 'critical'
                analysis['bottlenecks'].append('Memory exhaustion')
            elif memory_usage > 85:
                analysis['overall_health'] = 'warning'
                analysis['bottlenecks'].append('High memory usage')
            
            # Check cache efficiency
            cache_stats = metrics.get('cache_stats', {})
            hit_ratio = cache_stats.get('hit_ratio', 0)
            
            if hit_ratio > 0.8:
                analysis['resource_efficiency'] = 'excellent'
            elif hit_ratio > 0.6:
                analysis['resource_efficiency'] = 'good'
            elif hit_ratio < 0.3:
                analysis['resource_efficiency'] = 'poor'
                analysis['optimizations'].append('Improve cache strategy')
            
            # Generate specific optimizations
            if cpu_usage > 70:
                analysis['optimizations'].append('Reduce batch sizes for CPU-intensive operations')
            
            if memory_usage > 80:
                analysis['optimizations'].append('Clear cache more frequently')
                analysis['optimizations'].append('Reduce cache size')
            
            if metrics.get('performance_metrics', {}).get('avg_operation_time', 0) > 2.0:
                analysis['optimizations'].append('Profile slow operations for optimization')
            
            return {
                'timestamp': time.time(),
                'metrics': metrics,
                'analysis': analysis,
                'summary': {
                    'health_status': analysis['overall_health'],
                    'cache_hit_ratio': hit_ratio,
                    'cpu_usage_percent': cpu_usage,
                    'memory_usage_percent': memory_usage,
                    'active_optimizations': len(analysis['optimizations'])
                }
            }
            
        except Exception as e:
            logger.error(f"Error generating optimization report: {e}")
            return {'error': str(e), 'timestamp': time.time()}

# Global instance for easy access
_performance_optimizer = None

def get_performance_optimizer() -> PerformanceOptimizer:
    """Get global performance optimizer instance"""
    global _performance_optimizer
    if _performance_optimizer is None:
        _performance_optimizer = PerformanceOptimizer()
    return _performance_optimizer

# Convenience decorators
def cached(timeout: Optional[int] = None):
    """Convenience decorator for caching operations"""
    return get_performance_optimizer().cached_operation(timeout)

def optimize_batch_for(operation_type: str) -> int:
    """Convenience function to get optimized batch size"""
    return get_performance_optimizer().optimize_batch_size(operation_type)

if __name__ == "__main__":
    # Test the performance optimizer
    optimizer = PerformanceOptimizer()
    
    print("System Profile:")
    profile = optimizer.profile_system_resources()
    for key, value in profile.items():
        print(f"  {key}: {value}")
    
    print(f"\nOptimal batch sizes:")
    for operation in ['pdf_processing', 'feature_extraction', 'musicxml_validation']:
        size = optimizer.optimize_batch_size(operation)
        print(f"  {operation}: {size}")
    
    print(f"\nPerformance Report:")
    report = optimizer.get_optimization_report()
    print(f"  Health: {report['summary']['health_status']}")
    print(f"  CPU Usage: {report['summary']['cpu_usage_percent']}%")
    print(f"  Memory Usage: {report['summary']['memory_usage_percent']}%")
    
    optimizer.stop_monitoring()
