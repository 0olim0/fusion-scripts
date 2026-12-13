import adsk.core
import adsk.fusion
import json
import os
import threading
import traceback
import urllib.error
import urllib.request

APP_NAME = 'Vibe Assistant'
POLL_SECONDS = 90
JOB_PREFIX = 'vibe/job-'
RAW_BASE = 'https://raw.githubusercontent.com'
API_BASE = 'https://api.github.com/repos'

_app = None
_ui = None
_stop_event = threading.Event()
_thread = None
_state_lock = threading.Lock()
_state = {}


def _script_dir():
    return os.path.dirname(os.path.abspath(__file__))


def _load_state():
    global _state
    path = os.path.join(_script_dir(), 'vibe_state.json')
    if os.path.exists(path):
        try:
            with open(path, 'r') as f:
                _state = json.load(f)
        except Exception:
            _state = {}
    if not isinstance(_state, dict):
        _state = {}
    if not isinstance(_state.get('branches'), dict):
        _state['branches'] = {}


def _save_state():
    path = os.path.join(_script_dir(), 'vibe_state.json')
    try:
        with open(path, 'w') as f:
            json.dump(_state, f)
    except Exception:
        pass


def _http_json(url):
    req = urllib.request.Request(url, headers={
        'User-Agent': 'vibe-assistant',
        'Accept': 'application/vnd.github+json',
    })
    with urllib.request.urlopen(req, timeout=20) as r:
        return json.loads(r.read().decode('utf-8'))


def _http_text(url):
    req = urllib.request.Request(url, headers={'User-Agent': 'vibe-assistant'})
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.read().decode('utf-8')


def _list_job_branches(repo):
    data = _http_json('{}/{}/branches?per_page=100'.format(API_BASE, repo))
    names = []
    for b in data:
        if isinstance(b, dict) and str(b.get('name', '')).startswith(JOB_PREFIX):
            names.append(b['name'])
    return sorted(names)


def _exec_script(code, filename):
    ns = {}
    try:
        compiled = compile(code, filename, 'exec')
        exec(compiled, ns)
        run_fn = ns.get('run')
        if not callable(run_fn):
            raise RuntimeError('le script ne definit pas run(context)')
        run_fn({})
        return True, None
    except Exception:
        return False, traceback.format_exc()


def _fetch_queue(repo, branch):
    url = '{}/{}/{}/queue.json'.format(RAW_BASE, repo, branch)
    try:
        return json.loads(_http_text(url)), None
    except urllib.error.HTTPError as e:
        if e.code == 404:
            return None, 'no-queue'
        return None, 'transient'
    except Exception:
        return None, 'transient'


def _process_repo(repo):
    for branch in _list_job_branches(repo):
        with _state_lock:
            seen = _state['branches'].get(branch)
        if seen:
            continue
        queue, err = _fetch_queue(repo, branch)
        if queue is None:
            if err == 'no-queue':
                with _state_lock:
                    _state['branches'][branch] = 'no-queue'
                    _save_state()
            continue
        results = []
        for job in queue.get('jobs', []):
            name = job if isinstance(job, str) else job.get('file')
            if not name:
                continue
            try:
                code = _http_text('{}/{}/{}/jobs/{}'.format(RAW_BASE, repo, branch, name))
            except Exception:
                results.append((name, False, traceback.format_exc()))
                continue
            ok, exec_err = _exec_script(code, name)
            results.append((name, ok, exec_err))
        errors = [r for r in results if not r[1]]
        with _state_lock:
            _state['branches'][branch] = 'ok' if not errors else 'errors'
            _save_state()
        if errors:
            msg = '{} : une erreur est survenue\n\n'.format(APP_NAME)
            for name, _ok, exec_err in errors:
                msg += '--- {} ---\n{}\n'.format(name, exec_err)
            _ui.messageBox(msg)


def _poll_loop():
    cfg_path = os.path.join(_script_dir(), 'vibe_config.json')
    try:
        with open(cfg_path, 'r') as f:
            repo = json.load(f)['repo']
    except Exception:
        return
    while not _stop_event.is_set():
        try:
            _process_repo(repo)
        except Exception:
            pass
        _stop_event.wait(POLL_SECONDS)


def run(context):
    global _app, _ui, _thread
    try:
        _app = adsk.core.Application.get()
        _ui = _app.userInterface
        _load_state()
        _thread = threading.Thread(target=_poll_loop, daemon=True)
        _thread.start()
        _ui.messageBox(
            '{} demarre.\n\n'
            'Reste sur cette fenetre Fusion : quand tu demandes une piece a Vibe, '
            'elle apparaitra ici automatiquement (verifie toutes les ~90 secondes).'.format(APP_NAME)
        )
    except Exception:
        if _ui:
            _ui.messageBox('Echec du demarrage:\n{}'.format(traceback.format_exc()))


def stop(context):
    _stop_event.set()
