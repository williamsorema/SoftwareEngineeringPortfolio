#!/usr/bin/env python3
"""
Comprehensive benchmark comparing ai_service.py vs ai_service_v2.py
"""
import asyncio
import time
import statistics
import sys
import os
from typing import List, Dict, Any
from dataclasses import dataclass

# Add current directory to path
sys.path.insert(0, os.path.dirname(__file__))

@dataclass
class BenchmarkResult:
    service_name: str
    test_name: str
    response_times: List[float]
    avg_response_time: float
    median_response_time: float
    p95_response_time: float
    success_rate: float
    cpu_time: float
    errors: List[str]

class AIServiceBenchmark:
    def __init__(self):
        # Import services
        from services.ai_service import AIService
        from services.ai_service_v2 import get_ai_service
        
        self.old_service = AIService()
        self.new_service = get_ai_service()
        
        # Test questions of varying complexity
        self.test_questions = [
            "Hello",  # Simple greeting
            "How do I reset my password?",  # Basic IT question
            "I'm having trouble connecting to the VPN from my Mac. It worked yesterday but now I get an error message that says 'connection timeout'. I've tried restarting my computer and checking my internet connection. What should I do?",  # Complex question
            "What are the steps to set up two-factor authentication?",  # Multi-step question
            "My printer won't print",  # Vague question (should trigger clarification)
        ]
        
        # User contexts for testing
        self.test_contexts = [
            {"persona": "Beginner", "user_id": "test_user_1"},
            {"persona": "Intermediate", "user_id": "test_user_2"}, 
            {"persona": "Advanced", "user_id": "test_user_3"},
        ]
    
    def get_cpu_time(self) -> float:
        """Get current CPU time."""
        return time.process_time()
    
    async def benchmark_single_request(self, service, question: str, context: Dict, mock: bool = False) -> Dict[str, Any]:
        """Benchmark a single request."""
        start_cpu = self.get_cpu_time()
        start_time = time.time()
        error = None
        response = None
        
        try:
            if hasattr(service, 'ask_polaris'):
                # New service (async)
                if asyncio.iscoroutinefunction(service.ask_polaris):
                    response = await service.ask_polaris(
                        question=question,
                        persona=context.get("persona"),
                        user_id=context.get("user_id"),
                        mock=mock,
                        stream=False
                    )
                else:
                    # Old service (sync)
                    response = service.ask_polaris(
                        question=question,
                        persona=context.get("persona"),
                        user_id=context.get("user_id"),
                        mock=mock
                    )
        except Exception as e:
            error = str(e)
        
        end_time = time.time()
        end_cpu = self.get_cpu_time()
        
        return {
            'response_time': end_time - start_time,
            'cpu_delta': end_cpu - start_cpu,
            'success': error is None,
            'error': error,
            'response_length': len(response) if response else 0
        }
    
    async def benchmark_service(self, service, service_name: str, num_requests: int = 10) -> List[BenchmarkResult]:
        """Benchmark a service with multiple test scenarios."""
        results = []
        
        print(f"\n🧪 Benchmarking {service_name}...")
        
        # Test 1: Basic response times
        print(f"  📊 Test 1: Response Times ({num_requests} requests per question)")
        for question in self.test_questions:
            question_results = []
            errors = []
            
            for i in range(num_requests):
                context = self.test_contexts[i % len(self.test_contexts)]
                result = await self.benchmark_single_request(service, question, context)
                
                if result['success']:
                    question_results.append(result['response_time'])
                else:
                    errors.append(result['error'])
                
                # Show progress
                if (i + 1) % 5 == 0:
                    print(f"    Progress: {i + 1}/{num_requests}")
            
            if question_results:
                results.append(BenchmarkResult(
                    service_name=service_name,
                    test_name=f"Question: {question[:30]}...",
                    response_times=question_results,
                    avg_response_time=statistics.mean(question_results),
                    median_response_time=statistics.median(question_results),
                    p95_response_time=statistics.quantiles(question_results, n=20)[18] if len(question_results) > 1 else question_results[0],
                    success_rate=len(question_results) / num_requests,
                    cpu_time=sum([r['cpu_delta'] for r in [await self.benchmark_single_request(service, question, self.test_contexts[0]) for _ in range(3)]]) / 3,
                    errors=errors
                ))
        
        return results
    
    async def benchmark_concurrent_requests(self, service, service_name: str, concurrent_users: int = 5) -> BenchmarkResult:
        """Test concurrent request handling."""
        print(f"  🚀 Test 2: Concurrent Requests ({concurrent_users} simultaneous users)")
        
        start_time = time.time()
        start_cpu = self.get_cpu_time()
        
        # Create concurrent tasks
        tasks = []
        for i in range(concurrent_users):
            question = self.test_questions[i % len(self.test_questions)]
            context = self.test_contexts[i % len(self.test_contexts)]
            task = self.benchmark_single_request(service, question, context)
            tasks.append(task)
        
        # Run all tasks concurrently
        results = await asyncio.gather(*tasks, return_exceptions=True)
        
        end_time = time.time()
        end_cpu = self.get_cpu_time()
        
        # Process results
        successful_results = [r for r in results if isinstance(r, dict) and r['success']]
        response_times = [r['response_time'] for r in successful_results]
        errors = [str(r) for r in results if isinstance(r, Exception)] + \
                [r['error'] for r in results if isinstance(r, dict) and not r['success']]
        
        return BenchmarkResult(
            service_name=service_name,
            test_name="Concurrent Requests",
            response_times=response_times,
            avg_response_time=statistics.mean(response_times) if response_times else 0,
            median_response_time=statistics.median(response_times) if response_times else 0,
            p95_response_time=statistics.quantiles(response_times, n=20)[18] if len(response_times) > 1 else (response_times[0] if response_times else 0),
            success_rate=len(successful_results) / concurrent_users,
            cpu_time=end_cpu - start_cpu,
            errors=errors
        )
    
    async def run_full_benchmark(self) -> Dict[str, List[BenchmarkResult]]:
        """Run comprehensive benchmark comparing both services."""
        print("🏁 Starting AI Service Benchmark...")
        print("=" * 60)
        
        # Benchmark old service
        old_results = await self.benchmark_service(self.old_service, "AIService (Original)", num_requests=10)
        old_concurrent = await self.benchmark_concurrent_requests(self.old_service, "AIService (Original)")
        old_results.append(old_concurrent)
        
        # Benchmark new service  
        new_results = await self.benchmark_service(self.new_service, "AIServiceV2 (Refactored)", num_requests=10)
        new_concurrent = await self.benchmark_concurrent_requests(self.new_service, "AIServiceV2 (Refactored)")
        new_results.append(new_concurrent)
        
        return {
            "old_service": old_results,
            "new_service": new_results
        }
    
    def generate_report(self, results: Dict[str, List[BenchmarkResult]]) -> str:
        """Generate a detailed performance report."""
        report = []
        report.append("\n" + "="*80)
        report.append("🚀 AI SERVICE PERFORMANCE BENCHMARK REPORT")
        report.append("="*80)
        
        # Summary statistics
        old_avg_times = [r.avg_response_time for r in results["old_service"]]
        new_avg_times = [r.avg_response_time for r in results["new_service"]]
        
        old_overall_avg = statistics.mean(old_avg_times)
        new_overall_avg = statistics.mean(new_avg_times)
        improvement = ((old_overall_avg - new_overall_avg) / old_overall_avg) * 100
        
        report.append(f"\n📊 OVERALL PERFORMANCE SUMMARY")
        report.append(f"{'='*50}")
        report.append(f"Old Service Average Response Time: {old_overall_avg:.3f}s")
        report.append(f"New Service Average Response Time: {new_overall_avg:.3f}s")
        report.append(f"Performance Improvement: {improvement:+.1f}%")
        
        # Detailed comparison
        report.append(f"\n📋 DETAILED COMPARISON")
        report.append(f"{'='*50}")
        
        for i, (old_result, new_result) in enumerate(zip(results["old_service"], results["new_service"])):
            report.append(f"\n🧪 {old_result.test_name}")
            report.append(f"{'-'*40}")
            
            # Response times
            old_time = old_result.avg_response_time
            new_time = new_result.avg_response_time
            time_improvement = ((old_time - new_time) / old_time) * 100 if old_time > 0 else 0
            
            report.append(f"Response Time (avg):")
            report.append(f"  Old: {old_time:.3f}s | New: {new_time:.3f}s | Improvement: {time_improvement:+.1f}%")
            
            # P95 response times
            old_p95 = old_result.p95_response_time
            new_p95 = new_result.p95_response_time
            p95_improvement = ((old_p95 - new_p95) / old_p95) * 100 if old_p95 > 0 else 0
            
            report.append(f"Response Time (P95):")
            report.append(f"  Old: {old_p95:.3f}s | New: {new_p95:.3f}s | Improvement: {p95_improvement:+.1f}%")
            
            # Success rates
            report.append(f"Success Rate:")
            report.append(f"  Old: {old_result.success_rate:.1%} | New: {new_result.success_rate:.1%}")
            
            # CPU usage
            cpu_improvement = old_result.cpu_time - new_result.cpu_time
            report.append(f"CPU Time:")
            report.append(f"  Old: {old_result.cpu_time:.3f}s | New: {new_result.cpu_time:.3f}s | Improvement: {cpu_improvement:+.3f}s")
            
            # Errors
            if old_result.errors or new_result.errors:
                report.append(f"Errors:")
                report.append(f"  Old: {len(old_result.errors)} | New: {len(new_result.errors)}")
        
        # Recommendations
        report.append(f"\n💡 RECOMMENDATIONS")
        report.append(f"{'='*50}")
        
        if improvement > 0:
            report.append(f"✅ The refactored service shows {improvement:.1f}% improvement in average response time.")
            report.append(f"✅ Consider migrating to AIServiceV2 for better performance.")
        else:
            report.append(f"⚠️  The refactored service shows {abs(improvement):.1f}% slower response time.")
            report.append(f"⚠️  Investigate performance bottlenecks before migration.")
        
        # Next steps
        report.append(f"\n🎯 NEXT STEPS")
        report.append(f"{'='*50}")
        report.append(f"1. Review detailed metrics above")
        report.append(f"2. Test with production-like data (set mock=False)")
        report.append(f"3. Monitor CPU and memory usage under sustained load")
        report.append(f"4. Set up Redis for additional caching benefits")
        report.append(f"5. Consider gradual rollout starting with new features")
        
        return "\n".join(report)

async def main():
    """Run the benchmark and generate report."""
    try:
        benchmark = AIServiceBenchmark()
        results = await benchmark.run_full_benchmark()
        report = benchmark.generate_report(results)
        
        # Print report
        print(report)
        
        # Save report to file
        timestamp = time.strftime("%Y%m%d_%H%M%S")
        report_file = f"./logs/ai_service_benchmark_{timestamp}.txt"
        with open(report_file, 'w') as f:
            f.write(report)
        
        print(f"\n💾 Report saved to: {report_file}")
        
    except Exception as e:
        print(f"❌ Benchmark failed: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    print("🚀 AI Service Performance Benchmark")
    print("This will test both services with various scenarios...")
    print("⏱️  Estimated time: 2-3 minutes")
    
    asyncio.run(main())