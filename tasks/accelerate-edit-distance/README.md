# Accelerate Edit Distance Task

## Overview
**Difficulty: Medium** - Expected LLM pass rate: 1-4/10

This task challenges agents to optimize a Python implementation of the edit distance (Levenshtein distance) algorithm through profiling-driven optimization.

## Domain
- **Category**: Software Engineering
- **Focus**: Performance Optimization, Profiling, Dynamic Programming
- **Language**: Python 3.10

## Requirements
1. **Profile first**: Analyze vanilla implementation using cProfile/line_profiler
2. **Document analysis**: Save profiling insights to `/app/profile_analysis.txt` (200+ bytes)
3. **Optimize**: Create optimized implementation at `/app/edit_distance.py`
4. **Multiple techniques**: Apply at least TWO optimization strategies
5. **Performance**: Achieve at least 100x speedup on 10,000+ character strings
6. **Correctness**: Produce identical results across 50+ varied test cases
7. **CPU-only**: No GPU acceleration allowed

## Test Coverage (17 tests)
1. Profiling analysis (2 tests) - NEW
2. File existence and properties (4 tests)
3. Function import and tools (2 tests) - includes cProfile verification
4. Correctness tests (6 tests)
5. Performance benchmark (1 test) - 100x speedup required
6. Edge cases (2 tests)

## Solution Approach
1. Profile vanilla implementation with cProfile
2. Identify bottlenecks (nested loops, array indexing, function calls)
3. Apply Numba JIT compilation (`@njit` decorator)
4. Optimize memory access patterns
5. Document findings in profile_analysis.txt

## Files
- `task.yaml` - Task definition (medium difficulty)
- `solution.sh` - Reference solution (23 commands)
- `run-tests.sh` - Test execution
- `Dockerfile` - Container setup
- `docker-compose.yaml` - Docker config
- `tests/test_outputs.py` - 17 comprehensive tests

## Validation
All 6 core validation criteria met:
✅ Complete Test Coverage (17 tests, >6 minimum)
✅ Behavior-Test Alignment (every requirement tested)
✅ Anti-Cheating Measures (MD5, profiling requirement, 100x speedup)
✅ Process Verification (cProfile, htop, ps, top tested)
✅ Dual Agent Testing (Oracle: 100%, Null: 0%)
✅ Documentation Completeness (all assertions in task.yaml)
