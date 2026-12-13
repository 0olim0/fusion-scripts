import adsk.core
import adsk.fusion
import traceback


def run(context):
    ui = None
    try:
        app = adsk.core.Application.get()
        ui = app.userInterface
        design = adsk.fusion.Design.cast(app.activeProduct)
        if not design:
            ui.messageBox('Vibe Assistant : ouvre un document de conception (Design) dans Fusion puis relance.')
            return
        root = design.rootComponent

        sketch = root.sketches.add(root.xYConstructionPlane)
        sketch.sketchCurves.sketchLines.addTwoPointRectangle(
            adsk.core.Point3D.create(0, 0, 0),
            adsk.core.Point3D.create(4, 2, 0))
        profile = sketch.profiles.item(0)

        extrudes = root.features.extrudeFeatures
        ext_input = extrudes.createInput(profile, adsk.fusion.FeatureOperations.NewBodyFeatureOperation)
        ext_input.setDistanceExtent(False, adsk.core.ValueInput.createByReal(1))
        extrudes.add(ext_input)
    except Exception:
        if ui:
            ui.messageBox('Echec:\n{}'.format(traceback.format_exc()))
