"""
Custom Django management command for running comprehensive tests.
"""
from django.core.management.base import BaseCommand
from django.test.utils import get_runner
from django.conf import settings
import subprocess
import sys
import os


class Command(BaseCommand):
    help = 'Run comprehensive test suite with coverage and reporting'
    
    def add_arguments(self, parser):
        parser.add_argument(
            '--unit',
            action='store_true',
            help='Run only unit tests',
        )
        parser.add_argument(
            '--integration',
            action='store_true',
            help='Run only integration tests',
        )
        parser.add_argument(
            '--celery',
            action='store_true',
            help='Run only Celery tests',
        )
        parser.add_argument(
            '--coverage',
            action='store_true',
            help='Generate coverage report',
        )
        parser.add_argument(
            '--html-report',
            action='store_true',
            help='Generate HTML coverage report',
        )
        parser.add_argument(
            '--verbose',
            action='store_true',
            help='Verbose output',
        )
    
    def handle(self, *args, **options):
        """Run the test suite with specified options."""
        
        # Build pytest command
        cmd = ['pytest']
        
        # Add test markers based on options
        if options['unit']:
            cmd.extend(['-m', 'unit'])
        elif options['integration']:
            cmd.extend(['-m', 'integration'])
        elif options['celery']:
            cmd.extend(['-m', 'celery'])
        
        # Add coverage options
        if options['coverage'] or options['html_report']:
            cmd.extend([
                '--cov=apps',
                '--cov-report=term-missing',
                '--cov-fail-under=80'
            ])
            
            if options['html_report']:
                cmd.extend(['--cov-report=html'])
        
        # Add verbosity
        if options['verbose']:
            cmd.extend(['-v'])
        
        # Add other useful options
        cmd.extend([
            '--tb=short',
            '--strict-markers',
            '--disable-warnings'
        ])
        
        self.stdout.write(
            self.style.SUCCESS(f'Running command: {" ".join(cmd)}')
        )
        
        # Set environment variables for testing
        os.environ['DJANGO_SETTINGS_MODULE'] = 'jewelry_store.settings'
        os.environ['CELERY_TASK_ALWAYS_EAGER'] = 'True'
        
        # Run pytest
        result = subprocess.run(cmd, cwd=settings.BASE_DIR)
        
        # Print results
        if result.returncode == 0:
            self.stdout.write(
                self.style.SUCCESS('All tests passed!')
            )
            
            if options['html_report']:
                report_path = os.path.join(settings.BASE_DIR, 'htmlcov', 'index.html')
                self.stdout.write(
                    self.style.SUCCESS(f'HTML coverage report: {report_path}')
                )
        else:
            self.stdout.write(
                self.style.ERROR('Some tests failed!')
            )
            
        return result.returncode
