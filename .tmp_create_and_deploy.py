import sys, base64, httpx, json
from pathlib import Path

TOKEN = sys.argv[1]
REPO = sys.argv[2] if len(sys.argv) > 2 else 'fragment-order-webapp'
SOURCE = Path(sys.argv[3]) if len(sys.argv) > 3 else Path('pyton/order_confirmation.html')

headers = {'Authorization': f'token {TOKEN}', 'Accept': 'application/vnd.github+json'}
client = httpx.Client(headers=headers, timeout=30.0)

# 1) get user
r = client.get('https://api.github.com/user')
if r.status_code != 200:
    print('Failed to query token owner:', r.status_code, r.text)
    sys.exit(2)
owner = r.json()['login']
print('Owner:', owner)

# 2) try to create repo
payload = {'name': REPO, 'private': False, 'description': 'Fragment order confirmation WebApp (auto-deploy)'}
cr = client.post('https://api.github.com/user/repos', json=payload)
if cr.status_code == 201:
    print('Repo created:', cr.json()['full_name'])
elif cr.status_code == 422:
    print('Repo already exists or name conflict — proceeding')
else:
    print('Create repo response:', cr.status_code, cr.text)
    # if 403, might lack permissions
    if cr.status_code == 403:
        print('Permission error: token likely lacks repo/public_repo scope')
    # continue, maybe repo exists already

# 3) make sure repo exists
repo_api = f'https://api.github.com/repos/{owner}/{REPO}'
repo_r = client.get(repo_api)
if repo_r.status_code != 200:
    print('Could not find repo after create attempt:', repo_r.status_code, repo_r.text)
    sys.exit(3)
print('Repository OK:', repo_r.json().get('full_name'))

if not SOURCE.exists():
    print('Source file missing:', SOURCE)
    sys.exit(4)

content = SOURCE.read_bytes()
content_b64 = base64.b64encode(content).decode('ascii')
path = SOURCE.name

# 4) upload via contents API to main (or repo default branch)
branch = repo_r.json().get('default_branch') or 'main'
put_url = f'https://api.github.com/repos/{owner}/{REPO}/contents/{path}'
put_body = {'message': f'Add {path} (auto deploy)', 'content': content_b64, 'branch': branch}
put_r = client.put(put_url, json=put_body)
if put_r.status_code in (200,201):
    commit_sha = put_r.json()['commit']['sha']
    print('Uploaded via contents API, commit:', commit_sha)
else:
    print('PUT failed:', put_r.status_code, put_r.text)
    # if 404 and repo empty — create initial commit flow
    if put_r.status_code == 404 and not repo_r.json().get('default_branch'):
        # create blob
        blob = client.post(f'https://api.github.com/repos/{owner}/{REPO}/git/blobs', json={'content': content_b64, 'encoding': 'base64'})
        if blob.status_code >= 400:
            print('Failed to create blob', blob.status_code, blob.text)
            sys.exit(6)
        blob_sha = blob.json()['sha']
        # create tree
        tree = client.post(f'https://api.github.com/repos/{owner}/{REPO}/git/trees', json={'tree': [{'path': path, 'mode': '100644', 'type': 'blob', 'sha': blob_sha}]})
        if tree.status_code >= 400:
            print('Failed to create tree', tree.status_code, tree.text); sys.exit(7)
        tree_sha = tree.json()['sha']
        # create commit
        commit = client.post(f'https://api.github.com/repos/{owner}/{REPO}/git/commits', json={'message': f'Initial commit: add {path}', 'tree': tree_sha, 'parents': []})
        if commit.status_code >= 400:
            print('Failed to create commit', commit.status_code, commit.text); sys.exit(8)
        commit_sha = commit.json()['sha']
        # create ref
        ref = client.post(f'https://api.github.com/repos/{owner}/{REPO}/git/refs', json={'ref': f'refs/heads/{branch}', 'sha': commit_sha})
        if ref.status_code >= 400:
            print('Failed to create branch ref', ref.status_code, ref.text); sys.exit(9)
        print('Initial branch created:', branch, 'commit', commit_sha)
    else:
        print('Unhandled failure while uploading content; check token permissions and repo settings')
        sys.exit(10)

# 5) create or update gh-pages branch to the same commit sha
commit_sha = commit_sha
ref_url = f'https://api.github.com/repos/{owner}/{REPO}/git/refs/heads/gh-pages'
ref_r = client.get(ref_url)
if ref_r.status_code == 200:
    print('gh-pages exists — updating to', commit_sha)
    patch = client.patch(ref_url, json={'sha': commit_sha, 'force': True})
    if patch.status_code >= 400:
        print('Failed to update gh-pages:', patch.status_code, patch.text)
else:
    create_ref = client.post(f'https://api.github.com/repos/{owner}/{REPO}/git/refs', json={'ref': 'refs/heads/gh-pages', 'sha': commit_sha})
    if create_ref.status_code >= 400:
        print('Failed to create gh-pages ref:', create_ref.status_code, create_ref.text)
    else:
        print('gh-pages branch created')

# 6) attempt to enable Pages
pages_url = f'https://api.github.com/repos/{owner}/{REPO}/pages'
pages_resp = client.post(pages_url, json={'source': {'branch': 'gh-pages', 'path': '/'}})
if pages_resp.status_code in (201,200):
    print('Pages enabled:', pages_resp.json().get('html_url'))
else:
    print('Pages API response:', pages_resp.status_code, pages_resp.text)

print('\nPublic URL (expected): https://%s.github.io/%s/%s' % (owner, REPO, path))
print('Done.')
