"""Exercise the review job against two local bare Git repositories, without tokens."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest


class PublishReviews(unittest.TestCase):
    def git(self, *args, cwd=None):
        return subprocess.check_output(
            ['git', *args], cwd=cwd or self.job, env=self.env, text=True
        ).strip()

    @staticmethod
    def executable(path, body):
        path.write_text('#!/bin/sh\nset -eu\n' + body)
        path.chmod(0o700)

    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.job = self.root / 'job'
        self.job.mkdir()
        self.env = dict(
            PATH=f"{self.root}:{os.environ['PATH']}", HOME=str(self.root),
            GH_TOKEN='test', CNB_TOKEN='test', GITHUB_REPOSITORY='example/test',
            GIT_ALLOW_PROTOCOL='file', GIT_CONFIG_NOSYSTEM='1',
        )
        for remote in ('github', 'cnb'):
            self.git('init', '-q', '--bare', '-b', 'main', str(self.root / remote))
        self.git('init', '-q', '-b', 'main')
        self.git('config', '--global', 'user.name', 'fixture')
        self.git('config', '--global', 'user.email', 'test@example.invalid')
        self.git('remote', 'add', 'origin', str(self.root / 'github'))
        self.git('config', f'url.{self.root}/cnb.insteadOf',
                 'https://cnb.cool/XiaoheiCloud/Registry.git')
        for f in ('community.py', 'mirror.sh'):
            shutil.copyfile(Path(__file__).with_name(f), self.job / f)
        (self.job / 'plugins').mkdir()
        (self.job / 'plugins/p.yaml').write_text('id: p\npublisher: test\ndiscussion: 1\n')
        (self.job / 'publishers.yaml').write_text('test: {owner_id: 7}\n')
        (self.job / 'v1').mkdir()
        for f in ('index', 'revoke'):
            (self.job / f'v1/{f}.json').write_text('{}')
        self.git('add', '.')
        self.git('commit', '-qm', 'initial')
        self.git('push', '-q', 'origin', 'main')
        self.git('clone', '-q', str(self.root / 'github'), str(self.root / 'writer'))
        self.executable(self.root / 'gh', """
if [ "$1" = auth ]; then exit 0; fi
test "$1" = api
test -z "${CNB_TOKEN:-}"
echo "$*" | tail -n 1 >> "$HOME/queries"
echo '{"data":{"repository":{"discussion":{"comments":{"nodes":[],"pageInfo":{"hasNextPage":false}}}}}}'
""")
        self.executable(self.root / 'curl', r"""
for arg do url=$arg; done
case "$url" in *cnb.cool*) repo=cnb;; *) repo=github;; esac
file=${url%%\?*}
git --git-dir="$HOME/$repo" show "main:v1/${file##*/}"
""")

    def run_job(self):
        return subprocess.run(['bash', 'mirror.sh', 'reviews'], cwd=self.job,
                              env=self.env, capture_output=True, text=True, timeout=25)

    def test_catalog_push_while_review_is_being_published(self):
        self.executable(self.job / '.git/hooks/pre-push', """
if [ "$1" = origin ] && [ ! -f "$HOME/advanced" ]; then
    touch "$HOME/advanced"
    unset GIT_DIR GIT_WORK_TREE GIT_INDEX_FILE GIT_PREFIX
    cd "$HOME/writer"
    echo '{"new":true}' > v1/index.json
    echo 'id: p\npublisher: test\ndiscussion: 2' > plugins/p.yaml
    git commit -qam 'new catalog'
    git push -q origin main
fi
""")
        result = self.run_job()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn('number=2', (self.root / 'queries').read_text())
        for remote in ('github', 'cnb'):
            repo = self.root / remote
            self.assertEqual(self.git('show', 'main:v1/index.json', cwd=repo), '{"new":true}')
            self.assertEqual(json.loads(self.git('show', 'main:v1/reviews.json', cwd=repo)), {'p': []})
            self.assertEqual(self.git('rev-list', '--count', 'main', cwd=repo), '3')
        # Reusing the original event checkout must not create a new commit.
        self.git('switch', '-q', '--detach', 'main')
        result = self.run_job()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.git('rev-list', '--count', 'HEAD'), '3')

    def test_retries_are_bounded_when_catalog_keeps_advancing(self):
        self.executable(self.job / '.git/hooks/pre-push', """
unset GIT_DIR GIT_WORK_TREE GIT_INDEX_FILE GIT_PREFIX
cd "$HOME/writer"
git commit -q --allow-empty -m 'another catalog change'
git push -q origin main
""")
        self.assertNotEqual(self.run_job().returncode, 0)
        self.assertEqual(len((self.root / 'queries').read_text().splitlines()), 4)
        self.assertFalse((self.root / 'cnb/refs/heads/main').exists())

    def test_rejected_push_without_new_commit_fails_closed(self):
        self.executable(self.root / 'github/hooks/pre-receive', 'exit 1\n')
        self.assertNotEqual(self.run_job().returncode, 0)
        self.assertEqual(len((self.root / 'queries').read_text().splitlines()), 1)
        self.assertEqual(self.git('rev-list', '--count', 'main', cwd=self.root / 'github'), '1')
        self.assertFalse((self.root / 'cnb/refs/heads/main').exists())
