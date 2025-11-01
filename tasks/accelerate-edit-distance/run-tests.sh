#!/bin/bash

pip3 install pytest==8.4.1


# Make sure no CUDA is used
CUDA_VISIBLE_DEVICES="" python3 -m pytest $TEST_DIR/test_outputs.py -rA -v



