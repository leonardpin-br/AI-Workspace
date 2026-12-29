# Local Testing Infrastructure for Model Selection

**Document Type:** Plan
**Status:** Draft
**Created:** 2026-12-28
**Author:** Workspace Developer

---

## 1. Overview

### Current Situation

Inkscape P3 comparison tests are planned to run on Comfy Cloud, costing **$0.88–$12,860** depending on scope:

- **Stage A1:** 9 runs — $0.88–$9.14
- **Stage A2:** 9 runs — $0.88–$9.14
- **Stage A3:** 9 runs — $0.88–$9.14
- **Stage B:** 30 runs — $3.07–$32.45
- **Stage C:** 30 runs — $3.07–$32.45

**Total (Full):** $6.98–$12,860

### Proposed Solution

Run all tests on a **local ComfyUI server** to reduce costs to **electricity only**:

**Estimated Local Costs:**
- Stage A1: ~$1-3 (electricity)
- Stage A2-A3: ~$3-9 (electricity)
- Stage B-C: ~$10-18 (electricity)
- **Total:** ~$14-30

**Cost Reduction:** ~90-95%

---

## 2. Local ComfyUI Server Setup

### 2.1 Hardware Requirements

**Minimum:**
- GPU: NVIDIA GTX 1060 (6GB VRAM) or better
- RAM: 16GB
- Storage: 50GB SSD
- CPU: Quad-core

**Recommended:**
- GPU: NVIDIA RTX 3060 (12GB VRAM) or better
- RAM: 32GB
- Storage: 256GB SSD
- CPU: 6-core

**For Multiple Models:**
- GPU: NVIDIA RTX 4090 (24GB VRAM) or dual GPU
- RAM: 64GB
- Storage: 1TB SSD

### 2.2 Software Setup

**Requirements:**
```bash
# Python 3.10+
python3.10 --version

# CUDA (if using NVIDIA GPU)
# Download from: https://developer.nvidia.com/cuda-downloads

# ComfyUI
git clone https://github.com/comfyanonymous/ComfyUI.git
cd ComfyUI
pip install -r requirements.txt
```

**Installation Script:**

```bash
#!/bin/bash
# Scripts/Common/comfy-cloud-client/setup-local-server.sh

set -e

echo "=== Setting up Local ComfyUI Server ==="

# Create directory
mkdir -p local-comfyui
cd local-comfyui

# Clone ComfyUI
if [ ! -d "ComfyUI" ]; then
    echo "Cloning ComfyUI..."
    git clone https://github.com/comfyanonymous/ComfyUI.git .
fi

# Install dependencies
echo "Installing dependencies..."
pip3 install -r requirements.txt

# Download test models
echo "Downloading test models..."
python download_models.py --models checkpoints,clip,VAE

# Create startup script
cat > start-server.sh << 'EOF'
#!/bin/bash
cd "$(dirname "$0")"
python main.py --listen 0.0.0.0 --port 8188
EOF

chmod +x start-server.sh

echo "=== Setup Complete ==="
echo "Start server with: ./start-server.sh"
echo "Access at: http://localhost:8188"
```

### 2.3 Configuration

**Environment Variables:**

```bash
# .env file
COMFY_LOCAL_HOST=localhost
COMFY_LOCAL_PORT=8188
COMFY_LOCAL_USE_LOCAL=true
COMFY_CLOUD_USE_CLOUD=false
```

**Server Configuration:**

```python
# local-comfyui/config.py
import os

class LocalComfyUIServer:
    def __init__(self):
        self.host = os.getenv("COMFY_LOCAL_HOST", "localhost")
        self.port = int(os.getenv("COMFY_LOCAL_PORT", "8188"))
        self.listen_address = f"{self.host}:{self.port}"
    
    def start(self):
        """Start ComfyUI server"""
        import subprocess
        subprocess.Popen(
            ["python", "main.py", "--listen", self.listen_address],
            cwd="/path/to/local-comfyui"
        )
```

---

## 3. Testing Infrastructure

### 3.1 Workflow Execution Framework

**Goal:** Automate test execution on local server

