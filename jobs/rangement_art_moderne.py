import adsk.core
import adsk.fusion
import traceback


def _add_box(root, sketches, extrudes, x0, y0, x1, y1, height):
    sketch = sketches.add(root.xYConstructionPlane)
    sketch.sketchCurves.sketchLines.addTwoPointRectangle(
        adsk.core.Point3D.create(x0, y0, 0),
        adsk.core.Point3D.create(x1, y1, 0))
    profile = sketch.profiles.item(0)
    ext_input = extrudes.createInput(profile, adsk.fusion.FeatureOperations.JoinFeatureOperation)
    ext_input.setDistanceExtent(False, adsk.core.ValueInput.createByReal(height))
    return extrudes.add(ext_input)


def run(context):
    ui = None
    try:
        app = adsk.core.Application.get()
        ui = app.userInterface
        design = adsk.fusion.Design.cast(app.activeProduct)
        if not design:
            ui.messageBox('Vibe Assistant : ouvre un document de conception (Design) dans Fusion.')
            return
        root = design.rootComponent
        sketches = root.sketches
        extrudes = root.features.extrudeFeatures

        _add_box(root, sketches, extrudes, 0.0, 0.0, 15.0, 8.0, 1.2)
        _add_box(root, sketches, extrudes, 0.0, 6.8, 15.0, 8.0, 10.0)
        _add_box(root, sketches, extrudes, 0.0, 0.0, 1.2, 8.0, 7.0)
        _add_box(root, sketches, extrudes, 9.0, 0.0, 10.2, 8.0, 4.5)
        _add_box(root, sketches, extrudes, 6.5, 4.5, 8.5, 6.5, 2.2)

        body_count = root.bodies.count
        ui.messageBox('Vibe Assistant : rangement art moderne cree ({} corps).'.format(body_count))
    except Exception:
        if ui:
            ui.messageBox('Echec:\n{}'.format(traceback.format_exc()))
