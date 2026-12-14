import adsk.core
import os
import tempfile
import traceback
import urllib.request

BRANCH = 'vibe/job-20261214-1703-dragon-quali'
STL_URL = 'https://raw.githubusercontent.com/0olim0/fusion-scripts/{}/mesh/dragon_quali.stl'.format(BRANCH)


def run(context):
    ui = None
    try:
        app = adsk.core.Application.get()
        ui = app.userInterface
        local = os.path.join(tempfile.gettempdir(), 'dragon_quali.stl')
        urllib.request.urlretrieve(STL_URL, local)

        app.documents.add(adsk.core.DocumentTypes.FusionDesignDocumentType)
        import_mgr = app.importManager
        opts = import_mgr.createMeshImportOptions(local)
        try:
            opts.units = 'cm'
        except Exception:
            pass
        import_mgr.importMesh(opts)
        app.activeViewport.fit()
        ui.messageBox('Vibe Assistant : dragon qualit importe dans Fusion dans un nouveau document.')
    except Exception:
        if ui:
            ui.messageBox('Echec:\n{}'.format(traceback.format_exc()))
