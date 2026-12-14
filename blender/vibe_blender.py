bl_info = {
    "name": "Vibe Assistant",
    "author": "Vibe (Mistral)",
    "version": (1, 1, 0),
    "blender": (2, 80, 0),
    "location": "Vue 3D > touche N > onglet Vibe",
    "description": "Recoit automatiquement les modeles envoyes par Vibe depuis GitHub",
    "category": "3D View",
}

import bpy
import json
import os
import traceback
import urllib.error
import urllib.request

REPO = "0olim0/fusion-scripts"
API_URL = "https://api.github.com/repos/{0}/branches?per_page=100".format(REPO)
RAW_URL = "https://raw.githubusercontent.com/" + REPO + "/"
JOB_PREFIX = "vibe/job-"
POLL_SECONDS = 60.0

_state = {
    "running": False,
    "status": "Arrete",
    "done": {},
    "last_error": "",
    "executed": 0,
}


def _state_path():
    try:
        base = os.path.dirname(os.path.abspath(__file__))
    except NameError:
        base = bpy.app.tempdir
    return os.path.join(base, "vibe_blender_state.json")


def _load_done():
    try:
        with open(_state_path(), "r") as f:
            data = json.load(f)
        if isinstance(data.get("done"), dict):
            _state["done"] = data["done"]
    except Exception:
        pass


def _save_done():
    try:
        with open(_state_path(), "w") as f:
            json.dump({"done": _state["done"]}, f)
    except Exception:
        pass


def _http(url):
    req = urllib.request.Request(url, headers={"User-Agent": "vibe-blender-assistant"})
    with urllib.request.urlopen(req, timeout=8) as r:
        return r.read()


def _exec_job(code, filename):
    ns = {"bpy": bpy, "__name__": "vibe_job"}
    exec(compile(code, filename, "exec"), ns)
    if callable(ns.get("run")):
        ns["run"]()


def _poll_once():
    branches = json.loads(_http(API_URL).decode("utf-8"))
    names = sorted(b["name"] for b in branches
                   if isinstance(b, dict) and str(b.get("name", "")).startswith(JOB_PREFIX))
    for branch in names:
        if _state["done"].get(branch):
            continue
        try:
            queue = json.loads(_http(RAW_URL + branch + "/queue.json").decode("utf-8"))
        except urllib.error.HTTPError as e:
            if e.code == 404:
                _state["done"][branch] = "no-queue"
                _save_done()
                continue
            raise
        errors = []
        for job in queue.get("jobs", []):
            name = job if isinstance(job, str) else job.get("file")
            if not name:
                continue
            try:
                code = _http(RAW_URL + branch + "/jobs/" + name).decode("utf-8")
                _exec_job(code, name)
                _state["executed"] += 1
            except Exception:
                errors.append("--- " + name + " (" + branch + ") ---\n" + traceback.format_exc())
        _state["done"][branch] = "ok" if not errors else "errors"
        _save_done()
        if errors:
            _state["last_error"] = "\n\n".join(errors)
            _state["status"] = "Erreur sur le dernier job"
        else:
            _state["last_error"] = ""
            _state["status"] = "OK - " + str(_state["executed"]) + " job(s) execute(s)"


def _poll_timer():
    if not _state["running"]:
        _state["status"] = "Arrete"
        return None
    try:
        _poll_once()
    except urllib.error.URLError:
        _state["status"] = "Reseau indisponible (nouvel essai dans 60 s)"
    except Exception:
        _state["status"] = "Recherche en cours..."
        print("Vibe Assistant : erreur reseau/cycle:\n" + traceback.format_exc())
    for area in bpy.context.screen.areas if bpy.context.screen else []:
        area.tag_redraw()
    return POLL_SECONDS


def _start():
    if not bpy.app.timers.is_registered(_poll_timer):
        _state["running"] = True
        bpy.app.timers.register(_poll_timer, first_interval=1.0, persistent=True)


class VIBE_OT_start(bpy.types.Operator):
    bl_idname = "vibe.start"
    bl_label = "Demarrer Vibe Assistant"
    bl_description = "Recherche les modeles envoyes par Vibe toutes les 60 secondes"

    def execute(self, context):
        _start()
        _state["status"] = "Recherche en cours..."
        self.report({"INFO"}, "Vibe Assistant demarre")
        return {"FINISHED"}


class VIBE_OT_stop(bpy.types.Operator):
    bl_idname = "vibe.stop"
    bl_label = "Arreter"
    bl_description = "Arrete la recherche automatique"

    def execute(self, context):
        _state["running"] = False
        _state["status"] = "Arrete"
        return {"FINISHED"}


class VIBE_OT_reset(bpy.types.Operator):
    bl_idname = "vibe.reset"
    bl_label = "Oublier les jobs executes"
    bl_description = "Re-executera les jobs deja recus (utile pour retester)"

    def execute(self, context):
        _state["done"] = {}
        _save_done()
        self.report({"INFO"}, "Memoire effacee")
        return {"FINISHED"}


class VIBE_OT_test(bpy.types.Operator):
    bl_idname = "vibe.test"
    bl_label = "Verifier maintenant"
    bl_description = "Recherche immediate sans attendre 60 secondes"

    def execute(self, context):
        try:
            _poll_once()
            self.report({"INFO"}, "Vibe : " + _state["status"])
        except urllib.error.URLError:
            self.report({"WARNING"}, "Vibe : reseau indisponible")
        except Exception:
            self.report({"WARNING"}, "Vibe : erreur de recherche (voir console)")
            print("Vibe Assistant :\n" + traceback.format_exc())
        return {"FINISHED"}


class VIBE_OT_copy_error(bpy.types.Operator):
    bl_idname = "vibe.copy_error"
    bl_label = "Copier l'erreur"
    bl_description = "Copie le rapport d'erreur complet dans le presse-papier"

    def execute(self, context):
        context.window_manager.clipboard = _state["last_error"]
        self.report({"INFO"}, "Erreur copiee : colle-la dans la conversation Vibe")
        return {"FINISHED"}


class VIBE_PT_panel(bpy.types.Panel):
    bl_label = "Vibe Assistant"
    bl_space_type = "VIEW_3D"
    bl_region_type = "UI"
    bl_category = "Vibe"

    def draw(self, context):
        layout = self.layout
        if _state["running"]:
            layout.label(text="Actif - " + _state["status"], icon="LINKED")
            layout.operator("vibe.stop", icon="PAUSE")
        else:
            layout.label(text="Arrete", icon="UNLINKED")
            layout.operator("vibe.start", icon="PLAY")
        layout.operator("vibe.test", icon="REFRESH")
        layout.operator("vibe.reset", icon="X")
        if _state["last_error"]:
            box = layout.box()
            box.label(text="Erreur du dernier job :", icon="ERROR")
            lines = _state["last_error"].strip().splitlines()
            for line in lines[-6:]:
                box.label(text=line[:70])
            box.operator("vibe.copy_error", icon="COPYDOWN")


classes = (VIBE_OT_start, VIBE_OT_stop, VIBE_OT_reset, VIBE_OT_test, VIBE_OT_copy_error, VIBE_PT_panel)


def register():
    for c in classes:
        bpy.utils.register_class(c)
    _load_done()
    _start()


def unregister():
    _state["running"] = False
    for c in classes:
        bpy.utils.unregister_class(c)


if __name__ == "__main__":
    register()
