import getpass, os, webbrowser
from app import ThreadingHTTPServer, Handler
ThreadingHTTPServer.allow_reuse_address=False
with ThreadingHTTPServer(('127.0.0.1',8771),Handler) as server:
    key=getpass.getpass('DeepSeek API Key（输入隐藏，回车跳过）> ').strip()
    if key:
        os.environ['DEEPSEEK_API_KEY']=key
    print('http://127.0.0.1:8771/  保持本窗口打开，Ctrl+C 停止')
    webbrowser.open('http://127.0.0.1:8771/')
    server.serve_forever()
