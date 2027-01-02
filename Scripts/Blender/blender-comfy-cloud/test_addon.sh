#!/bin/bash
#
# Blender Comfy Cloud Plugin - Test Suite
# 
# This script runs offline tests for the Blender addon without requiring
# Blender or API credentials.
#

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Directories
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
WORKSPACE="${AI_WORKSPACE:-/home/john/AI-Workspace}"

# Counters
TESTS_RUN=0
TESTS_PASSED=0
TESTS_FAILED=0

# Functions
print_header() {
    echo -e "\n${GREEN}========================================${NC}"
    echo -e "${GREEN}$1${NC}"
    echo -e "${GREEN}========================================${NC}\n"
}

print_test() {
    echo -e "${YELLOW}Running: $1${NC}"
    TESTS_RUN=$((TESTS_RUN + 1))
}

print_pass() {
    echo -e "${GREEN}✓ $1${NC}"
    TESTS_PASSED=$((TESTS_PASSED + 1))
}

print_fail() {
    echo -e "${RED}✗ $1${NC}"
    TESTS_FAILED=$((TESTS_FAILED + 1))
}

# Test 1: Syntax Validation
test_syntax() {
    print_header "Syntax Validation"
    
    print_test "__init__.py syntax check"
    if python3 -m py_compile "${SCRIPT_DIR}/blender_comfy_cloud/__init__.py" >/dev/null 2>&1; then
        print_pass "__init__.py syntax is valid"
    else
        print_fail "__init__.py has syntax errors"
    fi
    
    print_test "comfy_cloud_bridge.py syntax check"
    if python3 -m py_compile "${SCRIPT_DIR}/blender_comfy_cloud/comfy_cloud_bridge.py" >/dev/null 2>&1; then
        print_pass "comfy_cloud_bridge.py syntax is valid"
    else
        print_fail "comfy_cloud_bridge.py has syntax errors"
    fi
    
    echo ""
}

# Test 2: Import Validation
test_imports() {
    print_header "Import Validation"
    
    print_test "Import __init__.py"
    if python3 -c "import sys; sys.path.insert(0, '${SCRIPT_DIR}'); import blender_comfy_cloud" 2>/dev/null; then
        print_pass "__init__.py imports successfully"
    else
        print_fail "__init__.py import failed"
    fi
    
    echo ""
}

# Test 3: Configuration Validation
test_configuration() {
    print_header "Configuration Validation"
    
    # Test 1: AI_WORKSPACE validation
    print_test "AI_WORKSPACE environment variable"
    if [ -z "${AI_WORKSPACE}" ]; then
        print_fail "AI_WORKSPACE is not set"
    elif [ ! -d "${AI_WORKSPACE}" ]; then
        print_fail "AI_WORKSPACE directory does not exist: ${AI_WORKSPACE}"
    else
        print_pass "AI_WORKSPACE is set and valid: ${AI_WORKSPACE}"
    fi
    
    # Test 2: Shared client path
    print_test "Shared client file exists"
    SHARED_CLIENT="${WORKSPACE}/Scripts/Common/comfy-cloud-client/comfy_cloud_client.py"
    if [ -f "${SHARED_CLIENT}" ]; then
        print_pass "Shared client exists at: ${SHARED_CLIENT}"
    else
        print_fail "Shared client not found at: ${SHARED_CLIENT}"
    fi
    
    # Test 3: API key (optional)
    print_test "COMFY_CLOUD_API_KEY environment variable"
    if [ -n "${COMFY_CLOUD_API_KEY}" ]; then
        print_pass "COMFY_CLOUD_API_KEY is set (Cloud backend available)"
    else
        print_pass "COMFY_CLOUD_API_KEY is not set (Local backend only)"
    fi
    
    echo ""
}

# Test 4: Documentation Files
test_documentation() {
    print_header "Documentation Validation"
    
    print_test "README.md exists"
    if [ -f "${SCRIPT_DIR}/blender_comfy_cloud/README.md" ]; then
        print_pass "README.md exists"
    else
        print_fail "README.md not found"
    fi
    
    print_test "CONTEXT.md exists"
    if [ -f "${SCRIPT_DIR}/blender_comfy_cloud/CONTEXT.md" ]; then
        print_pass "CONTEXT.md exists"
    else
        print_fail "CONTEXT.md not found"
    fi
    
    print_test "DEVELOPMENT.md exists"
    if [ -f "${SCRIPT_DIR}/blender_comfy_cloud/DEVELOPMENT.md" ]; then
        print_pass "DEVELOPMENT.md exists"
    else
        print_fail "DEVELOPMENT.md not found"
    fi
    
    print_test "DEVELOPMENT_PLAN.md exists"
    if [ -f "${SCRIPT_DIR}/DEVELOPMENT_PLAN.md" ]; then
        print_pass "DEVELOPMENT_PLAN.md exists"
    else
        print_fail "DEVELOPMENT_PLAN.md not found in ${SCRIPT_DIR}/"
    fi
    
    print_test "CHANGELOG.md exists"
    if [ -f "${WORKSPACE}/Documentation/Development/CHANGES.md" ]; then
        print_pass "CHANGELOG.md exists in Documentation"
    else
        print_fail "CHANGELOG.md not found in Documentation"
    fi
    
    echo ""
}

