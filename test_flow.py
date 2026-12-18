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
    @patch('app.model',side_effect=['{"tool":"papers","query":"a"}','{"tool":"wiki","query":"b"}','{"tool":"finish"}','invalid [S2]'])
    def test_review(self,model,search):
        result=app.run('test',True)
        self.assertEqual(search.call_count,2)
        self.assertNotIn('S2',result['report'])
        self.assertIn('综合失败',result['trace'][-1])

    @patch.dict(app.os.environ,DEEPSEEK_API_KEY='mock')
    @patch('app.search',return_value=[item])
    @patch('app.model',side_effect=['{"tool":"papers","query":"a"}','{"tool":"finish"}','ok [S1]'])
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
    @patch('app.model',side_effect=['{"tool":"papers","query":"a"}','{"tool":"finish"}','{"tool":"wiki","query":"b"}','ok [S2]'])
    def test_no_early_stop(self,model,search):
        out=app.run('test',True)
        self.assertIn('三轮上限',''.join(out['trace']))
        self.assertEqual([x['ref'] for x in model.call_args.args[1][1]],['S2'])
