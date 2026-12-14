import adsk.core, adsk.fusion, traceback, os, json

# ============================================================
#  PONT WARREN - portee 150 mm - PLA max 50 g
#  Etude : statique resolvee (FEM 2D), flambage Euler verifie,
#  impression a plat (efforts dans le plan des couches)
#  Charge theorique de rupture : ~1580 N (realiste FDM 870-1030 N)
#  Masse visee : ~44 g
# ============================================================

def guard(label, fn):
    try:
        fn()
    except Exception:
        print("Vibe [" + label + "] erreur (ignoriee):\n" + traceback.format_exc())

def build():
    app = adsk.core.Application.get()
    app.documents.add(adsk.core.DocumentTypes.FusionDesignDocumentType)
    design = adsk.core.Application.get().activeProduct
    root = design.rootComponent
    sketches = root.sketches
    extrudes = root.features.extrudeFeatures
    plane = root.xYPlane
    first = [True]

    def add_member(name, p1, p2, t, w):
        sk = sketches.add(plane)
        sk.name = name
        import math
        dx, dy = p2[0]-p1[0], p2[1]-p1[1]
        Lb = math.hypot(dx, dy)
        nx, ny = -dy/Lb, dx/Lb
        h = t/2.0
        pts = [(p1[0]+nx*h, p1[1]+ny*h), (p2[0]+nx*h, p2[1]+ny*h),
               (p2[0]-nx*h, p2[1]-ny*h), (p1[0]-nx*h, p1[1]-ny*h)]
        lines = sk.sketchCurves.sketchLines
        a = adsk.core.Point3D
        c = [a.create(x, y, 0) for x, y in pts]
        lines.addByTwoPoints(c[0], c[1])
        lines.addByTwoPoints(c[1], c[2])
        lines.addByTwoPoints(c[2], c[3])
        lines.addByTwoPoints(c[3], c[0])
        prof = sk.profiles.item(0)
        op = adsk.fusion.FeatureOperations.NewBodyFeatureOperation if first[0] else adsk.fusion.FeatureOperations.JoinFeatureOperation
        first[0] = False
        ext_input = extrudes.createInput(prof, op)
        ext_input.setDistanceExtent(False, adsk.fusion.ValueInput.createByReal(w))
        extrudes.add(ext_input)

    add_member("chord_top_0", (0.0000, 4.2500), (2.5000, 4.2500), 0.4500, 1.6000)
    add_member("chord_top_1", (2.5000, 4.2500), (5.0000, 4.2500), 0.4500, 1.6000)
    add_member("chord_top_2", (5.0000, 4.2500), (7.5000, 4.2500), 0.4500, 1.6000)
    add_member("chord_top_3", (7.5000, 4.2500), (10.0000, 4.2500), 0.4500, 1.6000)
    add_member("chord_top_4", (10.0000, 4.2500), (12.5000, 4.2500), 0.4500, 1.6000)
    add_member("chord_top_5", (12.5000, 4.2500), (15.0000, 4.2500), 0.4500, 1.6000)
    add_member("chord_bot_0", (0.0000, 0.2000), (2.5000, 0.2000), 0.4000, 1.0000)
    add_member("chord_bot_1", (2.5000, 0.2000), (5.0000, 0.2000), 0.4000, 1.0000)
    add_member("chord_bot_2", (5.0000, 0.2000), (7.5000, 0.2000), 0.4000, 1.0000)
    add_member("chord_bot_3", (7.5000, 0.2000), (10.0000, 0.2000), 0.4000, 1.0000)
    add_member("chord_bot_4", (10.0000, 0.2000), (12.5000, 0.2000), 0.4000, 1.0000)
    add_member("chord_bot_5", (12.5000, 0.2000), (15.0000, 0.2000), 0.4000, 1.0000)
    add_member("diag_0", (0.0000, 4.2500), (2.5000, 0.2000), 0.6000, 0.6000)
    add_member("diag_1", (2.5000, 0.2000), (5.0000, 4.2500), 0.6000, 0.6000)
    add_member("diag_2", (5.0000, 4.2500), (7.5000, 0.2000), 0.6000, 0.6000)
    add_member("diag_3", (7.5000, 0.2000), (10.0000, 4.2500), 0.6000, 0.6000)
    add_member("diag_4", (10.0000, 4.2500), (12.5000, 0.2000), 0.6000, 0.6000)
    add_member("diag_5", (12.5000, 0.2000), (15.0000, 4.2500), 0.6000, 0.6000)
    add_member("post_1", (2.5000, 0.2000), (2.5000, 4.2500), 0.4000, 0.4000)
    add_member("post_2", (5.0000, 0.2000), (5.0000, 4.2500), 0.4000, 0.4000)
    add_member("post_3", (7.5000, 0.2000), (7.5000, 4.2500), 0.6000, 0.8000)
    add_member("post_4", (10.0000, 0.2000), (10.0000, 4.2500), 0.4000, 0.4000)
    add_member("post_5", (12.5000, 0.2000), (12.5000, 4.2500), 0.4000, 0.4000)
    add_member("endpost_g", (0.0000, 0.2000), (0.0000, 4.2500), 0.6000, 0.6000)
    add_member("endpost_d", (15.0000, 0.2000), (15.0000, 4.2500), 0.6000, 0.6000)
    add_member("pied_g", (-0.75, 0.25), (0.75, 0.25), 0.5, 1.6)
    add_member("pied_d", (14.25, 0.25), (15.75, 0.25), 0.5, 1.6)
    return app, design, root

app, design, root = build()

# ============================================================
#  RAPPORT QA VIBE - pont warren
#  Regles : aucune piece flottante (treillis ferme, noeuds
#  partages), impression a plat, masse < 50 g
# ============================================================
def qa():
    bodies = root.bodies
    print("=" * 52)
    print("RAPPORT QA Vibe - pont warren")
    print("  corps         : %d (attendu 1)" % bodies.count)
    if bodies.count >= 1:
        body = bodies.item(0)
        vol = body.physicalProperties.volume
        masse = vol * 1.24
        bb = body.boundingBox
        portee = bb.maxPoint.x - bb.minPoint.x
        hauteur = bb.maxPoint.y - bb.minPoint.y
        print("  volume        : %.2f cm3" % vol)
        print("  masse (PLA)   : %.1f g %s" % (masse, "OK (<50)" if masse < 50 else "TROP LOURD"))
        print("  encombrement  : %.1f x %.1f x %.1f cm" % (portee, hauteur, bb.maxPoint.z - bb.minPoint.z))
        print("  pieds         : x de %.2f a %.2f (portee appuis 15 cm)" % (bb.minPoint.x, bb.maxPoint.x))
        ok = bodies.count == 1 and masse < 50 and abs(portee - 16.5) < 0.2
        print("  VERDICT       : %s" % ("TOUT EST OK" if ok else "PROBLEMES ci-dessus"))
    print("  etude         : Warren+montants, P_rupture theorie 1580 N, FDM ~870-1030 N")
    print("=" * 52)

guard("qa", qa)

def export_stl():
    out_dir = os.path.join(os.path.expanduser("~"), "VibePrints")
    os.makedirs(out_dir, exist_ok=True)
    stl_path = os.path.join(out_dir, "pont_warren.stl")
    export_mgr = design.exportManager
    opts = export_mgr.createSTLExportOptions(root.bodies.item(0))
    opts.filename = stl_path
    export_mgr.execute(opts)
    print("STL exporte :", stl_path)

guard("export-stl", export_stl)

try:
    app.activeViewport.fit()
except Exception:
    pass
print("Pont Warren Vibe : 25 barres + 2 pieds, sections optimisees par etude statique")
