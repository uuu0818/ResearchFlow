import unittest
from unittest.mock import patch
import app

item=dict(title='Example',summary='sample',link='https://example.org')
class TestFlow(unittest.TestCase):
    @patch('app.search',side_effect=[[],[item,item]])
    def test_fallback(self,search):
        result=app.run('test')
        self.assertEqual(len(result['rows']),1)
        self.assertEqual(search.call_args.args[0],'wiki')

    @patch.dict(app.os.environ,DEEPSEEK_API_KEY='mock')
    @patch('app.search',side_effect=[[],[item]])
    @patch('app.model',side_effect=['{"tool":"papers","query":"a"}','{"tool":"wiki","query":"b"}','{"tool":"finish","coverage":{"1":["S1"]}}','invalid [S2]'])
    def test_review(self,model,search):
        result=app.run('test',True)
        self.assertEqual(search.call_count,2)
        self.assertNotIn('S2',result['report'])
        self.assertIn('综合失败',result['trace'][-1])

    @patch.dict(app.os.environ,DEEPSEEK_API_KEY='mock')
    @patch('app.search',return_value=[item])
    @patch('app.model',side_effect=['{"tool":"papers","query":"a"}','{"tool":"finish","coverage":{"1":["S1"]}}','ok [S1]'])
    def test_finish(self,model,search):
        self.assertIn('ok [S1]',app.run('test',True)['report'])
        search.assert_called_once()

class TestFailure(unittest.TestCase):
    @patch.dict(app.os.environ,DEEPSEEK_API_KEY='mock')
    @patch('app.search',return_value=[item])
    @patch('app.model')
    def test_http(self,model,search):
        err=app.HTTPError('https://example.org',401,'secret',{},None)
        model.side_effect=[err,'{"tool":"papers","query":"a"}',err]
        first=app.run('test',True)
        self.assertIn('HTTP 401',first['trace'][0])
        self.assertNotIn('secret',str(first))
        self.assertEqual(len(app.run('test',True)['rows']),1)

class TestEvidence(unittest.TestCase):
    def test_clean(self):
        self.assertEqual(app.clean('&lt;div&gt;AI&amp;nbsp;test&lt;/div&gt;'),'AI test')
        self.assertEqual(app.clean('Complete. '+'x'*1200),'Complete. …（已截取）')

    @patch.dict(app.os.environ,DEEPSEEK_API_KEY='mock')
    @patch('app.search',side_effect=[[dict(item,summary='')],[dict(item,title='Other')]])
    @patch('app.model',side_effect=['{"tool":"papers","query":"a"}','{"tool":"finish"}','{"tool":"wiki","query":"b"}','{"coverage":{"1":["S1"]}}','ok [S2]'])
    def test_no_early_stop(self,model,search):
        out=app.run('test',True)
        self.assertIn('三轮上限',''.join(out['trace']))
        self.assertEqual([x['ref'] for x in model.call_args.args[1][1]],['S2'])

        self.assertIn('尚缺直接证据', out['report'])

    def test_partial_coverage(self):
        rows = [dict(item, ref='S1'), dict(item, ref='S2', summary='')]
        self.assertEqual(app.coverage_gaps(
            {'coverage': {'1': ['S1'], '2': ['S2'], '3': ['S99']}},
            ['方法', '能力', '局限'], rows), ['能力', '局限'])

    @patch.dict(app.os.environ, DEEPSEEK_API_KEY='mock')
    @patch('app.search', side_effect=[[item], [dict(item,title='&lt;p&gt;Example&lt;/p&gt;')]])
    @patch('app.model', side_effect=[
        '{"tool":"papers","query":"agent benchmarks"}',
        '{"tool":"finish","coverage":{"1":["S1"],"2":["S1"]}}',
        '{"tool":"finish","coverage":{"1":["S1"],"2":["S1"]}}',
        'Conclusion [S1]',
    ])
    def test_multi_question_requires_second_search(self, model, search):
        result = app.run('有哪些方法？有什么局限？', True)
        self.assertEqual(search.call_count, 2)
        self.assertEqual(len(result['rows']), 1)
