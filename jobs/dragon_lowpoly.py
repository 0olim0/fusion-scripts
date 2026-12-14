import adsk.core
import adsk.fusion
import traceback

POINTS = [
    (0.0, 5.0), (2.0, 6.8), (4.0, 6.2), (6.0, 7.0), (7.2, 9.0), (8.4, 6.2),
    (10.0, 8.2), (11.5, 11.5), (12.8, 8.4), (14.5, 9.2), (15.2, 13.2),
    (16.2, 9.4), (17.5, 8.6), (19.5, 7.2), (19.5, 6.2), (17.8, 5.6),
    (15.5, 5.0), (12.5, 4.2), (9.0, 3.8), (6.0, 4.2), (3.5, 4.6), (1.5, 4.4),
]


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

        sketch = sketches.add(root.xYConstructionPlane)
        lines = sketch.sketchCurves.sketchLines
        pts = [adsk.core.Point3D.create(x, y, 0) for x, y in POINTS]
        for i in range(len(pts)):
            lines.addByTwoPoints(pts[i], pts[(i + 1) % len(pts)])
        for i in range(sketch.profiles.count):
            ext_input = extrudes.createInput(
                sketch.profiles.item(i), adsk.fusion.FeatureOperations.JoinFeatureOperation)
            ext_input.setDistanceExtent(False, adsk.core.ValueInput.createByReal(3.0))
            extrudes.add(ext_input)

        base = sketches.add(root.xYConstructionPlane)
        base.sketchCurves.sketchLines.addTwoPointRectangle(
            adsk.core.Point3D.create(-1.0, 2.0, 0),
            adsk.core.Point3D.create(21.0, 4.8, 0))
        ext_input = extrudes.createInput(
            base.profiles.item(0), adsk.fusion.FeatureOperations.JoinFeatureOperation)
        ext_input.setDistanceExtent(False, adsk.core.ValueInput.createByReal(1.5))
        extrudes.add(ext_input)

        ui.messageBox('Vibe Assistant : statue de dragon low-poly creee.')
    except Exception:
        if ui:
            ui.messageBox('Echec:\n{}'.format(traceback.format_exc()))
