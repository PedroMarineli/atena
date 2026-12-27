from pathlib import Path

from django.conf import settings
from django.core.checks import Tags, run_checks
from django.test import SimpleTestCase


class StaticFilesConfigTest(SimpleTestCase):
    def test_no_staticfiles_w004_warning(self):
        issues = run_checks(tags=[Tags.staticfiles])
        issue_ids = [issue.id for issue in issues]
        self.assertNotIn('staticfiles.W004', issue_ids)
        self.assertEqual(issues, [])

    def test_configured_staticfiles_dirs_exist(self):
        for entry in settings.STATICFILES_DIRS:
            directory = entry[1] if isinstance(entry, (tuple, list)) else entry
            self.assertTrue(
                Path(directory).is_dir(),
                f'Configured STATICFILES_DIRS path does not exist: {directory}',
            )
