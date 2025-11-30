import base64
import json
import sys
from pathlib import Path
import httpx

TOKEN = sys.argv[1]
OWNER = sys.argv[2]
REPO = sys.argv[3]
SOURCE = Path(sys.argv[4])

if not SOURCE.exists():
    print('Source file not found:', SOURCE)
    sys.exit(2)

headers = {
    'Authorization': f'token {TOKEN}',
    'Accept': 'application/vnd.github+json'
}
client = httpx.Client(headers=headers, timeout=30.0)

repo_api = f'https://api.github.com/repos/{OWNER}/{REPO}'
print('Querying repo info...')
resp = client.get(repo_api)
if resp.status_code != 200:
    print('Error fetching repo:', resp.status_code, resp.text)
    sys.exit(3)
repo = resp.json()
print('Repo OK:', repo.get('full_name'), 'default_branch=', repo.get('default_branch'))

def upload_via_put(path, content_b64, branch):
    print('Attempting PUT contents ->', path, 'branch', branch)
    url = f'https://api.github.com/repos/{OWNER}/{REPO}/contents/{path}'
    body = { 'message': f'Add {path} (deployed via assistant)', 'content': content_b64, 'branch': branch }
    r = client.put(url, json=body)
    return r

content = SOURCE.read_bytes()
content_b64 = base64.b64encode(content).decode('ascii')
path = SOURCE.name

def create_initial_commit_with_file(path, blob_sha, branch='main'):
    # create a tree with the blob
    print('Creating tree and initial commit for branch', branch)
    tree_body = { 'tree': [ { 'path': path, 'mode': '100644', 'type': 'blob', 'sha': blob_sha } ] }
    tree = client.post(f'https://api.github.com/repos/{OWNER}/{REPO}/git/trees', json=tree_body)
    if tree.status_code >= 400:
        print('Failed to create tree', tree.status_code, tree.text)
        return None
    tree_sha = tree.json()['sha']
    # create commit without parents
    commit_body = { 'message': f'Initial commit: add {path}', 'tree': tree_sha, 'parents': [] }
    commit = client.post(f'https://api.github.com/repos/{OWNER}/{REPO}/git/commits', json=commit_body)
    if commit.status_code >= 400:
        print('Failed to create commit', commit.status_code, commit.text)
        return None
    commit_sha = commit.json()['sha']
    # create branch ref
    ref_body = { 'ref': f'refs/heads/{branch}', 'sha': commit_sha }
    ref = client.post(f'https://api.github.com/repos/{OWNER}/{REPO}/git/refs', json=ref_body)
    if ref.status_code not in (201,200):
        print('Failed to create ref', ref.status_code, ref.text)
        return None
    print('Created initial branch', branch, 'commit', commit_sha)
    return commit_sha

# Upload via REST
default_branch = repo.get('default_branch')
if not default_branch:
    print('Repo has no default branch; will use main')
    target_branch = 'main'
else:
    target_branch = default_branch

# First try: content PUT on target_branch
r = upload_via_put(path, content_b64, target_branch)
if r.status_code in (200, 201):
    print('Uploaded via contents API:', r.status_code)
    commit_sha = r.json()['commit']['sha']
else:
    print('PUT failed:', r.status_code)
    print(r.text)
    # possibly empty repo or permission issue; try alternative route
    if r.status_code == 404 and not default_branch:
        # create blob
        blob = client.post(f'https://api.github.com/repos/{OWNER}/{REPO}/git/blobs', json={'content': content_b64, 'encoding': 'base64'})
        if blob.status_code >= 400:
            print('Failed to create blob', blob.status_code, blob.text)
            sys.exit(4)
        blob_sha = blob.json()['sha']
        commit_sha = create_initial_commit_with_file(path, blob_sha, branch=target_branch)
        if not commit_sha:
            sys.exit(5)
    else:
        print('Unhandled failure or insufficient permission')
        sys.exit(6)

print('Commit SHA for file:', commit_sha)
# Create or update gh-pages branch to point to commit_sha
ref_url = f'https://api.github.com/repos/{OWNER}/{REPO}/git/refs/heads/gh-pages'
print('Creating/updating gh-pages ref...')
ref = client.get(ref_url)
if ref.status_code == 200:
    # update ref
    print('gh-pages exists — updating to new commit')
    res = client.patch(ref_url, json={'sha': commit_sha, 'force': True})
    if res.status_code >= 400:
        print('Failed to update gh-pages ref', res.status_code, res.text)
else:
    # create ref
    res = client.post(f'https://api.github.com/repos/{OWNER}/{REPO}/git/refs', json={'ref': 'refs/heads/gh-pages', 'sha': commit_sha})
    if res.status_code >= 400:
        print('Failed to create gh-pages ref', res.status_code, res.text)

# Try to enable Pages
pages_url = f'https://api.github.com/repos/{OWNER}/{REPO}/pages'
print('Attempting to enable GitHub Pages...')
pages_resp = client.post(pages_url, json={'source': {'branch': 'gh-pages', 'path': '/'}})
if pages_resp.status_code in (201, 200):
    print('Pages enabled:', pages_resp.json().get('html_url'))
else:
    print('Pages API response:', pages_resp.status_code, pages_resp.text)

print('\nFinal expected Pages URL: https://{OWNER}.github.io/{REPO}/{path}'.format(OWNER=OWNER, REPO=REPO, path=path))
print('\nDone')