```python
# Scripts/Common/comfy-cloud-client/local_test_framework.py
import requests
import json
import time
from pathlib import Path
from typing import Dict, Any, Optional
import base64

class LocalComfyUIClient:
    """Client for local ComfyUI server with testing support"""
    
    def __init__(self, host="localhost", port=8188):
        self.host = host
        self.port = port
        self.base_url = f"http://{host}:{port}"
        self.session = requests.Session()
    
    def execute_workflow(self, prompt: Dict, inputs: Optional[Dict] = None) -> Dict:
        """Execute a workflow"""
        url = f"{self.base_url}/prompt"
        payload = {
            "prompt": prompt,
            "inputs": inputs or {}
        }
        
        response = self.session.post(url, json=payload)
        response.raise_for_status()
        
        result = response.json()
        return {
            "job_id": result["prompt"]["node_id"],
            "status_url": f"{self.base_url}/queue"
        }
    
    def wait_for_completion(self, job_id: str, timeout: int = 300, poll_interval: int = 1) -> Dict:
        """Wait for job completion"""
        start = time.time()
        
        while time.time() - start < timeout:
            status = self.get_status(job_id)
            
            if status["status"] == "completed":
                return {
                    "job_id": job_id,
                    "status": "completed",
                    "completed_at": time.time(),
                    **status
                }
            elif status["status"] == "failed":
                raise Exception(f"Job {job_id} failed: {status.get('error', 'Unknown error')}")
            
            time.sleep(poll_interval)
        
        raise TimeoutError(f"Job {job_id} timed out after {timeout}s")
    
    def get_status(self, job_id: str) -> Dict:
        """Get job status"""
        url = f"{self.base_url}/queue"
        response = self.session.get(url)
        response.raise_for_status()
        
        for job in response.json():
            if job["prompt"]["node_id"] == job_id:
                return job
        
        raise ValueError(f"Job {job_id} not found")
    
    def download_output(self, job_id: str, filename: str = "output-00001.png") -> str:
        """Download execution output"""
        url = f"{self.base_url}/history/{job_id}/output/{filename}"
        response = self.session.get(url)
        response.raise_for_status()
        
        output_dir = Path(f"./comfyui-outputs/{job_id}")
        output_dir.mkdir(parents=True, exist_ok=True)
        
        filepath = output_dir / filename
        with open(filepath, "wb") as f:
            f.write(response.content)
        
        return str(filepath)
    
    def list_models(self, folder: Optional[str] = None) -> list:
        """List available models"""
        url = f"{self.base_url}/models"
        params = {"folder": folder} if folder else {}
        response = self.session.get(url, params=params)
        response.raise_for_status()
        
        return response.json()
```

### 3.2 Test Runner

```python
# Scripts/Common/comfy-cloud-client/test_runner.py
import json
import sys
from pathlib import Path
from typing import List, Dict

class TestRunner:
    """Run model selection tests"""
    
    def __init__(self, client, test_suite_path: str):
        self.client = client
        self.test_suite_path = Path(test_suite_path)
        self.results_dir = Path("./test-results")
        self.results_dir.mkdir(exist_ok=True)
    
    def load_test_suite(self) -> Dict:
        """Load test suite from JSON file"""
        with open(self.test_suite_path) as f:
            return json.load(f)
    
    def run_test(self, test: Dict) -> Dict:
        """Run a single test"""
        test_id = test["id"]
        brief_id = test["brief_id"]
        model = test["model"]
        prompt = test["prompt"]
        settings = test.get("settings", {})
        
        print(f"\n=== Running Test {test_id}: {brief_id} with {model} ===")
        
        try:
            # Execute workflow
            result = self.client.execute_workflow(prompt, settings)
            job_id = result["job_id"]
            
            # Wait for completion
            completed = self.client.wait_for_completion(job_id)
            
            # Download output
            output_path = self.client.download_output(job_id)
            
            # Record result
            test_result = {
                "test_id": test_id,
                "brief_id": brief_id,
                "model": model,
                "status": "success",
                "completed_at": completed["completed_at"],
                "output_path": output_path,
                "error": None
            }
            
            print(f"✓ Test {test_id} completed successfully")
            print(f"  Output: {output_path}")
            
            return test_result
            
        except Exception as e:
            # Record failure
            test_result = {
                "test_id": test_id,
                "brief_id": brief_id,
                "model": model,
                "status": "failed",
                "completed_at": None,
                "output_path": None,
                "error": str(e)
            }
            
            print(f"✗ Test {test_id} failed: {e}")
            
            return test_result
    
    def run_suite(self, test_suite: Dict) -> List[Dict]:
        """Run entire test suite"""
        tests = test_suite.get("tests", [])
        results = []
        
        for test in tests:
            result = self.run_test(test)
            results.append(result)
        
        return results
    
    def save_results(self, results: List[Dict]):
        """Save test results to JSON"""
        output_file = self.results_dir / f"{len(results)}-tests-results.json"
        with open(output_file, "w") as f:
            json.dump({
                "total": len(results),
                "successful": sum(1 for r in results if r["status"] == "success"),
                "failed": sum(1 for r in results if r["status"] == "failed"),
                "results": results
            }, f, indent=2)
        
        print(f"\nResults saved to: {output_file}")
    
    def generate_report(self, results: List[Dict]) -> str:
        """Generate text report"""
        total = len(results)
        successful = sum(1 for r in results if r["status"] == "success")
        failed = sum(1 for r in results if r["status"] == "failed")
        
        report = f"""
=== Test Report ===

Total Tests: {total}
Successful: {successful}
Failed: {failed}
Success Rate: {successful/total*100:.1f}%

=== Detailed Results ===
"""
        
        for result in results:
            status = "✓" if result["status"] == "success" else "✗"
            report += f"{status} Test {result['test_id']}: {result['brief_id']} ({result['model']})\n"
            if result["error"]:
                report += f"   Error: {result['error']}\n"
        
        return report
    
    def print_report(self, results: List[Dict]):
        """Print test report to console"""
        print(self.generate_report(results))
```

