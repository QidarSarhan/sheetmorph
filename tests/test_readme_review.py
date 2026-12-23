"""Check the generated SheetMorph README in both languages."""
import json
from pathlib import Path
import re
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
import build


class ReadmeReviewTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.src = build.load_sources(str(ROOT))
        cls.en = build.render_readme(cls.src, '', 'en')
        cls.ar = build.render_readme(cls.src, '', 'ar')

    def test_all_declared_limits_render_in_both_languages(self):
        for key, text in [('limits', self.en), ('limits_ar', self.ar)]:
            for limit in self.src['product'][key]:
                self.assertIn(limit, text)
        self.assertEqual(len(self.src['product']['limits']), len(self.src['product']['limits_ar']))

    def test_arabic_terms_and_no_unpaired_caps(self):
        for term in ('كشف المراجع الدائرية', 'نقل الأسماء من نظام كتابة إلى آخر', 'استنتاج للمخطط'):
            self.assertIn(term, self.ar)
        for term in ('كشف الدوران', 'النقل الصوتي', 'نقل حرفي للأسماء', '8 MiB', '32 MiB', '100000'):
            self.assertNotIn(term, self.ar)

    def test_arabic_install_has_no_untranslated_prose(self):
        install = self.ar.split(build.INSTALL_START, 1)[1].split(build.INSTALL_END, 1)[0]
        # Vendor rows intentionally remain a labelled English technical reference.
        for line in install.splitlines():
            if not line.strip() or line.startswith(('|', '<')):
                continue
            self.assertRegex(line, r'[؀-ۿ]')
        for token in ('Agent Plugins 1.0.0', 'plugin.json', 'mcp.json',
                      'skills/sheetmorph/SKILL.md'):
            self.assertIn(token, install)
        self.assertIn('للتحقق من اكتشاف المهارة', install)
        self.assertIn('https://github.com/QidarSarhan/sheetmorph/releases', install)

    def test_development_commands_and_notes_match(self):
        command_blocks = lambda text: re.findall(r'```console\n(.*?)```', text, re.S)
        self.assertEqual(command_blocks(self.en), command_blocks(self.ar))
        for text in (self.en, self.ar):
            self.assertEqual(text.count('\npython -I tools/build.py\n'), 1)
            self.assertNotIn('BUILD-REPORT.md', text)
        self.assertNotIn('إخفاقات سطر الأوامر', self.ar)
        self.assertNotIn('رموز 0', self.ar)

    def test_quick_start_discloses_balance_fields(self):
        for text, heading, fields in (
            (self.en, '## Quick start', ('entry IDs', 'currency', 'source amounts')),
            (self.ar, '## البدء السريع', ('معرّفات القيود', 'العملة', 'المبالغ الأصلية')),
        ):
            section = text.split(heading, 1)[1].split('\n## ', 1)[0]
            for field in fields:
                self.assertIn(field, section)

    def test_launch_kit_uses_public_repository(self):
        kit = build.gen_launch_md(self.src)
        self.assertIn('github.com/' + self.src['product']['repo'], kit)
        self.assertNotIn('Use after the repository is public', kit)
        self.assertNotIn('with the real repository first', kit)

    def test_funding_template_has_no_placeholder_accounts(self):
        template = (ROOT / '.github/FUNDING.yml.template').read_text(encoding='utf-8')
        self.assertNotRegex(template, r'_(USERNAME|SLUG|FUNDING_URL)\b')

    def test_version_claim_and_example_evidence(self):
        for text in (self.en, self.ar):
            self.assertNotIn('3.10+', text)
            self.assertIn('examples/demo_noor.csv)', text)
            self.assertIn('references/contracts.md)', text)
            self.assertIn('250.0000', text)
        self.assertNotIn('Python 3.10 or newer', self.en)
        self.assertNotIn('Python 3.10 أو أحدث', self.ar)
        self.assertIn('Python versions listed for the unit tests above', self.en)
        self.assertIn('إصدارات Python المذكورة في صف الاختبارات أعلاه', self.ar)
        self.assertIn('references are in English', self.en)
        self.assertIn('باللغة الإنجليزية', self.ar)
        self.assertIn('Another project uses the same name', self.en)
        self.assertIn('يستخدم مشروع آخر الاسم نفسه', self.ar)

    def test_install_localization_retains_paths_and_status(self):
        self.assertIn('للتحقق من اكتشاف المهارة', self.ar)
        self.assertIn('<div dir="ltr">', self.ar)
        for vendor in build.VENDORS:
            path = 'vendors/%s/INSTALL.md' % vendor['dir']
            self.assertIn(path, self.en)
            self.assertIn(path, self.ar)
        links = lambda text: set(re.findall(r'\]\(([^)]+)\)', text))
        # Language navigation and localized story images intentionally differ.
        normalize = lambda targets: {t for t in targets if not t.startswith('README') and 'story.' not in t}
        self.assertEqual(normalize(links(self.en)), normalize(links(self.ar)))
        self.assertEqual(len(re.findall(r'^## ', self.en, re.M)), len(re.findall(r'^## ', self.ar, re.M)))


if __name__ == '__main__':
    unittest.main()
