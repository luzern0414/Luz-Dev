"""Reader-facing references survive rendering; archive evidence is not semantic proof."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
import tech_plan


class DocumentCitationTests(unittest.TestCase):
    def plan(self, url='https://docs.example.org/spec?a=1&b=2'):
        return {'title': '证据说明', 'sections': [{'id': 'summary', 'title': '技术选择',
                'blocks': [{'type': 'p', 'text': '这是本次方案推导 [S1]。'}]}],
                'research': {'sources': [{'id': 'S1', 'title': '<官方规范>', 'url': url,
                    'publisher': '发布方', 'read': False}]}}

    def test_body_citation_has_a_real_bibliography_target(self):
        page = tech_plan.render_plan(self.plan())
        self.assertIn('href="#src-S1"', page)
        self.assertIn('id="src-S1"', page)
        self.assertIn('参考来源', page)
        self.assertIn('https://docs.example.org/spec?a=1&amp;b=2', page)
        self.assertIn('&lt;官方规范&gt;', page)
        self.assertNotIn('<官方规范>', page)

    def test_unread_source_is_not_presented_as_verified(self):
        page = tech_plan.render_plan(self.plan())
        self.assertIn('待核实', page)
        self.assertNotIn('已核实', page)

    def test_unsafe_source_urls_never_become_links(self):
        for url in ['javascript:alert(1)', 'data:text/html,evil', 'https://user:secret@example.org', 'https://example.org/\nmalformed']:
            with self.subTest(url=url):
                page = tech_plan.render_plan(self.plan(url))
                self.assertNotIn('href="' + url, page)
                self.assertIn('链接无效', page)

    def test_valid_table_citation_is_not_erased(self):
        page = tech_plan.render_block({'type': 'table', 'columns': ['决定', '依据'], 'rows': [['采用方案', '[S1]']]})
        self.assertIn('href="#src-S1"', page)


if __name__ == '__main__':
    unittest.main()
