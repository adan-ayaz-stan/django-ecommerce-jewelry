#!/usr/bin/env python
"""
Comprehensive test runner script.
Run this script to execute the full test suite with coverage reporting.
"""

import os
import sys
import subprocess
from pathlib import Path

# Add the project root to Python path
PROJECT_ROOT = Path(__file__).parent
sys.path.insert(0, str(PROJECT_ROOT))

# Set environment variables
os.environ['DJANGO_SETTINGS_MODULE'] = 'jewelry_store.settings'
os.environ['CELERY_TASK_ALWAYS_EAGER'] = 'True'  # Run Celery tasks synchronously


def run_command(command, description):
    """Run a shell command and handle errors."""
    print(f"\n{'='*60}")
    print(f"Running: {description}")
    print(f"Command: {' '.join(command)}")
    print(f"{'='*60}")
    
    try:
        result = subprocess.run(command, cwd=PROJECT_ROOT, check=True)
        print(f"✅ {description} completed successfully")
        return True
    except subprocess.CalledProcessError as e:
        print(f"❌ {description} failed with exit code {e.returncode}")
        return False


def main():
    """Run the comprehensive test suite."""
    
    print("🚀 Starting Jewelry Store Test Suite")
    print(f"📁 Project root: {PROJECT_ROOT}")
    
    success_count = 0
    total_tests = 0
    
    # Test categories to run
    test_categories = [
        {
            'name': 'Unit Tests',
            'command': ['pytest', '-m', 'unit', '-v'],
            'required': True
        },
        {
            'name': 'Integration Tests', 
            'command': ['pytest', '-m', 'integration', '-v'],
            'required': True
        },
        {
            'name': 'Celery Tests',
            'command': ['pytest', '-m', 'celery', '-v'],
            'required': False
        },
        {
            'name': 'All Tests with Coverage',
            'command': [
                'pytest', 
                '--cov=apps',
                '--cov-report=html',
                '--cov-report=term-missing',
                '--cov-fail-under=75',
                '-v'
            ],
            'required': True
        }
    ]
    
    # Run Django checks first
    if run_command(['python', 'manage.py', 'check'], 'Django System Check'):
        success_count += 1
    total_tests += 1
    
    # Run each test category
    for test_config in test_categories:
        total_tests += 1
        if run_command(test_config['command'], test_config['name']):
            success_count += 1
        elif test_config['required']:
            print(f"❌ Required test category '{test_config['name']}' failed")
            break
    
    # Run code quality checks
    quality_checks = [
        {
            'name': 'Check for migrations',
            'command': ['python', 'manage.py', 'makemigrations', '--check', '--dry-run'],
            'required': False
        },
        {
            'name': 'Collect static files',
            'command': ['python', 'manage.py', 'collectstatic', '--noinput', '--dry-run'],
            'required': False
        }
    ]
    
    for check in quality_checks:
        total_tests += 1
        if run_command(check['command'], check['name']):
            success_count += 1
    
    # Final results
    print(f"\n{'='*60}")
    print("📊 TEST RESULTS SUMMARY")
    print(f"{'='*60}")
    print(f"✅ Passed: {success_count}")
    print(f"❌ Failed: {total_tests - success_count}")
    print(f"📈 Success Rate: {(success_count/total_tests)*100:.1f}%")
    
    # Coverage report location
    coverage_report = PROJECT_ROOT / 'htmlcov' / 'index.html'
    if coverage_report.exists():
        print(f"📊 HTML Coverage Report: {coverage_report}")
    
    print(f"{'='*60}")
    
    if success_count == total_tests:
        print("🎉 All tests completed successfully!")
        return 0
    else:
        print("⚠️  Some tests failed or had issues")
        return 1


if __name__ == '__main__':
    sys.exit(main())
