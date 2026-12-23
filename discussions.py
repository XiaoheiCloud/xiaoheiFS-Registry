"""Create one discussion for each approved official plugin. Never post user reviews."""
import json, os, subprocess, time
from pathlib import Path
import yaml

def api(query, **variables):
    payload=json.dumps(dict(query=query,variables=variables))
    data=json.loads(subprocess.check_output(['gh','api','graphql','--input','-'],text=True,input=payload))
    if data.get('errors'): raise RuntimeError(data['errors'])
    return data['data']

def main():
    if os.environ['GITHUB_REPOSITORY']!='XiaoheiCloud/xiaoheiFS-Registry': raise ValueError('Unexpected repository')
    repo=api('''{repository(owner:"XiaoheiCloud",name:"xiaoheiFS-Registry"){
        id discussionCategories(first:50){nodes{id name}}
        discussions(first:100){nodes{number title author{login}}}
    }}''')['repository']
    category=next(c['id'] for c in repo['discussionCategories']['nodes'] if c['name']=='General')
    discussions=repo['discussions']['nodes']
    for path in sorted(Path('plugins').glob('xiaohei.*.yaml')):
        item=yaml.safe_load(path.read_text())
        if item['id']!=path.stem or item['publisher']!='xiaohei': raise ValueError('Invalid identity')
        if item.get('discussion'): continue
        title=f"[{item['id']}] {item['title']}"
        found=next((d for d in discussions if d['title']==title and (d['author'] or {}).get('login')=='github-actions'),None)
        if not found:
            body=f"""欢迎分享「{item['title']}」的使用体验或提出问题。请注明插件版本和运行环境，勿公开密钥、订单号、个人资料或完整日志。

直接留言即可讨论。评分时请参考以下格式，首行填 1 到 5 星，每位用户只统计最近一次评分。

```text
/rate 5
version: {item['versions'][-1]['version']}
在这里写下使用体验
```"""
            found=api('mutation($input:CreateDiscussionInput!){createDiscussion(input:$input){discussion{number}}}',input=dict(repositoryId=repo['id'],categoryId=category,title=title,body=body))['createDiscussion']['discussion']
            time.sleep(3)
        number=int(found['number'])
        path.write_text(f'discussion: {number}\n'+path.read_text())
        print(path.stem,number,flush=True)

if __name__=='__main__':main()
