import adsk.core
import adsk.fusion
import traceback

PRISMS = [
    [(4.0, -0.9), (6.0, -1.3), (11.0, -1.4), (14.0, -1.1), (15.5, -0.5), (15.5, 0.5), (14.0, 1.1), (11.0, 1.4), (6.0, 1.3), (4.0, 0.9)], 2.0, 5.0,
    [(5.2, 0.3), (6.1, 0.3), (6.1, 1.7), (5.2, 1.7)], 0.0, 2.3,
    [(5.2, -1.7), (6.1, -1.7), (6.1, -0.3), (5.2, -0.3)], 0.0, 2.3,
    [(13.6, 0.3), (14.5, 0.3), (14.5, 1.7), (13.6, 1.7)], 0.0, 2.3,
    [(13.6, -1.7), (14.5, -1.7), (14.5, -0.3), (13.6, -0.3)], 0.0, 2.3,
    [(3.0, 0.8), (4.4, 0.75), (4.4, -0.75), (3.0, -0.8)], 4.2, 6.9,
    [(3.4, -0.55), (3.4, 0.55), (1.0, 0.8), (-0.6, 0.35), (-0.8, 0.0), (-0.6, -0.5), (1.0, -0.75)], 5.2, 7.2,
    [(2.0, 0.2), (3.2, 0.75), (3.35, 0.45)], 7.0, 8.3,
    [(2.0, -0.2), (3.2, -0.75), (3.35, -0.45)], 7.0, 8.3,
    [(6.0, 1.0), (9.0, 1.0), (13.0, 4.0), (15.2, 6.8), (13.6, 7.2), (10.0, 5.0), (7.0, 2.2)], 4.3, 4.65,
    [(6.0, -1.0), (9.0, -1.0), (13.0, -4.0), (15.2, -6.8), (13.6, -7.2), (10.0, -5.0), (7.0, -2.2)], 4.3, 4.65,
    [(15.0, -0.6), (17.0, -0.45), (17.6, 0.0), (17.0, 0.45), (15.0, 0.6)], 2.2, 4.2,
    [(16.8, -0.4), (19.2, -0.2), (19.8, 0.0), (19.2, 0.2), (16.8, 0.4)], 1.8, 3.6,
    [(19.0, -0.35), (20.7, 0.0), (19.0, 0.35)], 1.8, 3.2,
    [(5.5, -0.3), (6.9, -0.25), (6.2, 0.3)], 4.4, 5.7,
    [(8.2, -0.3), (9.5, -0.25), (8.9, 0.25)], 4.4, 5.5,
    [(10.8, -0.28), (12.0, -0.2), (11.4, 0.22)], 4.4, 5.3,
    [(-2.0, -3.5), (9.0, -4.5), (17.5, -2.8), (18.5, 1.5), (13.0, 3.8), (-1.0, 3.2)], 0.0, 1.0,
]


def run(context):
    ui = None
    try:
        app = adsk.core.Application.get()
        ui = app.userInterface
        doc = app.documents.add(adsk.core.DocumentTypes.FusionDesignDocumentType)
        design = adsk.fusion.Design.cast(app.activeProduct)
        root = design.rootComponent
        sketches = root.sketches
        extrudes = root.features.extrudeFeatures

        for i in range(0, len(PRISMS), 3):
            pts, z0, z1 = PRISMS[i], PRISMS[i + 1], PRISMS[i + 2]
            if z0 > 1e-6:
                plane_input = root.constructionPlanes.createInput()
                plane_input.setByOffset(root.xYConstructionPlane, adsk.core.ValueInput.createByReal(z0))
                plane = root.constructionPlanes.add(plane_input)
                plane.isVisible = False
            else:
                plane = root.xYConstructionPlane
            sketch = sketches.add(plane)
            lines = sketch.sketchCurves.sketchLines
            p3 = [adsk.core.Point3D.create(x, y, 0.0) for x, y in pts]
            for j in range(len(p3)):
                lines.addByTwoPoints(p3[j], p3[(j + 1) % len(p3)])
            for k in range(sketch.profiles.count):
                ext_input = extrudes.createInput(
                    sketch.profiles.item(k), adsk.fusion.FeatureOperations.JoinFeatureOperation)
                ext_input.setDistanceExtent(False, adsk.core.ValueInput.createByReal(z1 - z0))
                extrudes.add(ext_input)

        app.activeViewport.fit()
        ui.messageBox('Vibe Assistant : statue de dragon low-poly creee dans un nouveau document ({} corps).'.format(root.bodies.count))
    except Exception:
        if ui:
            ui.messageBox('Echec:\n{}'.format(traceback.format_exc()))