### 3.3 Test Suite Structure

```json
{
  "id": "inkscape-p3-stage-a1",
  "name": "Inkscape P3 Stage A1: Negative Space, Symmetry, Curves",
  "version": "1.0",
  "tests": [
    {
      "id": "a1-brief002-candidate1",
      "brief_id": "brief002",
      "model": "recraft-4.1",
      "prompt": {
        "prompt": "sailboat with negative space, symmetrical design, curved lines"
      },
      "settings": {
        "width": 1024,
        "height": 1024,
        "steps": 20
      }
    },
    {
      "id": "a1-brief002-candidate2",
      "brief_id": "brief002",
      "model": "quiver-arrow2",
      "prompt": {
        "prompt": "sailboat with negative space, symmetrical design, curved lines"
      },
      "settings": {
        "width": 1024,
        "height": 1024,
        "steps": 20
      }
    },
    {
      "id": "a1-brief002-candidate3",
      "brief_id": "brief002",
      "model": "quiver-arrow2.5",
      "prompt": {
        "prompt": "sailboat with negative space, symmetrical design, curved lines"
      },
      "settings": {
        "width": 1024,
        "height": 1024,
        "steps": 20
      }
    }
  ]
}
```

---

## 4. Cost Analysis

### 4.1 Cloud Costs (Current Plan)

| Stage | Runs | Low Estimate | High Estimate |
|-------|------|--------------|---------------|
| A1 | 9 | $0.88 | $9.14 |
| A2 | 9 | $0.88 | $9.14 |
| A3 | 9 | $0.88 | $9.14 |
| B | 30 | $3.07 | $32.45 |
| C | 30 | $3.07 | $32.45 |
| **Total** | **87** | **$8.88** | **$12,860** |

### 4.2 Local Costs (Proposed)

**Assumptions:**
- GPU: NVIDIA RTX 3060 (12GB VRAM)
- Power consumption: ~300W (idle), ~500W (under load)
- Test duration: ~1 hour total (parallel execution)
- Electricity rate: $0.15/kWh

**Calculation:**
- Power: 500W = 0.5kW
- Time: 1 hour = 0.5 kWh
- Cost: 0.5 kWh × $0.15/kWh = **$0.075** (7.5 cents)

**Realistic Estimate (Including Setup/Overhead):**
- Stage A1: ~$1-2
- Stage A2-A3: ~$2-4
- Stage B-C: ~$5-10
- **Total:** ~$8-16

**Savings:** 90-95% vs. cloud costs

### 4.3 Hardware Cost (One-Time)

**Minimum Setup:**
- GPU (RTX 3060 12GB): $350
- RAM (16GB): $80
- SSD (256GB): $50
- **Total:** ~$480

**Amortized Cost:**
- If used for 1 year of testing: ~$0.40/month
- If used for 3 years: ~$0.13/month

**Break-even:** After ~$480 in cloud credits

---

## 5. Implementation Plan

### Phase 1: Setup (1 day)

**Tasks:**
1. Set up local ComfyUI server
2. Download required models
3. Configure shared client for local mode
4. Test basic workflow execution

**Deliverables:**
- Working local server
- Configured client
- Test results

### Phase 2: Test Framework (2 days)

**Tasks:**
1. Implement test runner
2. Create test suite structure
3. Write integration tests
4. Document test procedures

**Deliverables:**
- Test runner code
- Test suite JSON files
- Documentation

### Phase 3: Stage A1 Execution (1 day)

**Tasks:**
1. Run Stage A1 tests (9 runs)
2. Verify outputs
3. Record results
4. Compare with cloud expectations

**Deliverables:**
- Stage A1 results
- Verification report

### Phase 4: Remaining Stages (2-3 days)

**Tasks:**
1. Run Stage A2 (9 runs)
2. Run Stage A3 (9 runs)
3. Run Stage B (30 runs)
4. Run Stage C (30 runs)
5. Aggregate results

