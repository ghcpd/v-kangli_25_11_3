#!/bin/bash

# CollabDocs Test Runner
# This script runs automated tests and generates a test report

echo "=========================================="
echo "CollabDocs - Automated Test Suite"
echo "=========================================="
echo ""

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Test report file
REPORT_FILE="test_report_$(date +%Y%m%d_%H%M%S).txt"

# Function to log results
log_result() {
    echo "$1" | tee -a "$REPORT_FILE"
}

# Start report
log_result "=========================================="
log_result "CollabDocs - Test Report"
log_result "Date: $(date)"
log_result "=========================================="
log_result ""

# Check if virtual environment exists
if [ ! -d "venv" ]; then
    echo -e "${YELLOW}⚠️  Virtual environment not found. Running setup...${NC}"
    ./setup.sh
    if [ $? -ne 0 ]; then
        echo -e "${RED}❌ Setup failed${NC}"
        exit 1
    fi
fi

# Activate virtual environment
source venv/bin/activate

# Test 1: Check Python dependencies
log_result "Test 1: Checking Python Dependencies"
log_result "---------------------------------------"
pip freeze | tee -a "$REPORT_FILE" > /dev/null
if pip list | grep -q "Flask"; then
    log_result "✓ Flask installed"
    TEST1_PASS=1
else
    log_result "✗ Flask not installed"
    TEST1_PASS=0
fi

if pip list | grep -q "Flask-SocketIO"; then
    log_result "✓ Flask-SocketIO installed"
else
    log_result "✗ Flask-SocketIO not installed"
    TEST1_PASS=0
fi

if pip list | grep -q "Flask-Login"; then
    log_result "✓ Flask-Login installed"
else
    log_result "✗ Flask-Login not installed"
    TEST1_PASS=0
fi
log_result ""

# Test 2: Check file structure
log_result "Test 2: Checking File Structure"
log_result "---------------------------------------"
FILES=("app.py" "requirements.txt" "templates/index.html" "templates/login.html" "templates/register.html" "static/client.js")
FILE_TEST_PASS=1

for file in "${FILES[@]}"; do
    if [ -f "$file" ]; then
        log_result "✓ $file exists"
    else
        log_result "✗ $file missing"
        FILE_TEST_PASS=0
    fi
done
log_result ""

# Test 3: Start server in background and test endpoints
log_result "Test 3: Testing Server Endpoints"
log_result "---------------------------------------"

# Start server in background
python app.py > server.log 2>&1 &
SERVER_PID=$!
log_result "Starting server (PID: $SERVER_PID)..."

# Wait for server to start
sleep 5

# Check if server is running
if ps -p $SERVER_PID > /dev/null; then
    log_result "✓ Server started successfully"
    
    # Test endpoints
    ENDPOINT_TEST_PASS=1
    
    # Test /login endpoint
    HTTP_CODE=$(curl -s -o /dev/null -w "%{http_code}" http://localhost:5000/login)
    if [ "$HTTP_CODE" -eq 200 ]; then
        log_result "✓ /login endpoint accessible (HTTP $HTTP_CODE)"
    else
        log_result "✗ /login endpoint failed (HTTP $HTTP_CODE)"
        ENDPOINT_TEST_PASS=0
    fi
    
    # Test /register endpoint
    HTTP_CODE=$(curl -s -o /dev/null -w "%{http_code}" http://localhost:5000/register)
    if [ "$HTTP_CODE" -eq 200 ]; then
        log_result "✓ /register endpoint accessible (HTTP $HTTP_CODE)"
    else
        log_result "✗ /register endpoint failed (HTTP $HTTP_CODE)"
        ENDPOINT_TEST_PASS=0
    fi
    
    # Stop server
    kill $SERVER_PID
    wait $SERVER_PID 2>/dev/null
    log_result "✓ Server stopped"
else
    log_result "✗ Server failed to start"
    ENDPOINT_TEST_PASS=0
fi
log_result ""

# Test 4: Code quality checks
log_result "Test 4: Code Quality Checks"
log_result "---------------------------------------"

# Check for syntax errors in Python files
if python -m py_compile app.py 2>/dev/null; then
    log_result "✓ app.py syntax valid"
    SYNTAX_TEST_PASS=1
else
    log_result "✗ app.py has syntax errors"
    SYNTAX_TEST_PASS=0
fi
log_result ""

# Summary
log_result "=========================================="
log_result "Test Summary"
log_result "=========================================="

TOTAL_TESTS=4
PASSED_TESTS=0

if [ $TEST1_PASS -eq 1 ]; then
    log_result "✓ Dependencies Test: PASSED"
    PASSED_TESTS=$((PASSED_TESTS + 1))
else
    log_result "✗ Dependencies Test: FAILED"
fi

if [ $FILE_TEST_PASS -eq 1 ]; then
    log_result "✓ File Structure Test: PASSED"
    PASSED_TESTS=$((PASSED_TESTS + 1))
else
    log_result "✗ File Structure Test: FAILED"
fi

if [ $ENDPOINT_TEST_PASS -eq 1 ]; then
    log_result "✓ Server Endpoints Test: PASSED"
    PASSED_TESTS=$((PASSED_TESTS + 1))
else
    log_result "✗ Server Endpoints Test: FAILED"
fi

if [ $SYNTAX_TEST_PASS -eq 1 ]; then
    log_result "✓ Code Quality Test: PASSED"
    PASSED_TESTS=$((PASSED_TESTS + 1))
else
    log_result "✗ Code Quality Test: FAILED"
fi

log_result ""
log_result "Total Tests: $TOTAL_TESTS"
log_result "Passed: $PASSED_TESTS"
log_result "Failed: $((TOTAL_TESTS - PASSED_TESTS))"
log_result ""

if [ $PASSED_TESTS -eq $TOTAL_TESTS ]; then
    log_result "✅ ALL TESTS PASSED!"
    echo -e "${GREEN}✅ ALL TESTS PASSED!${NC}"
else
    log_result "⚠️  SOME TESTS FAILED"
    echo -e "${YELLOW}⚠️  SOME TESTS FAILED${NC}"
fi

log_result ""
log_result "=========================================="
log_result "Test report saved to: $REPORT_FILE"
log_result "=========================================="

echo ""
echo -e "${GREEN}Test report saved to: $REPORT_FILE${NC}"
echo ""

# Ask if user wants to start the application
read -p "Do you want to start the application now? (y/n) " -n 1 -r
echo
if [[ $REPLY =~ ^[Yy]$ ]]; then
    echo ""
    echo "Starting CollabDocs..."
    echo "Access at: http://localhost:5000"
    echo "Press Ctrl+C to stop"
    echo ""
    python app.py
fi
