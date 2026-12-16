import adsk.core
import base64
import hashlib
import json
import os
import threading
import traceback
import urllib.error
import urllib.request

APP_NAME = 'Vibe Assistant'
VERSION = '2.0.0'
POLL_SECONDS = 90
LIVE_POLL_SECONDS = 2
JOB_PREFIX = 'vibe/job-'
DEFAULT_LIVE_BRANCH = 'vibe/live'
RAW_BASE = 'https://raw.githubusercontent.com'
API_BASE = 'https://api.github.com/repos'

_app = None
_ui = None
_stop_event = threading.Event()
_thread = None
_state_lock = threading.Lock()
_state = {}
_cfg = {}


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
    if not isinstance(_state.get('live_done'), dict):
        _state['live_done'] = {}
    if not isinstance(_state.get('live_failed'), dict):
        _state['live_failed'] = {}


def _save_state():
    path = os.path.join(_script_dir(), 'vibe_state.json')
    try:
        with open(path, 'w') as f:
            json.dump(_state, f)
    except Exception:
        pass


def _load_config():
    path = os.path.join(_script_dir(), 'vibe_config.json')
    try:
        with open(path, 'r') as f:
            return json.load(f)
    except Exception:
        return {}


def _token():
    return str(_cfg.get('token') or '').strip()


def _show_error(title, err):
    path = os.path.join(_script_dir(), 'vibe_last_error.txt')
    try:
        with open(path, 'w') as f:
            f.write(err)
    except Exception:
        pass
    try:
        _ui.messageBox('{}\n\n{}\n\n(Ce texte est aussi sauvegarde dans vibe_last_error.txt, '
                       'selectionne-le et copie-colle-le a Vibe.)'.format(title, err))
    except Exception:
        pass


def _api_get(url, etag=None):
    headers = {
        'User-Agent': 'vibe-assistant',
        'Accept': 'application/vnd.github+json',
    }
    tok = _token()
    if tok:
        headers['Authorization'] = 'Bearer ' + tok
    if etag:
        headers['If-None-Match'] = etag
    req = urllib.request.Request(url, headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=20) as r:
            return r.status, r.headers.get('ETag'), r.read().decode('utf-8')
    except urllib.error.HTTPError as e:
        if e.code == 304:
            return 304, etag, None
        raise


def _http_text(url):
    req = urllib.request.Request(url, headers={'User-Agent': 'vibe-assistant'})
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.read().decode('utf-8')


def _fetch_github_file(repo, branch, path):
    url = '{}/{}/contents/{}?ref={}'.format(API_BASE, repo, path, branch)
    status, _etag, body = _api_get(url)
    env = json.loads(body)
    if env.get('encoding') == 'base64':
        content = base64.b64decode(env['content']).decode('utf-8')
    else:
        content = env.get('content', '')
    sha = str(env.get('sha') or '')
    if not sha:
        sha = hashlib.md5(content.encode('utf-8')).hexdigest()
    return content, sha


def _list_job_branches(repo):
    url = '{}/{}/branches?per_page=100'.format(API_BASE, repo)
    status, _etag, body = _api_get(url)
    data = json.loads(body)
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


def _fetch_queue_raw(repo, branch):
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
        queue, err = _fetch_queue_raw(repo, branch)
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
            _show_error(msg, msg)


def _live_poll_once(repo):
    branch = str(_cfg.get('live_branch') or DEFAULT_LIVE_BRANCH)
    url = '{}/{}/contents/queue.json?ref={}'.format(API_BASE, repo, branch)
    try:
        status, etag, body = _api_get(url, _state.get('live_etag'))
    except urllib.error.HTTPError as e:
        if e.code == 404:
            return
        _state['live_note'] = 'github-indisponible'
        return
    except Exception:
        _state['live_note'] = 'reseau-indisponible'
        return
    if status == 304:
        return
    _state['live_etag'] = etag
    try:
        env = json.loads(body)
        if env.get('encoding') == 'base64':
            raw = base64.b64decode(env['content']).decode('utf-8')
        else:
            raw = env.get('content', '')
        queue = json.loads(raw)
    except Exception:
        return
    session = queue.get('session')
    if session != _state.get('live_session'):
        _state['live_session'] = session
        _state['live_done'] = {}
        _state['live_failed'] = {}
    steps = queue.get('steps') or []
    done = _state['live_done']
    failed = _state['live_failed']
    for st in steps:
        if not isinstance(st, dict):
            continue
        fpath = st.get('file')
        if not fpath:
            continue
        sid = str(st.get('id') or fpath)
        fsha = str(st.get('sha') or '')
        if done.get(sid) == fsha:
            continue
        if failed.get(sid) == fsha:
            break
        try:
            code, real_sha = _fetch_github_file(repo, branch, fpath)
        except Exception:
            failed[sid] = fsha
            _save_state()
            _show_error('{} : impossible de recuperer l\'etape {}'.format(APP_NAME, sid),
                        traceback.format_exc())
            break
        if not fsha:
            fsha = real_sha
        label = str(st.get('label') or sid)
        ok, exec_err = _exec_script(code, fpath)
        if ok:
            done[sid] = fsha
            failed.pop(sid, None)
            _state['live_note'] = 'etape-ok:{}'.format(label)
        else:
            failed[sid] = fsha
            _save_state()
            _show_error('{} : l\'etape "{}" a echoue\n\n'.format(APP_NAME, label), exec_err or '')
            break
        _save_state()


def _poll_loop():
    global _cfg
    _cfg = _load_config()
    repo = _cfg.get('repo')
    if not repo:
        return
    live_every = max(1, int(_cfg.get('live_poll_seconds') or LIVE_POLL_SECONDS))
    counter = 0
    while not _stop_event.is_set():
        try:
            _live_poll_once(repo)
        except Exception:
            pass
        try:
            if counter % 25 == 0:
                _process_repo(repo)
        except Exception:
            pass
        counter += 1
        _stop_event.wait(live_every)


def run(context):
    global _app, _ui, _thread, _cfg
    try:
        _app = adsk.core.Application.get()
        _ui = _app.userInterface
        _load_state()
        _cfg = _load_config()
        _thread = threading.Thread(target=_poll_loop, daemon=True)
        _thread.start()
        has_token = bool(_token())
        msg = (
            '{} v{} demarre.\n\n'
            'MODE LIVE : une etape toutes les ~2 secondes (tu verras Fusion '
            'construire sous tes yeux quand Vibe pousse les etapes).\n\n'
        ).format(APP_NAME, VERSION)
        if has_token:
            msg += 'Token GitHub : OK.\n'
        else:
            msg += (
                'ATTENTION : pas de token. Le mode live ne marchera pas.\n'
                'Ouvre vibe_config.json (dans ce dossier) et colle ton token\n'
                'dans "token". Puis redemarre l\'add-in.\n'
            )
        msg += '\nLe mode normal (jobs ~90 s) continue de tourner aussi.'
        _ui.messageBox(msg)
    except Exception:
        if _ui:
            _ui.messageBox('Echec du demarrage:\n{}'.format(traceback.format_exc()))


def stop(context):
    _stop_event.set()
