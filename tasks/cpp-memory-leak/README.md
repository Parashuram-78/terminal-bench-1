# C++ Memory Leak Bug Fixing Task

## Overview
This is a C++ bug fixing task focused on memory management. The task requires fixing a memory leak in a `DynamicArray` class by implementing the Rule of Three.

## Task Details

**Language**: C++  
**Domain**: Bug Fixing  
**Difficulty**: Medium  
**Category**: Debugging

## Problem Description

The `DynamicArray` class in `/app/dynamic_array.h` has a critical memory leak. The class allocates memory in the constructor but doesn't properly manage it, violating the Rule of Three in C++.

### Issues in the Buggy Code:
1. **Missing Destructor**: Memory allocated with `new[]` is never freed, causing a memory leak
2. **Missing Copy Constructor**: The default shallow copy leads to double-free errors
3. **Missing Copy Assignment Operator**: The default shallow copy leads to double-free errors

## Solution

The solution implements the Rule of Three:
1. **Destructor**: Properly deallocates memory using `delete[]`
2. **Copy Constructor**: Performs deep copy of the array data
3. **Copy Assignment Operator**: Performs deep copy with self-assignment check

## Test Suite

The task includes 5 comprehensive tests:

1. **test_file_exist**: Verifies the header file exists
2. **test_compile**: Ensures the code compiles successfully
3. **test_copy_constructor**: Tests deep copy behavior in copy constructor
4. **test_assignment_operator**: Tests deep copy behavior in assignment operator
5. **test_no_memory_leak**: Uses Valgrind to detect memory leaks

## Running Tests

### Build the Docker image:
```bash
docker build -t cpp-memory-leak-test .
```

### Run tests with the buggy version (should fail):
```bash
docker run --rm -e TEST_DIR=/tests \
  -v "$(pwd)/dynamic_array.h:/app/dynamic_array.h:ro" \
  -v "$(pwd)/tests:/tests:ro" \
  -v "$(pwd)/run-tests.sh:/run-tests.sh:ro" \
  cpp-memory-leak-test bash /run-tests.sh
```

### Run tests with the solution (should pass):
```bash
docker run --rm -e TEST_DIR=/tests \
  -v "$(pwd)/solution.sh:/solution.sh:ro" \
  -v "$(pwd)/tests:/tests:ro" \
  -v "$(pwd)/run-tests.sh:/run-tests.sh:ro" \
  cpp-memory-leak-test bash -c "bash /solution.sh && bash /run-tests.sh"
```

## Expected Results

### Buggy Version:
- 2 tests pass (file exists, compiles)
- 3 tests fail (copy constructor, assignment operator, memory leak)

### Fixed Version:
- All 5 tests pass

## Tools Used

- **g++**: C++ compiler with C++11 standard
- **Valgrind**: Memory leak detection tool
- **pytest**: Python testing framework for test harness