# Test 5: Code Structure
test_code_structure() {
    print_header "Code Structure Validation"
    
    print_test "__init__.py has bl_info"
    if grep -q 'bl_info' "${SCRIPT_DIR}/blender_comfy_cloud/__init__.py"; then
        print_pass "bl_info found in __init__.py"
    else
        print_fail "bl_info not found in __init__.py"
    fi
    
    print_test "__init__.py has register/unregister"
    if grep -q 'def register()' "${SCRIPT_DIR}/blender_comfy_cloud/__init__.py" && \
       grep -q 'def unregister()' "${SCRIPT_DIR}/blender_comfy_cloud/__init__.py"; then
        print_pass "register/unregister functions found"
    else
        print_fail "register/unregister functions not found"
    fi
    
    print_test "__init__.py has property classes"
    if grep -q 'class.*Properties.*bpy.types.PropertyGroup' "${SCRIPT_DIR}/blender_comfy_cloud/__init__.py"; then
        print_pass "PropertyGroup class found"
    else
        print_fail "PropertyGroup class not found"
    fi
    
    print_test "__init__.py has operator classes"
    if grep -q 'class.*OT_.*bpy.types.Operator' "${SCRIPT_DIR}/blender_comfy_cloud/__init__.py"; then
        print_pass "Operator classes found"
    else
        print_fail "Operator classes not found"
    fi
    
    print_test "__init__.py has panel class"
    if grep -q 'class.*PT_.*bpy.types.Panel' "${SCRIPT_DIR}/blender_comfy_cloud/__init__.py"; then
        print_pass "Panel class found"
    else
        print_fail "Panel class not found"
    fi
    
    echo ""
}

# Test 6: Backend Selection
test_backend_selection() {
    print_header "Backend Selection Validation"
    
    print_test "Backend EnumProperty exists"
    if grep -q 'backend: EnumProperty' "${SCRIPT_DIR}/blender_comfy_cloud/__init__.py"; then
        print_pass "Backend EnumProperty found"
    else
        print_fail "Backend EnumProperty not found"
    fi
    
    print_test "Cloud backend item exists"
    if grep -q '"cloud", "Comfy Cloud' "${SCRIPT_DIR}/blender_comfy_cloud/__init__.py"; then
        print_pass "Cloud backend item found"
    else
        print_fail "Cloud backend item not found"
    fi
    
    print_test "Local backend item exists"
    if grep -q '"local", "Local' "${SCRIPT_DIR}/blender_comfy_cloud/__init__.py"; then
        print_pass "Local backend item found"
    else
        print_fail "Local backend item not found"
    fi
    
    print_test "Local server URL property exists"
    if grep -q 'local_base_url: StringProperty' "${SCRIPT_DIR}/blender_comfy_cloud/__init__.py"; then
        print_pass "local_base_url property found"
    else
        print_fail "local_base_url property not found"
    fi
    
    echo ""
}

# Test 7: Test Operator
test_test_operator() {
    print_header "Local Server Test Operator Validation"
    
    print_test "COMFY_OT_test_local_url class exists"
    if grep -q 'class COMFY_OT_test_local_url' "${SCRIPT_DIR}/blender_comfy_cloud/__init__.py"; then
        print_pass "COMFY_OT_test_local_url class found"
    else
        print_fail "COMPHY_OT_test_local_url class not found"
    fi
    
    print_test "Test operator uses /system_stats endpoint"
    if grep -q '/system_stats' "${SCRIPT_DIR}/blender_comfy_cloud/__init__.py"; then
        print_pass "Test operator uses /system_stats endpoint"
    else
        print_fail "Test operator does not use /system_stats endpoint"
    fi
    
    echo ""
}

# Main
main() {
    echo -e "${GREEN}========================================${NC}"
    echo -e "${GREEN}Blender Comfy Cloud Plugin - Test Suite${NC}"
    echo -e "${GREEN}========================================${NC}"
    echo -e "Workspace: ${WORKSPACE}"
    echo -e "Script Dir: ${SCRIPT_DIR}"
    echo ""
    
    # Run tests
    test_syntax
    test_imports
    test_configuration
    test_documentation
    test_code_structure
    test_backend_selection
    test_test_operator
    
    # Summary
    print_header "Test Summary"
    echo -e "Tests Run: ${TESTS_RUN}"
    echo -e "${GREEN}Tests Passed: ${TESTS_PASSED}${NC}"
    if [ ${TESTS_FAILED} -gt 0 ]; then
        echo -e "${RED}Tests Failed: ${TESTS_FAILED}${NC}"
        echo -e "\n${RED}Some tests failed. Please review the errors above.${NC}"
        exit 1
    else
        echo -e "${GREEN}All tests passed!${NC}"
        exit 0
    fi
}

# Run main
main "$@"