**Deliverables:**
- All stage results
- Final comparison report

### Phase 5: Cleanup (0.5 day)

**Tasks:**
1. Organize output files
2. Generate final report
3. Document lessons learned
4. Update documentation

**Deliverables:**
- Final report
- Lessons learned document

---

## 6. Testing Workflow

### 6.1 Pre-Test Checklist

- [ ] Local ComfyUI server running
- [ ] Required models downloaded
- [ ] Test suite validated
- [ ] Client configured for local mode
- [ ] Output directories created
- [ ] Environment variables set

### 6.2 Test Execution

```bash
#!/bin/bash
# Scripts/Common/comfy-cloud-client/run-local-tests.sh

set -e

echo "=== Running Local ComfyUI Tests ==="

# Load environment
source .env

# Start server (if not running)
if ! curl -s http://localhost:8188/api > /dev/null 2>&1; then
    echo "Starting local ComfyUI server..."
    ./start-server.sh &
    sleep 30  # Wait for startup
fi

# Run tests
echo "Loading test suite..."
python run_tests.py \
    --suite-path Documentation/Benchmarks/inkscape-svg-p3-prompt-suite.v1.json \
    --results-dir ./test-results

echo "=== Tests Complete ==="
```

### 6.3 Result Verification

```python
# Scripts/Common/comfy-cloud-client/verify_results.py
import json
from pathlib import Path

def verify_results(results_file: str):
    """Verify test results"""
    with open(results_file) as f:
        data = json.load(f)
    
    total = data["total"]
    successful = data["successful"]
    failed = data["failed"]
    
    print(f"\n=== Verification ===")
    print(f"Total: {total}")
    print(f"Successful: {successful}")
    print(f"Failed: {failed}")
    print(f"Success Rate: {successful/total*100:.1f}%")
    
    if failed > 0:
        print(f"\nFailed Tests:")
        for result in data["results"]:
            if result["status"] == "failed":
                print(f"  - {result['test_id']}: {result.get('error', 'Unknown')}")
    
    # Verify outputs exist
    print(f"\nOutput Files:")
    for result in data["results"]:
        if result["status"] == "success":
            if Path(result["output_path"]).exists():
                size = Path(result["output_path"]).stat().st_size
                print(f"  ✓ {result['test_id']}: {size} bytes")
            else:
                print(f"  ✗ {result['test_id']}: Missing output file")

if __name__ == "__main__":
    verify_results("./test-results/9-tests-results.json")
```

---

## 7. Best Practices

### 7.1 Local Server Maintenance

1. **Keep ComfyUI Updated:** Regularly update to latest version
2. **Monitor Resources:** Watch GPU/CPU usage
3. **Backup Models:** Periodically backup downloaded models
4. **Clear Cache:** Remove old job data regularly

### 7.2 Test Execution

1. **Validate Prompts:** Check prompt structure before running
2. **Monitor Execution:** Watch for errors during tests
3. **Verify Outputs:** Check all outputs are valid
4. **Document Issues:** Record any problems encountered

### 7.3 Security

1. **Localhost Only:** Never expose local server externally
2. **No Credentials:** Don't store API keys for local mode
3. **Firewall:** Restrict server access
4. **Regular Audits:** Review access logs

---

## 8. Questions and Decisions Required

### Questions

1. **Hardware:** What GPU will be used?
2. **Models:** Which models are required for testing?
3. **Timeline:** When must testing be complete?
4. **Parallelism:** Can tests run in parallel?

### Decisions Required

1. **Approve local testing** — Yes/No
2. **Allocate hardware resources** — Budget and equipment
3. **Set timeline** — Completion deadline
4. **Assign responsibility** — Who will run tests?

---

## 9. Next Steps

1. **Review this document** — Understand local testing approach
2. **Make decision** — Approve or reject local testing
3. **Allocate resources** — Hardware, time, budget
4. **Set up server** — Install ComfyUI, download models
5. **Run tests** — Execute test suite, record results
6. **Analyze results** — Compare models, select winners
7. **Document findings** — Record lessons learned

---

## 10. Notes

### Cost Comparison Summary

| Approach | Total Cost | One-Time Cost | Per-Test Cost |
|----------|------------|---------------|---------------|
| Cloud (High) | $12,860 | $0 | $148/ test |
| Cloud (Low) | $8.88 | $0 | $0.10/ test |
| Local | ~$10-15 | ~$480 | ~$0.12/ test (amortized) |

### Recommendations

1. **Use local testing** for model selection (cost savings)
2. **Use cloud testing** only for final validation
3. **Invest in hardware** for long-term savings
4. **Document everything** for reproducibility
