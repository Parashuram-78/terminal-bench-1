#!/bin/bash
# Manual test script to verify solution works

set -e

echo "Creating test directory..."
TEST_DIR=$(mktemp -d)
echo "Test directory: $TEST_DIR"

# Copy necessary files
cp sensor_processor.cpp "$TEST_DIR/"
cp sensor_data.txt "$TEST_DIR/"
cp Makefile "$TEST_DIR/"
cp solution.sh "$TEST_DIR/"

cd "$TEST_DIR"

echo ""
echo "=== Running solution.sh ==="
bash solution.sh

echo ""
echo "=== Checking output.txt was created ==="
if [ -f output.txt ]; then
    echo "✓ output.txt exists"
else
    echo "✗ output.txt not found"
    exit 1
fi

echo ""
echo "=== Output content ==="
cat output.txt

echo ""
echo "=== Verifying SENSOR_A statistics ==="
grep -A 7 "Sensor: SENSOR_A" output.txt

echo ""
echo "=== Verifying all sensors present ==="
for sensor in SENSOR_A SENSOR_B SENSOR_C; do
    if grep -q "Sensor: $sensor" output.txt; then
        echo "✓ $sensor found"
    else
        echo "✗ $sensor missing"
        exit 1
    fi
done

echo ""
echo "=== Verifying anomaly counts ==="
ANOMALY_A=$(grep -A 7 "Sensor: SENSOR_A" output.txt | grep "Anomalies:" | awk '{print $2}')
ANOMALY_B=$(grep -A 7 "Sensor: SENSOR_B" output.txt | grep "Anomalies:" | awk '{print $2}')
ANOMALY_C=$(grep -A 7 "Sensor: SENSOR_C" output.txt | grep "Anomalies:" | awk '{print $2}')

echo "SENSOR_A anomalies: $ANOMALY_A (expected: 1)"
echo "SENSOR_B anomalies: $ANOMALY_B (expected: 1)"
echo "SENSOR_C anomalies: $ANOMALY_C (expected: 0)"

if [ "$ANOMALY_A" = "1" ] && [ "$ANOMALY_B" = "1" ] && [ "$ANOMALY_C" = "0" ]; then
    echo "✓ Anomaly counts correct"
else
    echo "✗ Anomaly counts incorrect"
    exit 1
fi

echo ""
echo "=== Verifying decimal formatting ==="
if grep -E "(Min|Max|Mean|Median): [0-9]+\.[0-9]{2}$" output.txt | head -1 > /dev/null; then
    echo "✓ Values formatted with 2 decimal places"
else
    echo "✗ Decimal formatting incorrect"
    exit 1
fi

echo ""
echo "=== Verifying sensors are sorted ==="
SENSORS=$(grep "Sensor:" output.txt | awk '{print $2}' | tr '\n' ' ')
echo "Order: $SENSORS"
if [ "$SENSORS" = "SENSOR_A SENSOR_B SENSOR_C " ]; then
    echo "✓ Sensors sorted alphabetically"
else
    echo "✗ Sensors not sorted correctly"
    exit 1
fi

echo ""
echo "=== Checking for memory leaks with valgrind ==="
if command -v valgrind > /dev/null 2>&1; then
    valgrind --leak-check=full --error-exitcode=1 ./sensor_processor > /dev/null 2>&1
    if [ $? -eq 0 ]; then
        echo "✓ No memory leaks detected"
    else
        echo "✗ Memory leaks detected"
        exit 1
    fi
else
    echo "⚠ Valgrind not installed, skipping memory leak check"
fi

echo ""
echo "=== All tests passed! ==="

# Cleanup
cd -
rm -rf "$TEST_DIR"



