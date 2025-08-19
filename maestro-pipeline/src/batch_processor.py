#!/usr/bin/env python3
"""
Batch Processor for MISSÃO 5 - Intelligent Batch Processing
Handles concurrent PDF processing with load balancing and progress monitoring
"""

import asyncio
import logging
from datetime import datetime
from typing import List, Dict, Optional, Callable
from pathlib import Path
import time

logger = logging.getLogger(__name__)

class BatchProcessor:
    """
    Intelligent batch processor with concurrency control and monitoring
    """
    
    def __init__(self, max_concurrent: int = 3, batch_size: int = 10):
        """
        Initialize batch processor
        
        Args:
            max_concurrent: Maximum concurrent PDF processing
            batch_size: Size of each processing batch
        """
        self.max_concurrent = max_concurrent
        self.batch_size = batch_size
        self.semaphore = asyncio.Semaphore(max_concurrent)
        
        # Progress tracking
        self.total_items = 0
        self.processed_items = 0
        self.successful_items = 0
        self.failed_items = 0
        self.retry_items = 0
        self.start_time = None
        
        # Active processing tracking
        self.active_tasks = {}
        self.completed_results = []
        
        logger.info(f"BatchProcessor initialized: max_concurrent={max_concurrent}, batch_size={batch_size}")
    
    async def process_batch(self, 
                          items: List[Dict], 
                          processor_func: Callable,
                          progress_callback: Optional[Callable] = None) -> Dict:
        """
        Process a batch of items with concurrency control
        
        Args:
            items: List of items to process
            processor_func: Async function to process each item
            progress_callback: Optional callback for progress updates
            
        Returns:
            Dict with batch processing results
        """
        self.total_items = len(items)
        self.processed_items = 0
        self.successful_items = 0
        self.failed_items = 0
        self.retry_items = 0
        self.start_time = datetime.now()
        self.completed_results = []
        
        logger.info(f"🚀 Starting batch processing: {self.total_items} items")
        
        try:
            # Create tasks for all items
            tasks = []
            for i, item in enumerate(items):
                task = asyncio.create_task(
                    self._process_single_item(item, processor_func, i),
                    name=f"item_{i}_{item.get('key', 'unknown')}"
                )
                tasks.append(task)
                self.active_tasks[i] = {
                    'task': task,
                    'item': item,
                    'start_time': None,
                    'status': 'pending'
                }
            
            # Process with progress monitoring
            await self._monitor_progress(tasks, progress_callback)
            
            # Collect results
            results = await asyncio.gather(*tasks, return_exceptions=True)
            
            # Process results
            for i, result in enumerate(results):
                if isinstance(result, Exception):
                    logger.error(f"Task {i} failed with exception: {result}")
                    self.failed_items += 1
                    self.completed_results.append({
                        'item_index': i,
                        'status': 'failed',
                        'error': str(result),
                        'item': items[i]
                    })
                else:
                    self.completed_results.append(result)
                    if result.get('status') == 'success':
                        self.successful_items += 1
                    elif result.get('status') == 'retry':
                        self.retry_items += 1
                    else:
                        self.failed_items += 1
            
            # Generate summary
            duration = datetime.now() - self.start_time
            summary = self._generate_batch_summary(duration)
            
            return {
                'summary': summary,
                'results': self.completed_results,
                'stats': {
                    'total': self.total_items,
                    'successful': self.successful_items,
                    'failed': self.failed_items,
                    'retry': self.retry_items,
                    'duration_seconds': duration.total_seconds(),
                    'items_per_second': self.total_items / duration.total_seconds() if duration.total_seconds() > 0 else 0
                }
            }
            
        except Exception as e:
            logger.error(f"Batch processing error: {e}")
            raise
    
    async def _process_single_item(self, item: Dict, processor_func: Callable, item_index: int) -> Dict:
        """Process a single item with semaphore control"""
        async with self.semaphore:
            try:
                # Update tracking
                self.active_tasks[item_index]['start_time'] = datetime.now()
                self.active_tasks[item_index]['status'] = 'processing'
                
                logger.debug(f"🔄 Processing item {item_index}: {item.get('key', 'unknown')}")
                
                # Process the item
                result = await processor_func(item)
                
                # Update counters
                self.processed_items += 1
                self.active_tasks[item_index]['status'] = 'completed'
                
                # Add metadata
                result['item_index'] = item_index
                result['processing_order'] = self.processed_items
                
                logger.debug(f"✅ Completed item {item_index}: {result.get('status', 'unknown')}")
                
                return result
                
            except Exception as e:
                logger.error(f"❌ Error processing item {item_index}: {e}")
                self.processed_items += 1
                self.active_tasks[item_index]['status'] = 'failed'
                
                return {
                    'item_index': item_index,
                    'status': 'failed',
                    'error': str(e),
                    'item': item
                }
    
    async def _monitor_progress(self, tasks: List[asyncio.Task], progress_callback: Optional[Callable]):
        """Monitor progress and call callback periodically"""
        if not progress_callback:
            return
        
        try:
            while self.processed_items < self.total_items:
                # Calculate progress
                progress = {
                    'processed': self.processed_items,
                    'total': self.total_items,
                    'percentage': (self.processed_items / self.total_items * 100) if self.total_items > 0 else 0,
                    'active_tasks': sum(1 for task_info in self.active_tasks.values() 
                                      if task_info['status'] == 'processing'),
                    'pending_tasks': sum(1 for task_info in self.active_tasks.values() 
                                       if task_info['status'] == 'pending'),
                    'elapsed_time': (datetime.now() - self.start_time).total_seconds() if self.start_time else 0
                }
                
                # Call progress callback
                try:
                    await progress_callback(progress)
                except Exception as e:
                    logger.warning(f"Progress callback error: {e}")
                
                # Wait before next update
                await asyncio.sleep(2)  # Update every 2 seconds
                
        except Exception as e:
            logger.warning(f"Progress monitoring error: {e}")
    
    def _generate_batch_summary(self, duration) -> str:
        """Generate human-readable batch summary"""
        success_rate = (self.successful_items / self.total_items * 100) if self.total_items > 0 else 0
        
        summary = f"""
📊 BATCH PROCESSING SUMMARY
{'='*40}
⏱️  Duration: {duration}
📈 Success Rate: {success_rate:.1f}%
📋 Results:
   • Total: {self.total_items}
   • Successful: {self.successful_items}
   • Failed: {self.failed_items}
   • Retry Needed: {self.retry_items}
   
🚀 Performance:
   • Items/second: {self.total_items / duration.total_seconds():.2f}
   • Concurrent slots: {self.max_concurrent}
   • Batch size: {self.batch_size}
{'='*40}
        """
        
        return summary.strip()
    
    def get_active_status(self) -> Dict:
        """Get current processing status"""
        active_count = sum(1 for task_info in self.active_tasks.values() 
                          if task_info['status'] == 'processing')
        pending_count = sum(1 for task_info in self.active_tasks.values() 
                           if task_info['status'] == 'pending')
        
        return {
            'total_items': self.total_items,
            'processed': self.processed_items,
            'active': active_count,
            'pending': pending_count,
            'successful': self.successful_items,
            'failed': self.failed_items,
            'retry': self.retry_items,
            'progress_percentage': (self.processed_items / self.total_items * 100) if self.total_items > 0 else 0
        }
    
    async def process_with_retry(self, 
                               items: List[Dict], 
                               processor_func: Callable,
                               decision_engine,
                               max_retry_rounds: int = 2,
                               progress_callback: Optional[Callable] = None) -> Dict:
        """
        Process batch with automatic retry for failed items
        
        Args:
            items: Items to process
            processor_func: Processing function
            decision_engine: DecisionEngine instance for retry decisions
            max_retry_rounds: Maximum retry rounds
            progress_callback: Progress callback
            
        Returns:
            Final processing results
        """
        all_results = []
        retry_items = items.copy()
        retry_round = 0
        
        logger.info(f"🔄 Starting batch processing with retry: {len(items)} items, max {max_retry_rounds} retry rounds")
        
        while retry_items and retry_round <= max_retry_rounds:
            logger.info(f"📋 Round {retry_round + 1}: Processing {len(retry_items)} items")
            
            # Process current batch
            batch_result = await self.process_batch(retry_items, processor_func, progress_callback)
            
            # Analyze results for retry
            next_retry_items = []
            for result in batch_result['results']:
                if result.get('status') in ['failed', 'retry']:
                    # Check if should retry
                    if retry_round < max_retry_rounds:
                        decision, reason, metadata = decision_engine.make_decision(result, retry_round)
                        if decision.value == 'retry':
                            next_retry_items.append(result.get('item', {}))
                            logger.info(f"🔄 Retrying item: {reason}")
                        else:
                            all_results.append(result)
                            logger.info(f"❌ Not retrying item: {reason}")
                    else:
                        all_results.append(result)
                else:
                    all_results.append(result)
            
            retry_items = next_retry_items
            retry_round += 1
        
        # Final summary
        final_stats = {
            'total_items': len(items),
            'successful': sum(1 for r in all_results if r.get('status') == 'success'),
            'failed': sum(1 for r in all_results if r.get('status') in ['failed', 'retry']),
            'retry_rounds': retry_round,
            'final_retry_items': len(retry_items)
        }
        
        logger.info(f"🏁 Batch processing with retry completed: {final_stats}")
        
        return {
            'results': all_results,
            'stats': final_stats,
            'remaining_retry_items': retry_items
        }